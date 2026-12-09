"""v0.9.3: demo-farmer removal, 15-minute farmer/driver countdowns, buyer photo
reports, and the word-based marketplace search used by voice search."""
from datetime import timedelta

from app import models, scheduler, cleanup
from app.auth import utcnow
from .conftest import TestingSessionLocal, pay_order, register, auth_headers, PNG, product

PNG2 = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def _place(client, buyer, listing, qty=1):
    r = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": qty})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _shift(order_id, **fields):
    """Move an order's timestamps into the past, as if time had passed."""
    db = TestingSessionLocal()
    o = db.query(models.Order).filter(models.Order.id == order_id).first()
    for k, minutes in fields.items():
        setattr(o, k, getattr(o, k) - timedelta(minutes=minutes))
    db.commit(); db.close()


def _sweep(minutes=0):
    db = TestingSessionLocal()
    try:
        return scheduler.run_sweep(db, now=utcnow() + timedelta(minutes=minutes))
    finally:
        db.close()


def _buyer(client, n):
    d = register(client, "buyer", f"b{n}@test.com", name=f"Buyer Number{chr(65 + n)}")
    return {"headers": auth_headers(d["access_token"]), "user": d["user"]}


# ------------------------------------------------------------------ 1. Nomsa
def test_demo_farmer_and_everything_linked_is_purged(client, buyer, transport):
    from app import auth as a
    db = TestingSessionLocal()
    nomsa = models.User(email="farmer@example.com", name="Nomsa Mthembu", username="nomsa", role="farmer",
                        hashed_password=a.hash_password("password123"), zone="Eshowe", verified="verified")
    db.add(nomsa); db.commit(); db.refresh(nomsa)
    p = models.Product(farmer_id=nomsa.id, name="Bananas", category="Fruits", base_price=16, zone="Eshowe", quantity=5)
    db.add(p); db.commit(); db.refresh(p)
    o = models.Order(product_id=p.id, buyer_id=buyer["user"]["id"], farmer_id=nomsa.id, price=16, urgency_at_order=.1,
                     zone="Eshowe", status="delivered", transport_id=transport["user"]["id"])
    db.add(o); db.commit(); db.refresh(o)
    db.add_all([models.Payment(order_id=o.id, amount=16, method="card", status="paid"),
                models.Earning(transport_id=transport["user"]["id"], order_id=o.id, amount=30),
                models.TrustRating(subject_id=nomsa.id, order_id=o.id, value=5),
                models.Notification(user_id=buyer["user"]["id"], kind="order_update", title="Order approved",
                                    body="Nomsa Mthembu approved your order for Bananas.")])
    db.commit(); db.close()

    db = TestingSessionLocal()
    counts = cleanup.purge_demo_farmer(db)
    assert counts["products"] == 1 and counts["orders"] == 1
    assert db.query(models.User).filter(models.User.email == "farmer@example.com").count() == 0
    for m in (models.Product, models.Order, models.Payment, models.Earning, models.TrustRating):
        assert db.query(m).count() == 0, m.__name__
    assert not any("Nomsa" in (n.body or "") for n in db.query(models.Notification).all())
    assert cleanup.purge_demo_farmer(db) is None          # idempotent
    db.close()
    # the buyer and the driver are untouched
    assert client.get("/auth/me", headers=buyer["headers"]).status_code == 200
    assert client.get("/auth/me", headers=transport["headers"]).status_code == 200


def test_a_real_farmer_using_the_demo_email_but_another_name_is_not_purged():
    from app import auth as a
    db = TestingSessionLocal()
    db.add(models.User(email="farmer@example.com", name="Thandi Zulu", username="thandi", role="farmer",
                       hashed_password=a.hash_password("password123")))
    db.commit()
    assert cleanup.purge_demo_farmer(db) is None
    assert db.query(models.User).count() == 1
    db.close()


# ------------------------------------------------------------- 2. countdowns
def test_orders_carry_a_server_side_countdown_for_each_stage(client, buyer, farmer, transport, listing):
    oid = _place(client, buyer, listing)
    o = client.get("/orders/mine", headers=buyer["headers"]).json()[0]
    assert o["waiting_on"] == "payment" and 890 <= o["seconds_left"] <= 900 and o["total_seconds"] == 900
    pay_order(client, buyer, oid)
    f = client.get("/orders/farmer", headers=farmer["headers"]).json()[0]
    assert f["waiting_on"] == "farmer" and f["action_deadline"].endswith("Z") and 890 <= f["seconds_left"] <= 900
    assert client.post(f"/orders/{oid}/approve", headers=farmer["headers"]).status_code == 200
    o = client.get("/orders/mine", headers=buyer["headers"]).json()[0]
    assert o["waiting_on"] == "driver" and o["seconds_left"] > 880
    d = client.get("/deliveries/pending", headers=transport["headers"]).json()[0]
    assert 880 <= d["claim_seconds_left"] <= 900 and d["claim_total_seconds"] == 900 and d["reminders"] == 0
    assert client.post(f"/deliveries/{oid}/accept", headers=transport["headers"]).status_code == 200
    o = client.get("/orders/mine", headers=buyer["headers"]).json()[0]
    assert o["waiting_on"] is None and o["seconds_left"] is None


def test_farmer_cannot_approve_after_the_15_minutes_are_up(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    _shift(oid, paid_at=16, created_at=16)
    r = client.post(f"/orders/{oid}/approve", headers=farmer["headers"])
    assert r.status_code == 400 and "time ran out" in r.json()["detail"].lower()
    o = client.get("/orders/mine", headers=buyer["headers"]).json()[0]
    assert o["status"] == "cancelled" and o["cancel_reason"] == "farmer_timeout" and o["payment_status"] == "refunded"
    farmer_titles = [n["title"] for n in client.get("/notifications", headers=farmer["headers"]).json()]
    assert "Order cancelled - not approved in time" in farmer_titles


def test_driver_cannot_claim_after_the_15_minutes_are_up(client, buyer, farmer, transport, listing):
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    assert client.post(f"/orders/{oid}/approve", headers=farmer["headers"]).status_code == 200
    _shift(oid, accepted_at=16)
    r = client.post(f"/deliveries/{oid}/accept", headers=transport["headers"])
    assert r.status_code == 400 and "too late" in r.json()["detail"].lower()
    assert client.get("/orders/mine", headers=buyer["headers"]).json()[0]["cancel_reason"] == "no_driver"


def test_reminder_marks_are_configurable(monkeypatch, client, buyer, farmer, listing):
    monkeypatch.setenv("FARMER_APPROVE_MINUTES", "3")
    monkeypatch.setenv("REMINDER_MINUTES_LEFT", "2,1")
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    assert _sweep(0.5)["reminded_farmers"] == 0
    assert _sweep(1.2)["reminded_farmers"] == 1
    assert _sweep(2.2)["reminded_farmers"] == 1
    assert _sweep(3.1)["cancelled_no_farmer"] == 1


def test_a_missed_sweep_sends_one_reminder_not_a_burst(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    assert _sweep(12)["reminded_farmers"] == 1      # both marks passed at once -> one (final) reminder
    assert _sweep(13)["reminded_farmers"] == 0
    titles = [n["title"] for n in client.get("/notifications", headers=farmer["headers"]).json()]
    assert sum(1 for x in titles if "approve within" in x) == 1


# ------------------------------------------------------------ 3. photo reports
def test_buyer_reports_photo_and_three_reports_hide_it(client, buyer, farmer, listing):
    r = client.post(f"/products/{listing['id']}/report-image", headers=buyer["headers"], json={"reason": "wrong_product"})
    assert r.status_code == 200 and r.json()["hidden"] is False and r.json()["reports"] == 1
    again = client.post(f"/products/{listing['id']}/report-image", headers=buyer["headers"], json={"reason": "stock_photo"})
    assert again.status_code == 400 and "already reported" in again.json()["detail"]
    assert any("reported the photo" in n["title"] for n in client.get("/notifications", headers=farmer["headers"]).json())

    client.post(f"/products/{listing['id']}/report-image", headers=_buyer(client, 1)["headers"], json={"reason": "stock_photo"})
    r3 = client.post(f"/products/{listing['id']}/report-image", headers=_buyer(client, 2)["headers"],
                     json={"reason": "quality_misleading"})
    assert r3.json()["hidden"] is True and r3.json()["just_hidden"] is True

    pub = next(p for p in client.get("/products").json() if p["id"] == listing["id"])
    assert pub["image_hidden"] is True and pub["image_url"] is None        # buyers see a placeholder
    mine = client.get("/products/mine", headers=farmer["headers"]).json()[0]
    assert mine["image_url"] and mine["open_image_reports"] == 3           # the farmer still sees it
    assert any(n["title"].startswith("Photo hidden") for n in client.get("/notifications", headers=farmer["headers"]).json())


def test_verified_purchase_reports_count_double(client, buyer, farmer, transport, listing):
    from .conftest import deliver_order
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    client.post(f"/orders/{oid}/approve", headers=farmer["headers"])
    client.post(f"/deliveries/{oid}/accept", headers=transport["headers"])
    assert deliver_order(client, buyer, transport, oid).status_code == 200
    r = client.post(f"/products/{listing['id']}/report-image", headers=buyer["headers"], json={"reason": "wrong_product"})
    assert r.json()["verified_purchase"] is True and r.json()["hidden"] is False   # weight 2 of 3
    r2 = client.post(f"/products/{listing['id']}/report-image", headers=_buyer(client, 3)["headers"], json={"reason": "wrong_product"})
    assert r2.json()["hidden"] is True


def test_report_validation(client, buyer, farmer, listing):
    bad = client.post(f"/products/{listing['id']}/report-image", headers=buyer["headers"], json={"reason": "ugly"})
    assert bad.status_code == 422
    other = client.post(f"/products/{listing['id']}/report-image", headers=buyer["headers"], json={"reason": "other"})
    assert other.status_code == 422
    assert client.post(f"/products/{listing['id']}/report-image", headers=farmer["headers"],
                       json={"reason": "wrong_product"}).status_code == 403   # buyers only


def test_farmer_replacing_the_photo_closes_reports_and_shows_it_again(client, buyer, farmer, listing):
    for i, h in enumerate([buyer["headers"], _buyer(client, 4)["headers"], _buyer(client, 5)["headers"]]):
        client.post(f"/products/{listing['id']}/report-image", headers=h, json={"reason": "wrong_product"})
    r = client.put(f"/products/{listing['id']}/photo", headers=farmer["headers"], json={"image_base64": PNG2, "image_check": "match"})
    assert r.status_code == 200, r.text
    assert r.json()["image_hidden"] is False and r.json()["open_image_reports"] == 0 and "?v=" in r.json()["image_url"]
    pub = next(p for p in client.get("/products").json() if p["id"] == listing["id"])
    assert pub["image_url"] and pub["image_hidden"] is False
    assert any(n["title"] == "Photo updated" for n in client.get("/notifications", headers=buyer["headers"]).json())
    # the buyer may report the new photo if it's wrong too
    assert client.post(f"/products/{listing['id']}/report-image", headers=buyer["headers"],
                       json={"reason": "stock_photo"}).status_code == 200


def test_only_the_owner_can_replace_a_photo(client, buyer, farmer, listing):
    other = register(client, "farmer", "f2@test.com", name="Other Farmer")
    from .conftest import mark_verified
    mark_verified("f2@test.com")
    r = client.put(f"/products/{listing['id']}/photo", headers=auth_headers(other["access_token"]), json={"image_base64": PNG2})
    assert r.status_code == 403


def test_admin_reviews_photo_reports(client, admin, buyer, farmer, listing):
    for h in [buyer["headers"], _buyer(client, 6)["headers"], _buyer(client, 7)["headers"]]:
        client.post(f"/products/{listing['id']}/report-image", headers=h, json={"reason": "stock_photo", "note": "Found on Google"})
    q = client.get("/admin/image-reports", headers=admin["headers"]).json()
    assert len(q) == 1 and q[0]["weight"] == 3 and q[0]["image_hidden"] is True and len(q[0]["reports"]) == 3
    assert q[0]["image_url"] and q[0]["reports"][0]["note"] == "Found on Google"
    assert client.get("/admin/stats", headers=admin["headers"]).json()["photo_reports_to_review"] == 1

    assert client.post(f"/admin/image-reports/{listing['id']}/dismiss", headers=admin["headers"], json={}).status_code == 200
    assert client.get("/admin/image-reports", headers=admin["headers"]).json() == []
    assert next(p for p in client.get("/products").json() if p["id"] == listing["id"])["image_hidden"] is False

    client.post(f"/products/{listing['id']}/report-image", headers=_buyer(client, 8)["headers"], json={"reason": "wrong_product"})
    up = client.post(f"/admin/image-reports/{listing['id']}/uphold", headers=admin["headers"],
                     json={"reason": "The photo shows cabbage, not spinach"})
    assert up.status_code == 200
    assert next(p for p in client.get("/products").json() if p["id"] == listing["id"])["image_hidden"] is True
    log = client.get("/admin/audit-log", headers=admin["headers"]).json()
    assert {"dismiss_photo_reports", "hide_photo"} <= {e["action"] for e in log}
    assert client.get("/admin/image-reports", headers=buyer["headers"]).status_code == 403


# ------------------------------------------------------------------ 4. search
def test_spoken_style_search_matches_words_and_plurals(client, farmer):
    for kw in (dict(name="Tomatoes", base_price=20), dict(name="Bananas", category="Fruits", base_price=16),
               dict(name="Spinach Bunches", base_price=30, zone="Eshowe")):
        r = client.post("/products", headers=farmer["headers"], json=product(**kw))
        assert r.status_code == 200, r.text
    names = lambda q: sorted(p["name"] for p in client.get("/products", params={"q": q}).json())
    assert names("I want some tomatoes") == ["Tomatoes"]
    assert names("banana") == ["Bananas"]
    assert names("spinach in Eshowe") == ["Spinach Bunches"]
    assert names("spinach in Ulundi") == []
    assert names("fruits") == ["Bananas"]
