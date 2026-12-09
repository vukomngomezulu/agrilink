from .conftest import pay_order


def _order(client, buyer, listing, qty=1, paid=True):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": qty}).json()["id"]
    if paid:
        pay_order(client, buyer, oid)      # the farmer is only told about / shown paid orders
    return oid


def test_new_order_notifies_farmer_and_buyer(client, buyer, farmer, listing):
    _order(client, buyer, listing)
    f = client.get("/notifications", headers=farmer["headers"]).json()
    b = client.get("/notifications", headers=buyer["headers"]).json()
    assert any(n["kind"] == "order" for n in f)
    assert any(n["kind"] == "order_update" for n in b)


def test_muted_notification_category_is_not_created(client, buyer, farmer, listing):
    client.put("/auth/preferences", headers=buyer["headers"], json={"notifications": {"order_updates": False}})
    _order(client, buyer, listing)
    kinds = [n["kind"] for n in client.get("/notifications", headers=buyer["headers"]).json()]
    assert "order_update" not in kinds           # (the welcome/verification notice is unrelated)


def test_mark_notifications_read(client, buyer, farmer, listing):
    _order(client, buyer, listing)
    n = client.get("/notifications", headers=farmer["headers"]).json()[0]
    assert client.post(f"/notifications/{n['id']}/read", headers=farmer["headers"]).status_code == 200
    assert client.post(f"/notifications/{n['id']}/read", headers=buyer["headers"]).status_code == 404  # not theirs
    client.post("/notifications/read-all", headers=farmer["headers"])
    assert all(x["read"] for x in client.get("/notifications", headers=farmer["headers"]).json())


def test_payment_methods_add_default_delete(client, buyer):
    h = buyer["headers"]
    a = client.post("/me/payment-methods", headers=h, json={"kind": "card", "label": "Visa", "last4": "4242"}).json()
    b = client.post("/me/payment-methods", headers=h, json={"kind": "eft", "label": "FNB"}).json()
    assert a["is_default"] and not b["is_default"]
    client.delete(f"/me/payment-methods/{a['id']}", headers=h)
    rest = client.get("/me/payment-methods", headers=h).json()
    assert len(rest) == 1 and rest[0]["is_default"]      # default falls to the remaining one
    assert client.post("/me/payment-methods", headers=h, json={"kind": "card", "label": "X", "last4": "12"}).status_code == 422


def test_payment_history_lists_only_own_payments(client, buyer, farmer, listing):
    oid = _order(client, buyer, listing, paid=False)
    p = client.post("/payments/checkout", headers=buyer["headers"], json={"order_id": oid, "method": "card", "card_last4": "4242"}).json()
    assert client.post(f"/payments/{p['id']}/confirm", headers=buyer["headers"]).status_code == 200
    hist = client.get("/payments/mine", headers=buyer["headers"]).json()
    assert len(hist) == 1 and hist[0]["status"] == "paid" and hist[0]["product_name"] == "Spinach Bunches"


def test_account_status_shows_flag_reason(client, unverified_farmer):
    st = client.get("/me/verification", headers=unverified_farmer["headers"]).json()
    assert st["status"] == "flagged" and st["note"] == "Test flag" and st["email_verified"] is True


def test_farmer_approve_decline_flow(client, buyer, farmer, listing):
    oid = _order(client, buyer, listing, 2)
    assert client.post(f"/orders/{oid}/approve", headers=farmer["headers"]).status_code == 200
    assert client.post(f"/orders/{oid}/approve", headers=farmer["headers"]).status_code == 400   # already approved
    assert client.post(f"/orders/{oid}/cancel", headers=farmer["headers"]).status_code == 200     # still cancellable before pickup
    qty = client.get("/products/mine", headers=farmer["headers"]).json()[0]["quantity"]
    assert qty == 20                                                                              # stock restored


def test_farmer_stats_and_demand(client, buyer, farmer, listing):
    _order(client, buyer, listing)
    s = client.get("/farmers/me/stats", headers=farmer["headers"]).json()
    assert s["orders_total"] == 1 and len(s["weekly_revenue"]) == 8 and s["active_listings"] == 1
    d = client.get("/farmers/me/demand", headers=farmer["headers"]).json()
    assert d[0]["name"] == "Spinach Bunches" and d[0]["category"] == "Vegetables"
