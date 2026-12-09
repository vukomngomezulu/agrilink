from .conftest import product, register


def test_farmer_can_create_listing(client, farmer):
    r = client.post("/products", headers=farmer["headers"], json=product(name="Carrots", base_price=15, quantity=15))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["name"] == "Carrots"
    assert body["quantity"] == 15
    assert body["farmer_verified"] is True  # only verified farmers can list now


def test_listing_shows_verified_once_farmer_is_verified(client, farmer, admin, listing):
    r = client.post(f"/admin/verify/{farmer['user']['id']}", headers=admin["headers"])
    assert r.status_code == 200
    r = client.get("/products")
    product = next(p for p in r.json() if p["id"] == listing["id"])
    assert product["farmer_verified"] is True


def test_public_products_list_excludes_inactive(client, farmer, listing):
    r = client.delete(f"/products/{listing['id']}", headers=farmer["headers"])
    assert r.status_code == 200
    r = client.get("/products")
    assert all(p["id"] != listing["id"] for p in r.json())


def test_farmer_can_only_edit_own_listing(client, farmer, buyer, listing):
    r = client.put(f"/products/{listing['id']}", headers=buyer["headers"], json={"base_price": 1})
    assert r.status_code == 403


def test_farmer_edit_updates_fields(client, farmer, listing):
    r = client.put(f"/products/{listing['id']}", headers=farmer["headers"], json={"base_price": 33, "quantity": 8})
    assert r.status_code == 200
    assert r.json()["base_price"] == 33
    assert r.json()["quantity"] == 8


def test_farmer_mine_endpoint_only_shows_own_listings(client, farmer, buyer, listing):
    # register a second farmer with their own listing
    from .conftest import mark_verified
    register(client, "farmer", "otherfarmer@test.com", "Other Farmer", zone="Eshowe")
    mark_verified("otherfarmer@test.com")
    login = client.post("/auth/login", json={"email": "otherfarmer@test.com", "password": "password123"})
    other_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.post("/products", headers=other_headers, json=product(name="Oranges", category="Fruits", base_price=14, zone="Eshowe")).status_code == 200
    r = client.get("/products/mine", headers=farmer["headers"])
    names = [p["name"] for p in r.json()]
    assert "Spinach Bunches" in names
    assert "Oranges" not in names


def test_unverified_farmer_cannot_list(client, unverified_farmer):
    r = client.post("/products", headers=unverified_farmer["headers"], json=product())
    assert r.status_code == 403


def test_unverified_farmer_listing_hidden_from_buyers(client, unverified_farmer, admin):
    # Admin verifies, farmer lists, admin un-verifies: listing must drop out of the public feed.
    client.post(f"/admin/verify/{unverified_farmer['user']['id']}", headers=admin["headers"])
    pid = client.post("/products", headers=unverified_farmer["headers"], json=product(name="Peas", base_price=44)).json()["id"]
    assert any(p["id"] == pid for p in client.get("/products").json())
    from .conftest import TestingSessionLocal
    from app import models
    db = TestingSessionLocal()
    db.query(models.User).filter(models.User.id == unverified_farmer["user"]["id"]).update({"verified": "pending"})
    db.commit(); db.close()
    assert all(p["id"] != pid for p in client.get("/products").json())


def test_listing_rejects_xss_image_payload(client, farmer):
    r = client.post("/products", headers=farmer["headers"], json=product(image_base64='data:x" onerror="alert(1)'))
    assert r.status_code == 422   # not a clean base64 image data URL


def test_admin_removed_listing_cannot_be_relisted_by_farmer(client, farmer, admin, listing):
    assert client.post(f"/admin/products/{listing['id']}/remove", headers=admin["headers"],
                       json={"reason": "Photo shows a different product"}).status_code == 200
    r = client.put(f"/products/{listing['id']}", headers=farmer["headers"], json={"active": True})
    assert r.status_code == 403


def test_negative_price_rejected(client, farmer):
    r = client.post("/products", headers=farmer["headers"], json=product(base_price=-10))
    assert r.status_code == 422


def test_zero_or_negative_quantity_rejected(client, farmer):
    for bad_qty in (0, -5):
        r = client.post("/products", headers=farmer["headers"], json=product(quantity=bad_qty))
        assert r.status_code == 422, f"quantity={bad_qty} should be rejected"


def test_negative_order_quantity_rejected(client, buyer, listing):
    r = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": -3})
    assert r.status_code == 422


def test_edit_cannot_set_negative_price(client, farmer, listing):
    r = client.put(f"/products/{listing['id']}", headers=farmer["headers"], json={"base_price": -1})
    assert r.status_code == 422


def test_new_top_level_categories_and_filter_groups(client, farmer):
    h = farmer["headers"]
    mk = lambda name, cat, price, **kw: client.post("/products", headers=h, json=product(name=name, category=cat, base_price=price, **kw))
    assert mk("Lettuce", "Vegetables", 14).status_code == 200
    assert mk("Mangoes", "Fruits", 24).status_code == 200
    assert mk("Maize Seed", "Seeds", 63).status_code == 200
    assert mk(None, "Livestock", 15000, livestock_type="Cattle", breed="Nguni", age_months=24).status_code == 200
    assert mk("Lettuce", "Leafy Greens", 14).status_code == 422     # legacy categories can't be used for NEW listings
    # legacy rows created by an older build still group under Vegetables
    from .conftest import TestingSessionLocal
    from app import models
    db = TestingSessionLocal()
    db.add(models.Product(farmer_id=farmer["user"]["id"], name="Old style", category="Leafy Greens", base_price=10,
                          zone="Ulundi", quantity=3))
    db.commit(); db.close()
    names = lambda cat: sorted(p["name"] for p in client.get(f"/products?category={cat}").json())
    assert names("Vegetables") == ["Lettuce", "Old style"]
    assert names("Fruits") == ["Mangoes"] and names("Seeds") == ["Maize Seed"]


def test_seeds_do_not_spoil(client, farmer):
    r = client.post("/products", headers=farmer["headers"], json=product(
        name="Bean Seed", category="Seeds", base_price=80, quantity=3, hours_since_harvest=5000))
    p = r.json()
    assert p["freshness"] == 1.0 and p["band"] == "fresh" and p["price"] == 80     # no hidden demand discount


def test_market_price_handles_all_categories(client, farmer):
    for cat, name in [("Vegetables", "Spinach Bunches"), ("Fruits", "Bananas"), ("Seeds", "Maize Seed")]:
        r = client.get("/products/market-price", headers=farmer["headers"], params={"category": cat, "name": name, "zone": "Eshowe"})
        assert r.status_code == 200, r.text
        m = r.json()
        assert m["market_price"] > 0 and m["min_price"] == round(m["market_price"] * 0.8, 2) and m["max_price"] == round(m["market_price"] * 1.2, 2)


def test_market_price_requires_auth(client):
    r = client.get("/products/market-price", params={"category": "Fruits", "name": "Bananas", "zone": "Eshowe"})
    assert r.status_code in (401, 403)
