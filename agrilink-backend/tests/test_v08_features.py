"""v0.8: registration validation (ID-number checks were replaced in v0.9 - see test_v09_features.py),
email notifications, fixed product names, required photo + photo check,
+/-20% market price band, admin removal reasons, and reviewed returns."""
from datetime import timedelta

import pytest

from app import mailer, models
from .conftest import (TestingSessionLocal, auth_headers, deliver_order, pay_order, product,
                       reg_payload, register)


def _err(r):
    d = r.json().get("detail")
    return " ".join(x.get("msg", "") for x in d) if isinstance(d, list) else str(d)


# ------------------------------------------------------- registration rules
@pytest.mark.parametrize("field,value,needle", [
    ("email", "not-an-email", "valid email"),
    ("email", "name@domain", "valid email"),
    ("email", "a..b@test.com", "valid email"),
    ("phone", "12345", "10-digit"),
    ("phone", "082 555 01", "10-digit"),
    ("phone", "+44 20 7946 0958", "South African"),
    ("phone", "082-555-abcd", "digits"),
    ("first_name", "J", "2-50 letters"),
    ("first_name", "R2D2", "2-50 letters"),
    ("last_name", "", "required"),
    ("password", "password", "letter and one number"),
    ("password", "short1", "8-128"),
    ("address", "abc", "real address"),
])
def test_registration_rejects_bad_fields(client, field, value, needle):
    body = reg_payload("buyer", "ok@test.com", "Good Name")
    body[field] = value
    r = client.post("/auth/register", json=body)
    assert r.status_code == 422, r.text
    assert needle.lower() in _err(r).lower()


def test_phone_is_normalised(client):
    for raw, want in [("0825550101", "082 555 0101"), ("+27 82 555 0101", "082 555 0101"), ("(031) 555-0101", "031 555 0101")]:
        email = f"p{raw[-4:]}{len(raw)}@test.com"
        assert register(client, "buyer", email, "Pho Ne", phone=raw)["user"]["phone"] == want


def test_profile_edits_use_the_same_rules(client, buyer):
    h = buyer["headers"]
    assert client.put("/auth/me", headers=h, json={"phone": "123"}).status_code == 422
    assert client.put("/auth/me", headers=h, json={"email": "bad@"}).status_code == 422
    assert client.put("/auth/me", headers=h, json={"first_name": "X"}).status_code == 422
    assert client.put("/auth/me", headers=h, json={"phone": "+27 83 111 2222"}).json()["phone"] == "083 111 2222"


def test_second_driver_cannot_claim_a_taken_job(client, admin, buyer, farmer, transport, listing):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    pay_order(client, buyer, oid)
    client.post(f"/orders/{oid}/approve", headers=farmer["headers"])
    other = register(client, "transport", "d2@test.com", "Other Driver")
    assert client.post(f"/deliveries/{oid}/accept", headers=transport["headers"]).status_code == 200
    assert client.post(f"/deliveries/{oid}/accept", headers=auth_headers(other["access_token"])).status_code == 400


# ---------------------------------------------------------------- listings
def test_product_name_must_match_category(client, farmer):
    r = client.post("/products", headers=farmer["headers"], json=product(name="Horse"))
    assert r.status_code == 422 and "Choose one of" in _err(r)
    assert client.post("/products", headers=farmer["headers"], json=product(name="Bananas")).status_code == 422   # a fruit under Vegetables
    assert client.post("/products", headers=farmer["headers"], json=product(name="Bananas", category="Fruits", base_price=16)).status_code == 200
    cat = client.get("/products/catalog").json()
    assert "Potatoes" in cat["produce"]["Vegetables"] and "Horse" not in str(cat["produce"])


def test_edit_name_must_stay_in_category(client, farmer, listing):
    assert client.put(f"/products/{listing['id']}", headers=farmer["headers"], json={"name": "Goat"}).status_code == 400
    assert client.put(f"/products/{listing['id']}", headers=farmer["headers"], json={"name": "Lettuce", "base_price": 14}).status_code == 200


def test_photo_required_and_mismatch_refused(client, farmer):
    p = product(); del p["image_base64"]
    assert client.post("/products", headers=farmer["headers"], json=p).status_code == 422
    r = client.post("/products", headers=farmer["headers"], json=product(image_check="mismatch"))
    assert r.status_code == 422 and "doesn't look like" in _err(r)
    bad_png = "data:image/png;base64,AAAA"                                  # well-formed data URL, not an image
    assert client.post("/products", headers=farmer["headers"], json=product(image_base64=bad_png)).status_code == 400
    ok = client.post("/products", headers=farmer["headers"], json=product(image_check="unconfirmed"))
    assert ok.status_code == 200 and ok.json()["image_url"]


def test_price_must_be_within_twenty_percent_of_market(client, farmer):
    m = client.get("/products/market-price", headers=farmer["headers"],
                   params={"category": "Vegetables", "name": "Potatoes", "zone": "Ulundi"}).json()
    assert m["market_price"] == 6.57 and m["band_pct"] == 20
    too_high = client.post("/products", headers=farmer["headers"], json=product(name="Potatoes", base_price=round(m["max_price"] + 1, 2)))
    assert too_high.status_code == 400 and "within 20%" in too_high.json()["detail"]
    too_low = client.post("/products", headers=farmer["headers"], json=product(name="Potatoes", base_price=round(m["min_price"] - 1, 2)))
    assert too_low.status_code == 400
    ok = client.post("/products", headers=farmer["headers"], json=product(name="Potatoes", base_price=m["max_price"]))
    assert ok.status_code == 200 and ok.json()["price"] <= m["max_price"]
    pid = ok.json()["id"]
    assert client.put(f"/products/{pid}", headers=farmer["headers"], json={"base_price": m["market_price"] * 2}).status_code == 400
    assert client.put(f"/products/{pid}", headers=farmer["headers"], json={"base_price": m["market_price"]}).status_code == 200


def test_livestock_price_band_uses_breed_and_age(client, farmer):
    q = {"category": "Livestock", "zone": "Ulundi", "livestock_type": "Pigs", "breed": "Large White", "age_months": 7}
    m = client.get("/products/market-price", headers=farmer["headers"], params=q).json()
    assert m["unit"] == "animal" and m["market_price"] == round(90 * 32 * 1.05, 2)
    body = product(category="Livestock", name=None, livestock_type="Pigs", breed="Large White", age_months=7, quantity=1)
    assert client.post("/products", headers=farmer["headers"], json={**body, "base_price": 100}).status_code == 400
    assert client.post("/products", headers=farmer["headers"], json={**body, "base_price": m["market_price"]}).status_code == 200


# ---------------------------------------------------------- admin removal
def test_admin_removal_reason_is_emailed_to_farmer_and_listing_stays_down(client, admin, farmer, buyer, listing):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    pay_order(client, buyer, oid)
    r = client.post(f"/admin/products/{listing['id']}/remove", headers=admin["headers"], json={"reason": "Photo shows a goat, not spinach"})
    assert r.status_code == 200
    mail = mailer.last_to("farmer@test.com")
    assert "was removed" in mail["subject"] and "Photo shows a goat, not spinach" in mail["body"]
    row = next(p for p in client.get("/admin/products", headers=admin["headers"]).json() if p["id"] == listing["id"])
    assert row["removal_reason"] == "Photo shows a goat, not spinach"
    client.post(f"/orders/{oid}/cancel", headers=farmer["headers"])             # used to relist it (bug)
    assert all(p["id"] != listing["id"] for p in client.get("/products").json())


# ---------------------------------------------------------------- returns
def _delivered(client, buyer, farmer, transport, listing):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    pay_order(client, buyer, oid)
    client.post(f"/orders/{oid}/approve", headers=farmer["headers"])
    client.post(f"/deliveries/{oid}/accept", headers=transport["headers"])
    deliver_order(client, buyer, transport, oid)
    return oid


def _pay_status(client, buyer, oid):
    return client.get(f"/payments/order/{oid}", headers=buyer["headers"]).json()["status"]


def test_return_is_refunded_only_after_admin_approval(client, admin, buyer, farmer, transport, listing):
    oid = _delivered(client, buyer, farmer, transport, listing)
    assert client.post(f"/orders/{oid}/return", headers=buyer["headers"], json={"reason": "x"}).status_code == 422   # reason needed
    assert client.post(f"/orders/{oid}/return", headers=buyer["headers"], json={"reason": "Leaves were rotten"}).json()["status"] == "return_requested"
    assert _pay_status(client, buyer, oid) == "paid"
    assert client.post(f"/orders/{oid}/return", headers=buyer["headers"], json={"reason": "Again please"}).status_code == 400
    queue = client.get("/admin/returns", headers=admin["headers"]).json()
    assert queue[0]["id"] == oid and queue[0]["reason"] == "Leaves were rotten" and queue[0]["status"] == "return_requested"
    assert client.post(f"/admin/returns/{oid}/approve", headers=buyer["headers"], json={}).status_code == 403
    r = client.post(f"/admin/returns/{oid}/approve", headers=admin["headers"], json={"note": "Photos confirmed"})
    assert r.json() == {"ok": True, "status": "returned", "refunded": True}
    assert _pay_status(client, buyer, oid) == "refunded"
    assert "approved" in mailer.last_to("buyer@test.com")["subject"].lower()
    assert client.post(f"/admin/returns/{oid}/approve", headers=admin["headers"], json={}).status_code == 400


def test_rejected_return_is_not_refunded_and_cannot_be_resubmitted(client, admin, buyer, farmer, transport, listing):
    oid = _delivered(client, buyer, farmer, transport, listing)
    client.post(f"/orders/{oid}/return", headers=buyer["headers"], json={"reason": "Changed my mind"})
    assert client.post(f"/admin/returns/{oid}/reject", headers=admin["headers"], json={"reason": "short"}).status_code == 422
    r = client.post(f"/admin/returns/{oid}/reject", headers=admin["headers"], json={"reason": "Change of mind is not covered"})
    assert r.json()["status"] == "delivered" and _pay_status(client, buyer, oid) == "paid"
    assert "Change of mind is not covered" in mailer.last_to("buyer@test.com")["body"]
    assert client.post(f"/orders/{oid}/return", headers=buyer["headers"], json={"reason": "Trying again"}).status_code == 400


def test_returns_close_after_the_window(client, buyer, farmer, transport, listing):
    oid = _delivered(client, buyer, farmer, transport, listing)
    db = TestingSessionLocal()
    o = db.get(models.Order, oid); o.delivered_at -= timedelta(hours=49); db.commit(); db.close()
    r = client.post(f"/orders/{oid}/return", headers=buyer["headers"], json={"reason": "Found a problem late"})
    assert r.status_code == 400 and "48 hours" in r.json()["detail"]


# ------------------------------------------------------------ notifications
def test_notifications_are_emailed_unless_switched_off(client, buyer, farmer, listing):
    mailer.SENT.clear()
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    assert any(m["to"] == "buyer@test.com" and "Order placed" in m["subject"] for m in mailer.SENT)
    client.put("/auth/preferences", headers=buyer["headers"], json={"notifications": {"email": False}})
    mailer.SENT.clear()
    pay_order(client, buyer, oid)
    assert not any(m["to"] == "buyer@test.com" for m in mailer.SENT)          # in-app only now
    assert any(n["title"] == "Payment received" for n in client.get("/notifications", headers=buyer["headers"]).json())
    assert any(m["to"] == "farmer@test.com" for m in mailer.SENT)            # the farmer still gets email


def test_chat_messages_are_not_emailed(client, buyer, farmer, listing):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    pay_order(client, buyer, oid)
    mailer.SENT.clear()
    client.post(f"/messages/order/{oid}", headers=buyer["headers"], json={"body": "Hello farmer"})
    assert not mailer.SENT


def test_password_reset_code_is_emailed(client, buyer):
    r = client.post("/auth/forgot-password", json={"email": "buyer@test.com"}).json()
    assert r["sandbox_otp"] in mailer.last_to("buyer@test.com")["body"]


def test_local_emails_are_written_to_the_outbox(client, buyer, tmp_path, monkeypatch):
    monkeypatch.setenv("AGRILINK_OUTBOX_DIR", str(tmp_path))
    mailer.send_email("someone@test.com", "Hello", "Body text")
    files = list(tmp_path.glob("*.txt"))
    assert len(files) == 1 and "Body text" in files[0].read_text()
    mailer.send_email("deleted+abc@removed.local", "Hello", "never sent")
    assert len(list(tmp_path.glob("*.txt"))) == 1
