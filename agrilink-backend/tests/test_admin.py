from .conftest import product


def test_verification_queue_lists_farmer(client, farmer, admin):
    r = client.get("/admin/verification-queue", headers=admin["headers"])
    assert r.status_code == 200
    names = [f["name"] for f in r.json()]
    assert farmer["user"]["name"] in names


def test_admin_can_verify_farmer(client, farmer, admin):
    r = client.post(f"/admin/verify/{farmer['user']['id']}", headers=admin["headers"])
    assert r.status_code == 200
    r = client.get("/admin/verification-queue", headers=admin["headers"])
    record = next(f for f in r.json() if f["id"] == farmer["user"]["id"])
    assert record["status"] == "verified"


def test_non_admin_cannot_access_admin_routes(client, farmer):
    r = client.get("/admin/verification-queue", headers=farmer["headers"])
    assert r.status_code == 403


def test_admin_buyers_list(client, buyer, admin):
    r = client.get("/admin/buyers", headers=admin["headers"])
    assert r.status_code == 200
    emails = [b["email"] for b in r.json()]
    assert "buyer@test.com" in emails


def test_admin_can_remove_any_listing(client, farmer, admin, listing):
    url = f"/admin/products/{listing['id']}/remove"
    assert client.post(url, headers=admin["headers"]).status_code == 422                       # a reason is required
    assert client.post(url, headers=admin["headers"], json={"reason": "short"}).status_code == 422
    r = client.post(url, headers=admin["headers"], json={"reason": "Photo shows a different product"})
    assert r.status_code == 200
    r = client.get("/products")
    assert all(p["id"] != listing["id"] for p in r.json())


def test_admin_stats_shape(client, admin, listing):
    r = client.get("/admin/stats", headers=admin["headers"])
    assert r.status_code == 200
    stats = r.json()
    for key in ["total_listings", "total_orders", "avg_freshness_pct", "at_risk_listings",
                "delivered_orders", "transport_providers", "total_delivery_payouts"]:
        assert key in stats
    assert stats["total_listings"] == 1


def test_admin_orders_list_includes_names(client, buyer, farmer, admin, listing):
    client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1})
    r = client.get("/admin/orders", headers=admin["headers"])
    assert r.status_code == 200
    order = r.json()[0]
    assert order["buyer_name"] == buyer["user"]["name"]
    assert order["farmer_name"] == farmer["user"]["name"]


def test_price_model_endpoints_removed(client, admin):
    assert client.get("/admin/price-model-status", headers=admin["headers"]).status_code == 404
    assert client.post("/admin/retrain-price-model", headers=admin["headers"]).status_code == 404


def test_admin_stats_has_dashboard_fields(client, admin, farmer, buyer, listing):
    s = client.get("/admin/stats", headers=admin["headers"]).json()
    for k in ["marketplace_value", "total_farmers", "total_buyers", "pending_verification", "fulfilment_rate_pct"]:
        assert k in s
    # the farmer fixture is verified, so nothing is pending
    assert s["total_farmers"] == 1 and s["pending_verification"] == 0


def test_admin_orders_filters_and_summary(client, admin, buyer, farmer, listing):
    client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1})
    assert len(client.get("/admin/orders?status=pending", headers=admin["headers"]).json()) == 1
    assert client.get("/admin/orders?status=delivered", headers=admin["headers"]).json() == []
    assert client.get("/admin/orders?zone=Eshowe", headers=admin["headers"]).json() == []
    assert client.get("/admin/orders?date_from=2020-01-01&date_to=2099-01-01", headers=admin["headers"]).status_code == 200
    assert client.get("/admin/orders?date_from=garbage", headers=admin["headers"]).status_code == 400
    summ = client.get("/admin/orders/summary", headers=admin["headers"]).json()
    assert summ["orders_today"] == 1 and summ["avg_fulfilment_hours"] is None


def test_zone_toggle_hides_listings_and_blocks_new_ones(client, admin, farmer, buyer, listing):
    assert len(client.get("/products").json()) == 1
    assert client.put("/admin/zones/Ulundi", headers=admin["headers"], json={"active": False}).status_code == 200
    assert client.get("/products").json() == []
    r = client.post("/products", headers=farmer["headers"], json=product(name="Green Beans", base_price=28))
    assert r.status_code == 400
    assert client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).status_code == 400
    client.put("/admin/zones/Ulundi", headers=admin["headers"], json={"active": True})
    assert len(client.get("/products").json()) == 1
    assert client.put("/admin/zones/Atlantis", headers=admin["headers"], json={"active": False}).status_code == 404
    zones = client.get("/admin/zones", headers=admin["headers"]).json()
    assert len(zones) == 6 and all(z["active"] for z in zones)


def test_demand_trend_shape(client, admin):
    t = client.get("/admin/demand-trend?days=30", headers=admin["headers"]).json()
    assert len(t) == 30 and set(t[0]) == {"date", "orders"}


def test_admin_listings_show_top_category_and_price(client, admin, listing):
    row = client.get("/admin/products", headers=admin["headers"]).json()[0]
    assert row["top_category"] == "Vegetables" and row["price"] > 0
