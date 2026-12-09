from tests.conftest import reg_payload, register


def test_register_and_login(client):
    r = register(client, "buyer", "sipho@test.com", "Sipho Dlamini")
    assert r["user"]["email"] == "sipho@test.com"

    r = client.post("/auth/login", json={"email": "sipho@test.com", "password": "password123"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_login_wrong_password_rejected(client):
    client.post("/auth/register", json=reg_payload("buyer", "sipho2@test.com", "Sipho Dlamini"))
    r = client.post("/auth/login", json={"email": "sipho2@test.com", "password": "wrongpass"})
    assert r.status_code == 401


def test_duplicate_email_rejected(client):
    payload = reg_payload("buyer", "dupe@test.com", "Sipho Dlamini")
    register(client, "buyer", "dupe@test.com", "Sipho Dlamini")      # registered + email confirmed
    r2 = client.post("/auth/register", json=payload)
    assert r2.status_code == 400


def test_admin_role_cannot_self_register(client):
    r = client.post("/auth/register", json=reg_payload("admin", "sneaky@test.com", "Sneaky Person"))
    assert r.status_code == 400


def test_new_farmer_starts_unverified(client):
    data = client.post("/auth/register", json=reg_payload("farmer", "freshfarmer@test.com", "Fresh Farmer")).json()
    assert data["verification_required"] is True and "access_token" not in data     # must enter the emailed code first


def test_unauthenticated_request_rejected(client):
    r = client.get("/orders/mine")
    assert r.status_code in (401, 403)


def _reset_token(client, email):
    """Full forgot-password journey: request OTP, verify it, get the reset token."""
    otp = client.post("/auth/forgot-password", json={"email": email}).json()["sandbox_otp"]
    r = client.post("/auth/verify-otp", json={"email": email, "otp": otp})
    assert r.status_code == 200, r.text
    return r.json()["reset_token"]


def _make(client, email, name="Reset Me"):
    register(client, "buyer", email, name)


def test_otp_flow_allows_reset(client):
    _make(client, "reset@test.com")
    token = _reset_token(client, "reset@test.com")
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "brandnewpass1"}).status_code == 200
    assert client.post("/auth/login", json={"email": "reset@test.com", "password": "password123"}).status_code == 401
    assert client.post("/auth/login", json={"email": "reset@test.com", "password": "brandnewpass1"}).status_code == 200


def test_wrong_otp_rejected_and_locks_after_five_tries(client):
    _make(client, "otp@test.com")
    good = client.post("/auth/forgot-password", json={"email": "otp@test.com"}).json()["sandbox_otp"]
    wrong = "000000" if good != "000000" else "111111"
    for _ in range(5):
        assert client.post("/auth/verify-otp", json={"email": "otp@test.com", "otp": wrong}).status_code == 400
    # even the right code is refused now - must request a fresh one
    assert client.post("/auth/verify-otp", json={"email": "otp@test.com", "otp": good}).status_code == 400
    fresh = client.post("/auth/forgot-password", json={"email": "otp@test.com"}).json()["sandbox_otp"]
    assert client.post("/auth/verify-otp", json={"email": "otp@test.com", "otp": fresh}).status_code == 200


def test_resend_invalidates_previous_otp(client):
    _make(client, "resend@test.com")
    first = client.post("/auth/forgot-password", json={"email": "resend@test.com"}).json()["sandbox_otp"]
    second = client.post("/auth/forgot-password", json={"email": "resend@test.com"}).json()["sandbox_otp"]
    if first != second:
        assert client.post("/auth/verify-otp", json={"email": "resend@test.com", "otp": first}).status_code == 400
    assert client.post("/auth/verify-otp", json={"email": "resend@test.com", "otp": second}).status_code == 200


def test_otp_is_single_use(client):
    _make(client, "once@test.com", "Once")
    otp = client.post("/auth/forgot-password", json={"email": "once@test.com"}).json()["sandbox_otp"]
    assert client.post("/auth/verify-otp", json={"email": "once@test.com", "otp": otp}).status_code == 200
    assert client.post("/auth/verify-otp", json={"email": "once@test.com", "otp": otp}).status_code == 400


def test_reset_token_is_single_use(client):
    _make(client, "tok@test.com", "Tok")
    token = _reset_token(client, "tok@test.com")
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "firstchange1"}).status_code == 200
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "secondchange1"}).status_code == 400


def test_invalid_reset_token_rejected(client):
    r = client.post("/auth/reset-password", json={"token": "not-a-real-token", "new_password": "whatever123"})
    assert r.status_code == 400


def test_forgot_password_unknown_email_does_not_error(client):
    """Unknown addresses get a normal 200 with no code, so the endpoint
    can't be used to discover which emails are registered."""
    r = client.post("/auth/forgot-password", json={"email": "nobody@test.com"})
    assert r.status_code == 200
    assert r.json()["sandbox_otp"] is None


def test_reset_rejects_short_password(client):
    _make(client, "shorty@test.com", "Shorty")
    token = _reset_token(client, "shorty@test.com")
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "short"}).status_code == 422


def test_register_with_full_profile_fields(client):
    r = client.post("/auth/register", json={
        "first_name": "Nomsa", "last_name": "Dlamini", "email": "Nomsa@Test.com", "username": "nomsa_d",
        "phone": "0821234567", "address": "12 Farm Rd, Eshowe", "password": "password123", "role": "farmer", "zone": "Eshowe",
        "gender": "Female", "date_of_birth": "1990-01-01"})
    assert r.status_code == 200, r.text
    v = client.post("/auth/register/verify", json={"verify_token": r.json()["verify_token"], "code": r.json()["sandbox_code"]})
    u = v.json()["user"]
    assert u["name"] == "Nomsa Dlamini" and u["username"] == "nomsa_d" and u["email"] == "nomsa@test.com"
    assert u["phone"] == "082 123 4567" and u["gender"] == "Female" and u["date_of_birth"] == "1990-01-01" and u["verified"] == "verified"
    # can log in with username too
    assert client.post("/auth/login", json={"email": "nomsa_d", "password": "password123"}).status_code == 200


def test_username_must_be_unique_and_valid(client):
    register(client, "buyer", "a@test.com", "Amy Bee", username="sam_1")
    assert client.post("/auth/register", json=reg_payload("buyer", "b@test.com", "Amy Bee", username="SAM_1")).status_code == 400
    assert client.post("/auth/register", json=reg_payload("buyer", "c@test.com", "Amy Bee", username="no spaces!")).status_code == 422


def test_register_needs_a_name(client):
    p = reg_payload("buyer", "x@test.com")
    del p["first_name"], p["last_name"]
    assert client.post("/auth/register", json=p).status_code == 422


def test_password_change_invalidates_old_tokens(client, buyer):
    """A token issued before a password change must stop working (A3)."""
    old = buyer["headers"]
    assert client.get("/auth/me", headers=old).status_code == 200
    client.post("/auth/change-password", headers=old,
                json={"current_password": "password123", "new_password": "newpassword1"})
    assert client.get("/auth/me", headers=old).status_code == 401   # old session revoked


def test_password_reset_invalidates_old_tokens(client):
    register(client, "buyer", "rev@test.com", "Rev Person")
    tok = client.post("/auth/login", json={"email": "rev@test.com", "password": "password123"}).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    assert client.get("/auth/me", headers=h).status_code == 200
    otp = client.post("/auth/forgot-password", json={"email": "rev@test.com"}).json()["sandbox_otp"]
    rtok = client.post("/auth/verify-otp", json={"email": "rev@test.com", "otp": otp}).json()["reset_token"]
    client.post("/auth/reset-password", json={"token": rtok, "new_password": "brandnewpass1"})
    assert client.get("/auth/me", headers=h).status_code == 401   # token from before the reset is dead


def test_profile_update_change_password_and_preferences(client, buyer):
    h = buyer["headers"]
    r = client.put("/auth/me", headers=h, json={"first_name": "Sipho", "last_name": "Zulu", "phone": "083 111 2222", "zone": "Eshowe"})
    assert r.status_code == 200 and r.json()["name"] == "Sipho Zulu" and r.json()["zone"] == "Eshowe"
    assert client.post("/auth/change-password", headers=h, json={"current_password": "nope", "new_password": "newpassword1"}).status_code == 400
    changed = client.post("/auth/change-password", headers=h, json={"current_password": "password123", "new_password": "newpassword1"})
    assert changed.status_code == 200
    # the change rotates the session, so continue with the fresh token it returns
    h = {"Authorization": "Bearer " + changed.json()["access_token"]}
    assert client.post("/auth/login", json={"email": "buyer@test.com", "password": "newpassword1"}).status_code == 200
    prefs = client.put("/auth/preferences", headers=h, json={"language": "zu", "notifications": {"promotions": False}}).json()
    assert prefs["language"] == "zu" and prefs["notifications"]["promotions"] is False and prefs["notifications"]["order_updates"] is True
