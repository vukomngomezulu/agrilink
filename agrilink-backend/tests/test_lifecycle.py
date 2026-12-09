"""Livestock breed rules, paid-order gating, refunds, driver timer, delivery estimate."""
from datetime import datetime, timedelta

from app import models, scheduler
from .conftest import TestingSessionLocal, pay_order, register, auth_headers, PNG


def _place(client, buyer, listing, qty=1):
    return client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": qty}).json()["id"]


def _livestock(client, farmer, **over):
    body = {"category": "Livestock", "base_price": 17000, "zone": "Ulundi", "quantity": 1, "image_base64": PNG,
            "livestock_type": "Cattle", "breed": "Nguni", "age_months": 24, "weight_kg": 300, **over}
    return client.post("/products", headers=farmer["headers"], json=body)


# ------------------------------------------------------------ livestock rules
def test_livestock_name_is_generated_from_breed_and_type(client, farmer):
    r = _livestock(client, farmer, name="Whatever the farmer typed")
    assert r.status_code == 200 and r.json()["name"] == "Nguni Cattle"
    r = _livestock(client, farmer, livestock_type="Chickens", breed="Other / Crossbreed", base_price=100)
    assert r.json()["name"] == "Mixed-breed Chickens"


def test_livestock_requires_a_listed_breed_for_its_type(client, farmer):
    assert _livestock(client, farmer, breed="Boerperd").status_code == 422      # a horse breed on cattle
    assert _livestock(client, farmer, breed="made up breed").status_code == 422
    assert _livestock(client, farmer, breed=None).status_code == 422
    assert _livestock(client, farmer, livestock_type=None).status_code == 422


def test_produce_still_needs_a_name_and_ignores_breed(client, farmer):
    base = {"category": "Vegetables", "base_price": 13, "zone": "Ulundi", "quantity": 5, "image_base64": PNG}
    assert client.post("/products", headers=farmer["headers"], json=base).status_code == 422
    ok = client.post("/products", headers=farmer["headers"], json={**base, "name": "Beetroot", "breed": "Nguni"}).json()
    assert ok["name"] == "Beetroot" and ok["breed"] is None


def test_breed_list_endpoint_and_edit_rules(client, farmer):
    breeds = client.get("/products/livestock-breeds").json()
    assert set(breeds) == {"Cattle", "Pigs", "Chickens", "Horses"} and "Nguni" in breeds["Cattle"]
    pid = _livestock(client, farmer).json()["id"]
    r = client.put(f"/products/{pid}", headers=farmer["headers"], json={"name": "Hacked name", "breed": "Brahman"})
    assert r.status_code == 200 and r.json()["name"] == "Brahman Cattle"          # name follows the breed
    assert client.put(f"/products/{pid}", headers=farmer["headers"], json={"breed": "Duroc"}).status_code == 400


def test_fixed_value_fields_reject_unknown_values(client, farmer):
    bad = {"name": "Beans", "base_price": 5, "zone": "Ulundi", "quantity": 1}
    assert client.post("/products", headers=farmer["headers"], json={**bad, "category": "Electronics"}).status_code == 422
    assert client.post("/products", headers=farmer["headers"], json={**bad, "category": "Vegetables", "zone": "Atlantis"}).status_code == 422
    assert client.post("/products", headers=farmer["headers"], json={**bad, "category": "Vegetables", "demand_factor": 9}).status_code == 422


# ------------------------------------------------------------------- payments
def test_farmer_cannot_approve_an_unpaid_order(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing)
    r = client.post(f"/orders/{oid}/approve", headers=farmer["headers"])
    assert r.status_code == 400 and "payment" in r.json()["detail"].lower()


def test_declined_test_card_fails_then_a_retry_succeeds(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing)
    # The gateway now decides at checkout (the client can't self-confirm), so the
    # decline surfaces here rather than at a separate confirm step.
    assert client.post("/payments/checkout", headers=buyer["headers"],
                       json={"order_id": oid, "method": "card", "card_last4": "0002"}).status_code == 402
    assert client.get("/orders/mine", headers=buyer["headers"]).json()[0]["payment_status"] == "failed"
    assert client.get("/orders/farmer", headers=farmer["headers"]).json() == []   # still invisible to the farmer
    pay_order(client, buyer, oid, last4="4242")                                  # retry on the SAME order
    assert client.get("/orders/mine", headers=buyer["headers"]).json()[0]["payment_status"] == "paid"
    assert len(client.get("/orders/farmer", headers=farmer["headers"]).json()) == 1


def test_card_payment_needs_card_digits_and_eft_does_not(client, buyer, listing):
    oid = _place(client, buyer, listing)
    assert client.post("/payments/checkout", headers=buyer["headers"], json={"order_id": oid, "method": "card"}).status_code == 400
    assert client.post("/payments/checkout", headers=buyer["headers"], json={"order_id": oid, "method": "cash"}).status_code == 422
    assert client.post("/payments/checkout", headers=buyer["headers"], json={"order_id": oid, "method": "card", "card_last4": "12"}).status_code == 422
    assert pay_order(client, buyer, oid, method="eft")["status"] == "paid"


def test_other_users_cannot_read_a_payment(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    stranger = register(client, "buyer", "stranger@test.com", name="Stranger")
    assert client.get(f"/payments/order/{oid}", headers=auth_headers(stranger["access_token"])).status_code == 404
    assert client.get(f"/payments/order/{oid}", headers=buyer["headers"]).status_code == 200
    assert client.get(f"/payments/order/{oid}").status_code in (401, 403)


# -------------------------------------------------------------------- refunds
def test_farmer_decline_refunds_the_buyer_and_restores_stock(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing, 4)
    pay_order(client, buyer, oid)
    r = client.post(f"/orders/{oid}/cancel", headers=farmer["headers"])
    assert r.status_code == 200 and r.json()["refunded"] is True
    o = client.get("/orders/mine", headers=buyer["headers"]).json()[0]
    assert o["status"] == "cancelled" and o["cancel_reason"] == "farmer_declined" and o["payment_status"] == "refunded"
    assert client.get("/products/mine", headers=farmer["headers"]).json()[0]["quantity"] == 20
    assert client.get("/payments/mine", headers=buyer["headers"]).json()[0]["status"] == "refunded"
    note = client.get("/notifications", headers=buyer["headers"]).json()[0]
    assert "refunded" in note["body"]


# ------------------------------------------------------------ the driver timer
def _approved(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing, 2)
    pay_order(client, buyer, oid)
    assert client.post(f"/orders/{oid}/approve", headers=farmer["headers"]).status_code == 200
    return oid


def _sweep(minutes_from_now):
    db = TestingSessionLocal()
    try:
        return scheduler.run_sweep(db, now=datetime.utcnow() + timedelta(minutes=minutes_from_now))
    finally:
        db.close()


def test_unclaimed_order_gets_two_reminders_then_is_cancelled_at_15_minutes(client, buyer, farmer, transport, listing):
    oid = _approved(client, buyer, farmer, listing)
    assert _sweep(3) == {"expired_unpaid": 0, "reminded": 0, "reminded_farmers": 0,
                         "cancelled_no_farmer": 0, "cancelled_no_driver": 0}               # too early

    assert _sweep(6)["reminded"] == 1                                                       # 10-min-left reminder
    drv = client.get("/notifications", headers=transport["headers"]).json()
    assert any("needs a driver" in n["title"].lower() for n in drv)
    assert _sweep(7)["reminded"] == 0                                                       # not repeated
    assert _sweep(11)["reminded"] == 1                                                      # 5-min-left final reminder
    assert any(n["title"].startswith("Final reminder") for n in client.get("/notifications", headers=transport["headers"]).json())
    assert client.get("/orders/mine", headers=buyer["headers"]).json()[0]["status"] == "accepted"
    buyer_notes = [n["title"] for n in client.get("/notifications", headers=buyer["headers"]).json()]
    assert buyer_notes.count("Still finding a driver") == 1                                 # buyer told once

    assert _sweep(16)["cancelled_no_driver"] == 1                                           # cancel at 15 min
    o = client.get("/orders/mine", headers=buyer["headers"]).json()[0]
    assert o["status"] == "cancelled" and o["cancel_reason"] == "no_driver" and o["payment_status"] == "refunded"
    assert client.get("/products/mine", headers=farmer["headers"]).json()[0]["quantity"] == 20
    assert client.get("/deliveries/pending", headers=transport["headers"]).json() == []


def test_a_claimed_order_is_never_auto_cancelled(client, buyer, farmer, transport, listing):
    oid = _approved(client, buyer, farmer, listing)
    assert client.post(f"/deliveries/{oid}/accept", headers=transport["headers"]).status_code == 200
    assert _sweep(120)["cancelled_no_driver"] == 0
    assert client.get("/orders/mine", headers=buyer["headers"]).json()[0]["status"] == "transit"


def test_unpaid_order_expires_and_returns_the_stock(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing, 5)
    assert client.get("/products/mine", headers=farmer["headers"]).json()[0]["quantity"] == 15
    assert _sweep(16)["expired_unpaid"] == 1
    o = client.get("/orders/mine", headers=buyer["headers"]).json()[0]
    assert o["status"] == "cancelled" and o["cancel_reason"] == "payment_timeout" and o["payment_status"] == "unpaid"
    assert client.get("/products/mine", headers=farmer["headers"]).json()[0]["quantity"] == 20


def test_a_paid_order_waiting_for_the_farmer_is_not_expired(client, buyer, farmer, listing):
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    assert _sweep(120)["expired_unpaid"] == 0


def test_queue_shows_claim_deadline(client, buyer, farmer, transport, listing):
    _approved(client, buyer, farmer, listing)
    d = client.get("/deliveries/pending", headers=transport["headers"]).json()[0]
    assert d["claim_by"].endswith("Z") and d["reminded"] is False


# --------------------------------------------------------------- delivery ETA
def test_buyer_gets_a_delivery_window_that_tightens_as_the_order_progresses(client, buyer, farmer, transport, listing):
    oid = _place(client, buyer, listing)
    pay_order(client, buyer, oid)
    placed = client.get("/orders/mine", headers=buyer["headers"]).json()[0]
    assert placed["eta_from"].endswith("Z") and placed["eta_to"] > placed["eta_from"]

    client.post(f"/orders/{oid}/approve", headers=farmer["headers"])
    client.post(f"/deliveries/{oid}/accept", headers=transport["headers"])
    moving = client.get("/orders/mine", headers=buyer["headers"]).json()[0]
    assert moving["eta_from"] < placed["eta_from"]                 # picked up: no more waiting time to allow for

    from .conftest import deliver_order
    deliver_order(client, buyer, transport, oid)
    done = client.get("/orders/mine", headers=buyer["headers"]).json()[0]
    assert done["eta_from"] is None and done["eta_to"] is None     # delivered: nothing left to estimate
