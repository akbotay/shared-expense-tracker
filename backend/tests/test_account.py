from app.models import User
from tests.test_api import PASSWORD, account

NEW_PASSWORD = "new-password-456"


def recovery_code(client, headers, password=PASSWORD):
    return client.post("/api/users/me/recovery-code", headers=headers, json={"password": password})


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def reset(client, email, code, password=NEW_PASSWORD):
    return client.post("/api/auth/reset-password",
                       json={"email": email, "recovery_code": code, "new_password": password})


def test_reset_password_with_recovery_code(client, db):
    user, headers = account(client, "Alice")
    code = recovery_code(client, headers).json()["recovery_code"]
    assert db.get(User, user["id"]).recovery_code_hash.startswith("$argon2id$")
    result = reset(client, user["email"], code.lower())
    assert result.status_code == 200, result.text
    assert result.json()["recovery_code"] != code
    assert login(client, user["email"], PASSWORD).status_code == 401
    assert login(client, user["email"], NEW_PASSWORD).status_code == 200
    assert client.get("/api/users/me", headers=headers).status_code == 401
    assert reset(client, user["email"], code).status_code == 400


def test_reset_rejects_wrong_code_and_unknown_email(client):
    user, _ = account(client, "Alice")
    wrong = reset(client, user["email"], "0000-0000")
    unknown = reset(client, "nobody@example.com", "0000-0000")
    assert wrong.status_code == unknown.status_code == 400
    assert wrong.json() == unknown.json()


def test_reset_is_rate_limited(client):
    user, headers = account(client, "Alice")
    code = recovery_code(client, headers).json()["recovery_code"]
    for _ in range(5):
        assert reset(client, user["email"], "wrong").status_code == 400
    assert reset(client, user["email"], code).status_code == 429


def test_login_is_rate_limited(client):
    user, _ = account(client, "Alice")
    for _ in range(5):
        assert login(client, user["email"], "incorrect").status_code == 401
    assert login(client, user["email"], PASSWORD).status_code == 429


def test_change_password(client):
    user, headers = account(client, "Alice")
    body = {"current_password": "incorrect", "new_password": NEW_PASSWORD}
    assert client.put("/api/users/me/password", headers=headers, json=body).status_code == 400
    body["current_password"] = PASSWORD
    result = client.put("/api/users/me/password", headers=headers, json=body)
    assert result.status_code == 200, result.text
    fresh = {"Authorization": "Bearer " + result.json()["access_token"]}
    assert client.get("/api/users/me", headers=headers).status_code == 401
    assert client.get("/api/users/me", headers=fresh).status_code == 200


def test_recovery_code_requires_authentication_and_password(client):
    _, headers = account(client, "Alice")
    assert recovery_code(client, {}).status_code == 401
    assert recovery_code(client, headers, "incorrect").status_code == 400
