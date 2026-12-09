"""Tests for the v0.7 features: 2FA (email-based since v0.8), hand-off code,
live tracking, messaging, account export/erasure, image file storage."""
import pytest
from .conftest import pay_order, register, product


from .conftest import PNG as _PNG   # a real, decodable 1x1 PNG


def _accepted_order(client, buyer, farmer, transport, listing, claim=True):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 2}).json()["id"]
    pay_order(client, buyer, oid)
    client.post(f"/orders/{oid}/approve", headers=farmer["headers"])
    if claim:
        client.post(f"/deliveries/{oid}/accept", headers=transport["headers"])
    return oid


# ---- #7 2FA (emailed code) -------------------------------------------------
def test_email_2fa_enrol_enable_and_login_challenge(client):
    from app import mailer
    reg = register(client, "buyer", "tee@test.com", "Tee Person")
    h = {"Authorization": "Bearer " + reg["access_token"]}
    start = client.post("/auth/2fa/start", headers=h).json()
    assert start["ok"] and start["sent_to"] == "t***e@test.com"
    assert start["sandbox_code"] in mailer.last_to("tee@test.com")["body"]     # the code was emailed
    assert client.post("/auth/2fa/enable", headers=h, json={"code": "000000" if start["sandbox_code"] != "000000" else "111111"}).status_code == 400
    assert client.post("/auth/2fa/enable", headers=h, json={"code": start["sandbox_code"]}).json()["email_2fa_enabled"] is True
    # now a plain login returns a challenge, not a session, and emails a code
    r = client.post("/auth/login", json={"email": "tee@test.com", "password": "password123"}).json()
    assert r.get("twofa_required") is True and "access_token" not in r
    assert r["sandbox_code"] in mailer.last_to("tee@test.com")["body"]
    assert client.post("/auth/login/2fa", json={"login_token": r["login_token"], "code": "000000" if r["sandbox_code"] != "000000" else "111111"}).status_code == 400
    done = client.post("/auth/login/2fa", json={"login_token": r["login_token"], "code": r["sandbox_code"]})
    assert done.status_code == 200 and "access_token" in done.json()
    # codes are single-use
    assert client.post("/auth/login/2fa", json={"login_token": r["login_token"], "code": r["sandbox_code"]}).status_code == 400
    # turning it off needs the password
    h2 = {"Authorization": "Bearer " + done.json()["access_token"]}
    assert client.post("/auth/2fa/disable", headers=h2, json={"password": "nope"}).status_code == 400
    assert client.post("/auth/2fa/disable", headers=h2, json={"password": "password123"}).status_code == 200
    assert "access_token" in client.post("/auth/login", json={"email": "tee@test.com", "password": "password123"}).json()


# ---- #8 hand-off code -----------------------------------------------------
def test_delivery_requires_correct_handoff_code(client, buyer, farmer, transport, listing):
    oid = _accepted_order(client, buyer, farmer, transport, listing)
    order = next(o for o in client.get("/orders/mine", headers=buyer["headers"]).json() if o["id"] == oid)
    assert order["handoff_code"] and len(order["handoff_code"]) == 4
    assert client.post(f"/deliveries/{oid}/deliver", headers=transport["headers"], json={"code": "0000"}).status_code == 400 \
        or order["handoff_code"] == "0000"
    ok = client.post(f"/deliveries/{oid}/deliver", headers=transport["headers"], json={"code": order["handoff_code"]})
    assert ok.status_code == 200


def test_driver_never_sees_handoff_code(client, buyer, farmer, transport, listing):
    _accepted_order(client, buyer, farmer, transport, listing)
    q = client.get("/deliveries/pending", headers=transport["headers"]).json()
    mine = client.get("/deliveries/mine", headers=transport["headers"]).json()
    for d in q + mine:
        assert "handoff_code" not in d


# ---- #1/#2/#4 live tracking ----------------------------------------------
def test_live_tracking_updates_and_buyer_can_read(client, buyer, farmer, transport, listing):
    oid = _accepted_order(client, buyer, farmer, transport, listing)
    r = client.post(f"/deliveries/{oid}/location", headers=transport["headers"], json={"lat": -28.78, "lng": 32.03})
    assert r.status_code == 200
    loc = client.get(f"/orders/{oid}/location", headers=buyer["headers"]).json()
    assert loc["lat"] == -28.78 and loc["lng"] == 32.03 and loc["status"] == "transit"


def test_geofence_flags_arrival_at_dropoff(client, buyer, farmer, transport, listing):
    # buyer fixture zone is Ulundi; drop-off centroid ~ (-28.325, 31.417)
    oid = _accepted_order(client, buyer, farmer, transport, listing)
    r = client.post(f"/deliveries/{oid}/location", headers=transport["headers"], json={"lat": -28.325, "lng": 31.417})
    assert r.json()["arrived_dropoff"] is True


def test_other_buyer_cannot_read_location(client, buyer, farmer, transport, listing):
    oid = _accepted_order(client, buyer, farmer, transport, listing)
    client.post(f"/deliveries/{oid}/location", headers=transport["headers"], json={"lat": -28.78, "lng": 32.03})
    register(client, "buyer", "nosy@test.com", "Nosy Parker")
    nosy = {"Authorization": "Bearer " + client.post("/auth/login", json={"email": "nosy@test.com", "password": "password123"}).json()["access_token"]}
    assert client.get(f"/orders/{oid}/location", headers=nosy).status_code == 403


# ---- #13 messaging --------------------------------------------------------
def test_order_messaging_between_buyer_and_farmer(client, buyer, farmer, listing):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    pay_order(client, buyer, oid)
    r = client.post(f"/messages/order/{oid}", headers=buyer["headers"], json={"body": "Is it ready?"})
    assert r.status_code == 200
    seen = client.get(f"/messages/order/{oid}", headers=farmer["headers"]).json()
    assert len(seen) == 1 and seen[0]["body"] == "Is it ready?" and seen[0]["mine"] is False
    threads = client.get("/messages/threads", headers=farmer["headers"]).json()
    assert threads and threads[0]["order_id"] == oid


def test_outsider_cannot_read_order_messages(client, buyer, farmer, transport, listing):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    pay_order(client, buyer, oid)
    # transport isn't assigned to this order
    assert client.get(f"/messages/order/{oid}", headers=transport["headers"]).status_code == 403


# ---- #9 export & erasure --------------------------------------------------
def test_export_my_data(client, buyer, listing):
    client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1})
    data = client.get("/me/export", headers=buyer["headers"]).json()
    assert data["profile"]["email"] == "buyer@test.com" and "orders" in data


def test_account_deletion_anonymises_and_revokes(client, listing):
    register(client, "buyer", "bye@test.com", "Bye Bye")
    tok = client.post("/auth/login", json={"email": "bye@test.com", "password": "password123"}).json()["access_token"]
    h = {"Authorization": "Bearer " + tok}
    assert client.request("DELETE", "/me", headers=h, json={"password": "wrong"}).status_code == 400
    assert client.request("DELETE", "/me", headers=h, json={"password": "password123"}).status_code == 200
    assert client.get("/auth/me", headers=h).status_code == 401   # session revoked
    assert client.post("/auth/login", json={"email": "bye@test.com", "password": "password123"}).status_code == 401


# ---- #11 image storage (web push was removed in v0.8) --------------------
def test_push_endpoints_removed(client, buyer):
    assert client.get("/realtime/vapid-public-key").status_code == 404
    assert client.post("/realtime/push-subscribe", headers=buyer["headers"],
                       json={"endpoint": "http://169.254.169.254/", "keys": {"p256dh": "x", "auth": "y"}}).status_code == 404


def test_product_image_stored_as_file_and_served(client, farmer):
    p = client.post("/products", headers=farmer["headers"], json=product(image_base64=_PNG)).json()
    assert p["image_url"] and p["image_base64"] is None     # not inlined
    img = client.get(f"/products/{p['id']}/image")
    assert img.status_code == 200 and img.headers["content-type"].startswith("image/")
    thumb = client.get(f"/products/{p['id']}/image?thumb=true")
    assert thumb.status_code == 200


# ---- #12 search -----------------------------------------------------------
def test_search_and_sort(client, farmer):
    for n, pr in [("Tomatoes", 20), ("Spinach Bunches", 25), ("Maize Seed", 60)]:
        cat = "Seeds" if "Seed" in n else "Vegetables"
        assert client.post("/products", headers=farmer["headers"], json=product(name=n, category=cat, base_price=pr)).status_code == 200
    names = [p["name"] for p in client.get("/products?q=tomato").json()]
    assert names == ["Tomatoes"]
    prices = [p["base_price"] for p in client.get("/products?sort=price_asc").json()]
    assert prices == sorted(prices)
