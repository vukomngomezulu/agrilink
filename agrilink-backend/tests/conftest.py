import os

# Set before importing the app so module-level config picks these up.
os.environ["AGRILINK_ENV_FILE"] = "none"                              # never read a developer's real .env (it may hold a Resend key)
os.environ.setdefault("AGRILINK_SECRET_KEY", "test-secret-stable")   # stable tokens across the test run
os.environ.setdefault("AGRILINK_EXPOSE_OTP", "1")                    # sandbox: reset code returned so tests can read it
os.environ.setdefault("AGRILINK_DISABLE_SCHEDULER", "1")             # no background sweep thread during tests
os.environ.setdefault("AGRILINK_RATELIMIT", "off")                   # don't throttle repeated fixture logins
import tempfile as _tf
os.environ.setdefault("AGRILINK_OUTBOX_DIR", _tf.mkdtemp(prefix="agrilink-outbox-"))   # local emails go here, not the repo
os.environ.setdefault("AGRILINK_MEDIA_DIR", _tf.mkdtemp(prefix="agrilink-media-"))

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app

SQLALCHEMY_TEST_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def fresh_db():
    """Every test gets a completely empty, freshly-created schema — no
    shared state between tests, no dependence on run order."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


# A real 1x1 PNG - listings must carry a decodable photo.
PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def sa_id(dob="850312", female=True, seq=0, citizen="0"):
    """Build a valid South African ID number (Luhn check digit) for tests."""
    gender = (1000 + seq) if female else (5000 + seq)
    body = f"{dob}{gender:04d}{citizen}8"
    total = 0
    for i, ch in enumerate(reversed(body + "0")):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return body + str((10 - total % 10) % 10)


def reg_payload(role, email, name="Test User", zone="Ulundi", **extra):
    first, _, last = name.partition(" ")
    p = {"first_name": first, "last_name": last or "Tester", "email": email, "password": "password123",
         "role": role, "zone": zone, "phone": "082 555 0101", "address": "14 Main Road, " + zone}
    if role in ("farmer", "transport"):
        p.update(gender="Female", date_of_birth="1990-03-15")
    if role == "transport":
        p.update(vehicle_type="Bakkie", vehicle_reg="NP 12 AB GP")
    p.update(extra)
    return p


def register(client, role, email, name="Test User", zone="Ulundi", **extra):
    """Register AND enter the emailed verification code (sandbox mode returns it),
    so callers get a signed-in, verified account like before v0.9."""
    r = client.post("/auth/register", json=reg_payload(role, email, name, zone, **extra))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["verification_required"] is True and "access_token" not in body
    v = client.post("/auth/register/verify", json={"verify_token": body["verify_token"], "code": body["sandbox_code"]})
    assert v.status_code == 200, v.text
    return v.json()


def product(**kw):
    """A valid listing payload (name from the catalog, price inside the band)."""
    p = {"name": "Cabbage", "category": "Vegetables", "base_price": 12, "zone": "Ulundi",
         "quantity": 20, "image_base64": PNG, "image_check": "match"}
    p.update(kw)
    return p


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def mark_verified(email):
    """Flip a farmer to 'verified' directly in the DB (what an admin would do),
    so tests that need a farmer who can publish listings don't each have to run
    the admin verification flow."""
    from app import models
    db = TestingSessionLocal()
    u = db.query(models.User).filter(models.User.email == email).first()
    if u:
        u.verified = "verified"
        db.commit()
    db.close()


@pytest.fixture
def farmer(client):
    """A VERIFIED farmer (verification gating now blocks unverified farmers from
    listing - see test_products for the gate itself)."""
    data = register(client, "farmer", "farmer@test.com", name="Farmer Test")
    mark_verified("farmer@test.com")
    data["user"]["verified"] = "verified"
    return {"token": data["access_token"], "user": data["user"], "headers": auth_headers(data["access_token"])}


@pytest.fixture
def unverified_farmer(client):
    """A farmer whose account is not 'verified' (v0.9: flagged by an admin)."""
    data = register(client, "farmer", "pending@test.com", name="Pending Farmer")
    db = TestingSessionLocal()
    from app import models as _m
    db.query(_m.User).filter(_m.User.email == "pending@test.com").update({"verified": "flagged", "verification_note": "Test flag"})
    db.commit(); db.close()
    data["user"]["verified"] = "flagged"
    return {"token": data["access_token"], "user": data["user"], "headers": auth_headers(data["access_token"])}


@pytest.fixture
def buyer(client):
    data = register(client, "buyer", "buyer@test.com", name="Buyer Test")
    return {"token": data["access_token"], "user": data["user"], "headers": auth_headers(data["access_token"])}


@pytest.fixture
def transport(client):
    """A VERIFIED driver (unverified drivers can't see or claim deliveries)."""
    data = register(client, "transport", "transport@test.com", name="Transport Test")
    mark_verified("transport@test.com")
    return {"token": data["access_token"], "user": data["user"], "headers": auth_headers(data["access_token"])}


@pytest.fixture
def admin(client):
    from app import models, auth as auth_module
    db = TestingSessionLocal()
    user = models.User(
        name="Admin Test", email="admin@test.com",
        hashed_password=auth_module.hash_password("password123"),
        role="admin", zone="Ulundi", verified="verified",
    )
    db.add(user)
    db.commit()
    db.close()
    r = client.post("/auth/login", json={"email": "admin@test.com", "password": "password123"})
    assert r.status_code == 200, r.text
    data = r.json()
    return {"token": data["access_token"], "user": data["user"], "headers": auth_headers(data["access_token"])}


@pytest.fixture
def listing(client, farmer):
    """A ready-to-order produce listing owned by the `farmer` fixture."""
    r = client.post("/products", headers=farmer["headers"], json=product(
        name="Spinach Bunches", base_price=30, quantity=20))
    assert r.status_code == 200, r.text
    return r.json()


def deliver_order(client, buyer, transport, order_id):
    """Mark an in-transit order delivered, supplying the hand-off code the buyer
    can see on the order (the driver must enter it)."""
    order = next(o for o in client.get("/orders/mine", headers=buyer["headers"]).json() if o["id"] == order_id)
    code = order.get("handoff_code")
    body = {"code": code} if code else None
    return client.post(f"/deliveries/{order_id}/deliver", headers=transport["headers"], json=body)


def pay_order(client, buyer, order_id, method="card", last4="4242"):
    """Pay for an order through the sandbox gateway (the farmer only sees paid orders)."""
    body = {"order_id": order_id, "method": method}
    if method == "card":
        body.update(card_last4=last4, card_brand="Visa")
    pay = client.post("/payments/checkout", headers=buyer["headers"], json=body)
    assert pay.status_code == 200, pay.text
    done = client.post(f"/payments/{pay.json()['id']}/confirm", headers=buyer["headers"])
    assert done.status_code == 200, done.text
    return done.json()
