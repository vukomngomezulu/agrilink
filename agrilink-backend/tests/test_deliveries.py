from .conftest import pay_order, deliver_order


def _deliver_one_order(client, buyer, farmer, transport, listing, quantity=3):
    r = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": quantity})
    order_id = r.json()["id"]
    pay_order(client, buyer, order_id)
    r = client.post(f"/orders/{order_id}/approve", headers=farmer["headers"])
    assert r.status_code == 200, r.text
    r = client.post(f"/deliveries/{order_id}/accept", headers=transport["headers"])
    assert r.status_code == 200, r.text
    r = deliver_order(client, buyer, transport, order_id)
    assert r.status_code == 200, r.text
    return order_id


def test_delivery_accept_and_deliver(client, buyer, farmer, transport, listing):
    order_id = _deliver_one_order(client, buyer, farmer, transport, listing)

    r = client.get("/orders/mine", headers=buyer["headers"])
    order = next(o for o in r.json() if o["id"] == order_id)
    assert order["status"] == "delivered"


def test_earnings_reflects_delivered_order(client, buyer, farmer, transport, listing):
    _deliver_one_order(client, buyer, farmer, transport, listing)
    r = client.get("/deliveries/earnings", headers=transport["headers"])
    assert r.status_code == 200
    data = r.json()
    assert data["total"] > 0
    assert len(data["entries"]) == 1
    entry = data["entries"][0]
    assert entry["product_name"] == "Spinach Bunches"
    assert entry["zone"] == "Ulundi"


def test_rate_order_and_review_visible_to_farmer(client, buyer, farmer, transport, listing):
    order_id = _deliver_one_order(client, buyer, farmer, transport, listing)
    r = client.post("/orders/rate", headers=buyer["headers"], json={
        "order_id": order_id, "freshness_value": 5, "farmer_value": 4,
        "comment": "Fresh and on time.",
    })
    assert r.status_code == 200

    r = client.get(f"/farmers/{farmer['user']['id']}/reviews")
    assert r.status_code == 200
    reviews = r.json()
    assert len(reviews) == 1
    assert reviews[0]["comment"] == "Fresh and on time."
    assert reviews[0]["value"] == 4


def test_cannot_rate_order_twice(client, buyer, farmer, transport, listing):
    order_id = _deliver_one_order(client, buyer, farmer, transport, listing)
    payload = {"order_id": order_id, "freshness_value": 5, "farmer_value": 5, "comment": None}
    r1 = client.post("/orders/rate", headers=buyer["headers"], json=payload)
    assert r1.status_code == 200
    r2 = client.post("/orders/rate", headers=buyer["headers"], json=payload)
    assert r2.status_code == 400


def test_farmer_rating_average_updates_on_product_listing(client, buyer, farmer, transport, listing):
    order_id = _deliver_one_order(client, buyer, farmer, transport, listing)
    client.post("/orders/rate", headers=buyer["headers"], json={
        "order_id": order_id, "freshness_value": 5, "farmer_value": 3, "comment": None,
    })
    r = client.get("/products/mine", headers=farmer["headers"])
    product = r.json()[0]
    assert product["farmer_rating_avg"] == 3.0
    assert product["farmer_rating_count"] == 1


def test_cannot_accept_already_accepted_delivery(client, buyer, farmer, transport, listing):
    r = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1})
    order_id = r.json()["id"]
    pay_order(client, buyer, order_id)
    client.post(f"/orders/{order_id}/approve", headers=farmer["headers"])
    r1 = client.post(f"/deliveries/{order_id}/accept", headers=transport["headers"])
    assert r1.status_code == 200
    r2 = client.post(f"/deliveries/{order_id}/accept", headers=transport["headers"])
    assert r2.status_code == 400


def test_driver_cannot_accept_unapproved_order(client, buyer, farmer, transport, listing):
    order_id = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    pay_order(client, buyer, order_id)
    assert client.get("/deliveries/pending", headers=transport["headers"]).json() == []
    assert client.post(f"/deliveries/{order_id}/accept", headers=transport["headers"]).status_code == 400


def test_approved_order_appears_in_queue_with_route_details(client, buyer, farmer, transport, listing):
    order_id = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 2}).json()["id"]
    pay_order(client, buyer, order_id)
    client.post(f"/orders/{order_id}/approve", headers=farmer["headers"])
    queue = client.get("/deliveries/pending", headers=transport["headers"]).json()
    assert len(queue) == 1
    d = queue[0]
    # PII is masked in the open queue: only a first name, and no street address,
    # until a driver actually claims the job.
    assert d["pickup_farm"] == farmer["user"]["name"]
    assert d["buyer_name"] == buyer["user"]["name"].split(" ")[0]
    assert d["delivery_address"] is None
    assert d["distance_km"] > 0 and d["payout_estimate"] > 0
    # once claimed, the assigned driver sees the full name and address
    client.post(f"/deliveries/{order_id}/accept", headers=transport["headers"])
    mine = client.get("/deliveries/mine", headers=transport["headers"]).json()[0]
    assert mine["buyer_name"] == buyer["user"]["name"]


def test_driver_summary_and_profile(client, buyer, farmer, transport, listing):
    _deliver_one_order(client, buyer, farmer, transport, listing)
    s = client.get("/deliveries/summary", headers=transport["headers"]).json()
    assert s["total_trips"] == 1 and s["today_deliveries"] == 1 and s["earnings_today"] > 0
    assert len(s["by_zone"]) == 6
    prof = client.get("/deliveries/profile", headers=transport["headers"]).json()
    assert prof["total_deliveries"] == 1
    hist = client.get("/deliveries/history", headers=transport["headers"]).json()
    assert len(hist) == 1


def test_buyer_can_return_delivered_order_and_rate_driver(client, buyer, farmer, transport, listing):
    order_id = _deliver_one_order(client, buyer, farmer, transport, listing)
    r = client.post("/orders/rate", headers=buyer["headers"], json={
        "order_id": order_id, "freshness_value": 4, "farmer_value": 4, "driver_value": 5})
    assert r.status_code == 200
    assert client.get("/deliveries/profile", headers=transport["headers"]).json()["rating"] == 5.0
    ret = client.post(f"/orders/{order_id}/return", headers=buyer["headers"], json={"reason": "Wilted on arrival"})
    # v0.8: a return is only a REQUEST - nothing is refunded until an admin approves it
    assert ret.status_code == 200 and ret.json()["refunded"] is False and ret.json()["status"] == "return_requested"
    order = next(o for o in client.get("/orders/mine", headers=buyer["headers"]).json() if o["id"] == order_id)
    assert order["status"] == "return_requested" and order["return_reason"] == "Wilted on arrival"
    assert client.get(f"/payments/order/{order_id}", headers=buyer["headers"]).json()["status"] == "paid"


def test_cannot_return_undelivered_order(client, buyer, listing):
    order_id = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    pay_order(client, buyer, order_id)
    assert client.post(f"/orders/{order_id}/return", headers=buyer["headers"], json={"reason": "Changed my mind"}).status_code == 400
