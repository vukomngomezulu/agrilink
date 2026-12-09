"""v0.9: date of birth instead of the SA ID number, email verification code at
registration, admin flag / unflag with an emailed reason, and buyer ratings of
the product, the delivery and the app experience."""
from datetime import date, timedelta

import pytest

from app import mailer, models
from .conftest import (TestingSessionLocal, auth_headers, deliver_order, pay_order, product,
                       reg_payload, register)


def _err(r):
    d = r.json().get("detail")
    return " ".join(x.get("msg", "") for x in d) if isinstance(d, list) else str(d)


def _db_user(email):
    db = TestingSessionLocal()
    u = db.query(models.User).filter(models.User.email == email).first()
    db.close()
    return u


# ------------------------------------------------- date of birth, no ID number
@pytest.mark.parametrize("over,needle", [
    ({"date_of_birth": None}, "date of birth is required"),
    ({"date_of_birth": (date.today() - timedelta(days=17 * 365)).isoformat()}, "18"),
    ({"date_of_birth": (date.today() + timedelta(days=3)).isoformat()}, "future"),
    ({"date_of_birth": "1900-01-01"}, "check the year"),
    ({"date_of_birth": "31-12-1990"}, "date"),
    ({"gender": None}, "gender"),
])
def test_farmer_and_driver_need_a_valid_date_of_birth(client, over, needle):
    for role in ("farmer", "transport"):
        r = client.post("/auth/register", json=reg_payload(role, f"{role}@test.com", "Some One", **over))
        assert r.status_code == 422, r.text
        assert needle.lower() in _err(r).lower()


def test_id_number_is_no_longer_collected(client):
    r = client.post("/auth/register", json=reg_payload("farmer", "f@test.com", "Farm Er", id_number="9003151011082"))
    assert r.status_code == 200                       # an extra field is simply ignored
    u = _db_user("f@test.com")
    assert u.date_of_birth == date(1990, 3, 15) and not hasattr(u, "id_number_enc")


def test_buyers_are_not_asked_for_date_of_birth(client):
    u = register(client, "buyer", "b@test.com", "Buy Er", date_of_birth="2015-01-01")["user"]
    assert u["date_of_birth"] is None


# ----------------------------------------------- emailed verification code
def test_registration_emails_a_code_and_entering_it_verifies_and_signs_in(client):
    mailer.SENT.clear()
    r = client.post("/auth/register", json=reg_payload("farmer", "thandi@test.com", "Thandi Mkhize")).json()
    assert r["verification_required"] is True and r["sent_to"] == "t***i@test.com" and "access_token" not in r
    mail = mailer.last_to("thandi@test.com")
    assert "verification code" in mail["subject"].lower() and r["sandbox_code"] in mail["body"]
    assert _db_user("thandi@test.com").verified == "unverified"
    # can't sign in yet - login just re-sends a code
    login = client.post("/auth/login", json={"email": "thandi@test.com", "password": "password123"}).json()
    assert login["verification_required"] is True and "access_token" not in login
    code = login["sandbox_code"]                                         # the newest code replaces the first
    if code != r["sandbox_code"]:
        assert client.post("/auth/register/verify", json={"verify_token": r["verify_token"], "code": r["sandbox_code"]}).status_code == 400
    ok = client.post("/auth/register/verify", json={"verify_token": login["verify_token"], "code": code})
    assert ok.status_code == 200 and ok.json()["user"]["verified"] == "verified" and ok.json()["access_token"]
    assert "verified" in mailer.last_to("thandi@test.com")["subject"].lower()
    # a verified farmer can list straight away - no admin step
    h = auth_headers(ok.json()["access_token"])
    assert client.post("/products", headers=h, json=product()).status_code == 200
    # and sign in normally from now on
    assert "access_token" in client.post("/auth/login", json={"email": "thandi@test.com", "password": "password123"}).json()


def test_wrong_codes_lock_after_five_tries(client):
    r = client.post("/auth/register", json=reg_payload("buyer", "x@test.com", "Ex Ample")).json()
    wrong = "000000" if r["sandbox_code"] != "000000" else "111111"
    for _ in range(5):
        assert client.post("/auth/register/verify", json={"verify_token": r["verify_token"], "code": wrong}).status_code == 400
    assert client.post("/auth/register/verify", json={"verify_token": r["verify_token"], "code": r["sandbox_code"]}).status_code == 400
    fresh = client.post("/auth/register/resend", json={"verify_token": r["verify_token"]}).json()
    assert client.post("/auth/register/verify", json={"verify_token": fresh["verify_token"], "code": fresh["sandbox_code"]}).status_code == 200


def test_unconfirmed_registration_can_be_redone_but_confirmed_email_cannot(client):
    first = client.post("/auth/register", json=reg_payload("buyer", "redo@test.com", "Re Do")).json()
    again = client.post("/auth/register", json=reg_payload("buyer", "redo@test.com", "Re Do", phone="083 111 2222"))
    assert again.status_code == 200                                      # typo fixed, new code sent
    client.post("/auth/register/verify", json={"verify_token": again.json()["verify_token"], "code": again.json()["sandbox_code"]})
    assert client.post("/auth/register", json=reg_payload("buyer", "redo@test.com", "Re Do")).status_code == 400
    assert client.post("/auth/register/verify", json={"verify_token": first["verify_token"], "code": "123456"}).status_code == 400


def test_verify_token_is_not_a_session(client):
    r = client.post("/auth/register", json=reg_payload("buyer", "tok@test.com", "To Ken")).json()
    assert client.get("/auth/me", headers=auth_headers(r["verify_token"])).status_code == 401


def test_seeded_and_older_accounts_without_the_flag_still_sign_in(client):
    db = TestingSessionLocal()
    from app import auth as a
    db.add(models.User(name="Old User", email="old@test.com", hashed_password=a.hash_password("password123"),
                       role="buyer", verified="verified", email_verified=None))
    db.commit(); db.close()
    assert "access_token" in client.post("/auth/login", json={"email": "old@test.com", "password": "password123"}).json()


# ------------------------------------------------------- admin flag / unflag
def test_admin_review_shows_details_and_flag_hides_listings_and_emails_reason(client, admin, farmer, buyer, listing):
    row = next(r for r in client.get("/admin/verification-queue", headers=admin["headers"]).json() if r["email"] == "farmer@test.com")
    assert row["date_of_birth"] == "1990-03-15" and row["age"] >= 36 and row["email_verified"] is True
    assert row["status"] == "verified" and row["listings"] == 1 and "id_number" not in row
    fid = farmer["user"]["id"]
    assert client.post(f"/admin/flag/{fid}", headers=admin["headers"], json={"reason": "bad"}).status_code == 422
    r = client.post(f"/admin/flag/{fid}", headers=admin["headers"], json={"reason": "Your photos are of products you don't sell"})
    assert r.status_code == 200
    mail = mailer.last_to("farmer@test.com")
    assert "flagged" in mail["subject"].lower() and "photos are of products you don't sell" in mail["body"]
    assert all(p["id"] != listing["id"] for p in client.get("/products").json())          # listings hidden
    blocked = client.post("/products", headers=farmer["headers"], json=product())
    assert blocked.status_code == 403 and "flagged" in blocked.json()["detail"]
    assert client.get("/me/verification", headers=farmer["headers"]).json()["note"] == "Your photos are of products you don't sell"
    q = client.get("/admin/verification-queue", headers=admin["headers"]).json()
    assert q[0]["email"] == "farmer@test.com" and q[0]["status"] == "flagged"                # flagged first
    assert client.post(f"/admin/unflag/{fid}", headers=admin["headers"]).status_code == 200
    assert "active again" in mailer.last_to("farmer@test.com")["subject"].lower()
    assert any(p["id"] == listing["id"] for p in client.get("/products").json())


def test_flagged_driver_and_buyer_are_blocked(client, admin, transport, buyer, listing):
    client.post(f"/admin/flag/{transport['user']['id']}", headers=admin["headers"], json={"reason": "Vehicle registration doesn't match"})
    assert client.get("/deliveries/pending", headers=transport["headers"]).status_code == 403
    client.post(f"/admin/flag/{buyer['user']['id']}", headers=admin["headers"], json={"reason": "Too many fake orders placed"})
    r = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1})
    assert r.status_code == 403 and "flagged" in r.json()["detail"]
    buyers = client.get("/admin/verification-queue?role=buyer", headers=admin["headers"]).json()
    assert buyers[0]["status"] == "flagged"


def test_non_admin_cannot_flag(client, farmer, buyer):
    assert client.post(f"/admin/flag/{buyer['user']['id']}", headers=farmer["headers"], json={"reason": "I don't like them"}).status_code == 403


# ---------------------------------------------------------------- ratings
def _delivered(client, buyer, farmer, transport, listing):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    pay_order(client, buyer, oid)
    client.post(f"/orders/{oid}/approve", headers=farmer["headers"])
    client.post(f"/deliveries/{oid}/accept", headers=transport["headers"])
    deliver_order(client, buyer, transport, oid)
    return oid


def test_buyer_rates_product_delivery_farmer_and_app(client, admin, buyer, farmer, transport, listing):
    oid = _delivered(client, buyer, farmer, transport, listing)
    r = client.post("/orders/rate", headers=buyer["headers"], json={
        "order_id": oid, "product_value": 4, "delivery_value": 5, "farmer_value": 3, "app_value": 2,
        "comment": "Good spinach", "app_comment": "Checkout was confusing"})
    assert r.status_code == 200, r.text
    p = next(x for x in client.get("/products").json() if x["id"] == listing["id"])
    assert p["product_rating_avg"] == 4.0 and p["product_rating_count"] == 1
    assert client.get("/deliveries/profile", headers=transport["headers"]).json()["rating"] == 5.0
    fb = client.get("/admin/feedback", headers=admin["headers"]).json()
    assert fb["summary"]["app"] == {"avg": 2.0, "count": 1} and fb["summary"]["delivery"]["avg"] == 5.0
    assert fb["summary"]["product"]["avg"] == 4.0 and fb["summary"]["farmer"]["avg"] == 3.0
    assert fb["recent_app_feedback"][0]["comment"] == "Checkout was confusing" and fb["app_distribution"]["2"] == 1
    assert fb["products"][0]["name"] == "Spinach Bunches"
    assert client.get("/admin/stats", headers=admin["headers"]).json()["app_rating_avg"] == 2.0
    assert client.post("/orders/rate", headers=buyer["headers"], json={"order_id": oid, "product_value": 5, "farmer_value": 5}).status_code == 400
    assert client.get("/admin/feedback", headers=buyer["headers"]).status_code == 403


def test_rating_needs_a_product_score_and_a_delivered_order(client, buyer, farmer, transport, listing):
    oid = client.post("/orders", headers=buyer["headers"], json={"product_id": listing["id"], "quantity": 1}).json()["id"]
    assert client.post("/orders/rate", headers=buyer["headers"], json={"order_id": oid, "product_value": 5, "farmer_value": 5}).status_code == 400
    oid2 = _delivered(client, buyer, farmer, transport, listing)
    assert client.post("/orders/rate", headers=buyer["headers"], json={"order_id": oid2, "farmer_value": 5}).status_code == 422
    assert client.post("/orders/rate", headers=buyer["headers"], json={"order_id": oid2, "product_value": 6, "farmer_value": 5}).status_code == 422


# ------------------------------------------------------------ email over SMTP
def test_smtp_settings_send_through_the_mail_server(client, monkeypatch):
    """The SMTP path (as used with Resend) hands the message to the server,
    logs in, and reports a failure instead of crashing."""
    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout=None, context=None): sent.update(host=host, port=port)
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self, context=None): sent["tls"] = True
        def login(self, u, p): sent["login"] = (u, p)
        def send_message(self, m): sent["to"], sent["subject"] = m["To"], m["Subject"]

    monkeypatch.setenv("AGRILINK_SMTP_HOST", "smtp.resend.com")
    monkeypatch.setenv("AGRILINK_SMTP_PORT", "587")
    monkeypatch.setenv("AGRILINK_SMTP_USER", "resend")
    monkeypatch.setenv("AGRILINK_SMTP_PASSWORD", "re_key")
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)
    assert mailer.send_email("a@test.com", "Hello", "Body", wait=True) is True
    assert sent == {"host": "smtp.resend.com", "port": 587, "tls": True, "login": ("resend", "re_key"),
                    "to": "a@test.com", "subject": "AgriLink: Hello"}

    class Broken(FakeSMTP):
        def login(self, u, p): raise mailer.smtplib.SMTPAuthenticationError(535, b"Invalid API key")
    monkeypatch.setattr(mailer.smtplib, "SMTP", Broken)
    assert mailer.send_email("a@test.com", "Hello", "Body", wait=True) is False
    assert "Invalid API key" in mailer.LAST_ERROR["error"]


# ------------------------------------------------------------- .env settings
def test_env_file_is_loaded_but_terminal_wins(tmp_path, monkeypatch):
    from app import settings
    env = tmp_path / "my.env"
    env.write_text('# comment\nAGRILINK_TEST_A=from-file\nexport AGRILINK_TEST_B="quoted value"\n'
                   'AGRILINK_TEST_C=kept # trailing note\nAGRILINK_TEST_EMPTY=\nAGRILINK_TEST_D=file\n', encoding="utf-8")
    for k in ("AGRILINK_TEST_A", "AGRILINK_TEST_B", "AGRILINK_TEST_C", "AGRILINK_TEST_EMPTY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("AGRILINK_TEST_D", "terminal")
    monkeypatch.setenv("AGRILINK_ENV_FILE", str(env))
    settings.load_env()
    import os
    assert os.environ["AGRILINK_TEST_A"] == "from-file" and os.environ["AGRILINK_TEST_B"] == "quoted value"
    assert os.environ["AGRILINK_TEST_C"] == "kept" and "AGRILINK_TEST_EMPTY" not in os.environ
    assert os.environ["AGRILINK_TEST_D"] == "terminal"                  # the terminal wins over the file
    for k in ("AGRILINK_TEST_A", "AGRILINK_TEST_B", "AGRILINK_TEST_C"):
        monkeypatch.delenv(k, raising=False)


def test_first_start_creates_env_with_a_random_secret(tmp_path, monkeypatch):
    from app import settings
    (tmp_path / ".env.example").write_text(f"AGRILINK_SECRET_KEY={settings.PLACEHOLDER_SECRET}\nAGRILINK_SMTP_HOST=\n", encoding="utf-8")
    monkeypatch.setattr(settings, "BACKEND_DIR", tmp_path)
    monkeypatch.setattr(settings, "EXAMPLE", tmp_path / ".env.example")
    monkeypatch.delenv("AGRILINK_ENV_FILE", raising=False)
    monkeypatch.setenv("AGRILINK_SECRET_KEY", "already-set")            # (so the running app isn't affected)
    settings.load_env()
    text = (tmp_path / ".env").read_text()
    assert settings.PLACEHOLDER_SECRET not in text and len(text.split("=", 1)[1].split()[0]) > 40
    assert "created .env" in settings.startup_summary() and "NOT configured" in settings.startup_summary()


def test_env_file_none_skips_loading(tmp_path, monkeypatch):
    from app import settings
    monkeypatch.setattr(settings, "BACKEND_DIR", tmp_path)
    monkeypatch.setattr(settings, "EXAMPLE", tmp_path / "missing.example")
    monkeypatch.setenv("AGRILINK_ENV_FILE", "none")
    settings.load_env()
    assert not (tmp_path / ".env").exists()


def test_startup_summary_reports_resend(monkeypatch):
    from app import settings
    monkeypatch.setattr(settings, "created_now", False)
    monkeypatch.setenv("AGRILINK_SMTP_HOST", "smtp.resend.com")
    monkeypatch.setenv("AGRILINK_SMTP_PASSWORD", "re_abc")
    monkeypatch.setenv("AGRILINK_MAIL_FROM", "AgriLink <onboarding@resend.dev>")
    assert "email: via smtp.resend.com:587" in settings.startup_summary() and "WARNING" not in settings.startup_summary()
    monkeypatch.setenv("AGRILINK_SMTP_PASSWORD", "re_your_api_key".replace("re_", "xx_"))
    assert "WARNING: Resend API keys start with re_" in settings.startup_summary()
