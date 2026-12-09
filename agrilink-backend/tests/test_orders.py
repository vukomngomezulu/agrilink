import pytest


def test_placing_order_decrements_stock(client, buyer, listing):
    r = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 5})
    assert r.status_code == 200, r.text
    order = r.json()
    assert order["quantity"] == 5

    r = client.get("/products")
    product = next(p for p in r.json() if p["id"] == listing["id"])
    assert product["quantity"] == 15  # 20 - 5


def test_cannot_oversell_listing(client, buyer, listing):
    # listing has 20kg; try to order 25kg
    r = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 25})
    assert r.status_code == 400
    assert "stock" in r.json()["detail"].lower()


def test_listing_deactivates_when_stock_hits_zero(client, buyer, listing):
    r = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 20})
    assert r.status_code == 200

    r = client.get("/products")
    assert all(p["id"] != listing["id"] for p in r.json())  # no longer publicly listed

    # a second buyer now can't order it at all — confirms the fix for the original bug
    # (a listing being orderable by unlimited buyers with no stock check)
    r2 = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1})
    assert r2.status_code == 400


def test_two_buyers_cannot_jointly_oversell_one_listing(client, buyer, farmer, listing):
    """The exact bug this feature was built to close: two different buyers
    ordering against the same limited-stock listing shouldn't be able to
    take out more than what's actually available in total."""
    from .conftest import register
    register(client, "buyer", "buyer2@test.com", "Second Buyer")
    login = client.post("/auth/login", json={"email": "buyer2@test.com", "password": "password123"})
    buyer2_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    r1 = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 12})
    assert r1.status_code == 200
    r2 = client.post("/orders", headers=buyer2_headers, json={"product_id": listing["id"], "quantity": 12})
    assert r2.status_code == 400  # only 8kg left, second buyer asked for 12kg


def test_cancel_restores_stock(client, buyer, farmer, listing):
    r = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 6})
    order_id = r.json()["id"]

    r = client.post(f"/orders/{order_id}/cancel", headers=farmer["headers"])
    assert r.status_code == 200

    r = client.get("/products/mine", headers=farmer["headers"])
    product = next(p for p in r.json() if p["id"] == listing["id"])
    assert product["quantity"] == 20  # restored


def test_order_price_reflects_quantity(client, buyer, listing):
    r = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1})
    single_price = r.json()["price"]

    r2 = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 4})
    quad_price = r2.json()["price"]

    assert quad_price == pytest.approx(single_price * 4, rel=0.01)


def test_farmer_sees_incoming_order(client, buyer, farmer, listing):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 2}).json()["id"]
    assert client.get("/orders/farmer", headers=farmer["headers"]).json() == []      # unpaid: not the farmer's business yet
    from .conftest import pay_order
    pay_order(client, buyer, oid)
    r = client.get("/orders/farmer", headers=farmer["headers"])
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["buyer_name"] == buyer["user"]["name"]
