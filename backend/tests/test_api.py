from uuid import uuid4

import jwt
import pytest
from sqlalchemy import select

from app.models import ExpenseShare, User
from app.services.auth import JWT_SECRET

PASSWORD = "test-password-123"


def account(client, name):
    email = f"{uuid4().hex}@example.com"
    response = client.post("/api/auth/register", json={"name": name, "email": email, "password": PASSWORD})
    assert response.status_code == 201, response.text
    user = response.json()
    result = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert result.status_code == 200, result.text
    return user, {"Authorization": "Bearer " + result.json()["access_token"]}


def group(client, headers):
    result = client.post("/api/groups", headers=headers, json={"name": "Apartment 24"})
    assert result.status_code == 201, result.text
    return result.json()


def join(client, headers, code):
    return client.post("/api/groups/join", headers=headers, json={"join_code": code})


def create_expense(client, headers, gid, payer, ids, amount=100):
    return client.post(f"/api/groups/{gid}/expenses", headers=headers,
                       json={"description": "Groceries", "amount": amount, "payer_id": payer, "participant_ids": ids})


def test_registration_hash_and_duplicate(client, db):
    user, _ = account(client, "Alice")
    saved = db.get(User, user["id"])
    assert saved.password_hash.startswith("$argon2id$")
    assert saved.password_hash != PASSWORD
    assert "password_hash" not in user
    duplicate = client.post("/api/auth/register", json={"name": "Alice", "email": user["email"].upper(), "password": PASSWORD})
    assert duplicate.status_code == 409


def test_login_and_me(client):
    user, headers = account(client, "Alice")
    assert client.get("/api/users/me", headers=headers).json() == user
    wrong = client.post("/api/auth/login", json={"email": user["email"], "password": "incorrect"})
    assert wrong.status_code == 401


def test_protected_requests(client):
    assert client.get("/api/groups").status_code == 401
    assert client.get("/api/groups", headers={"Authorization": "Bearer invalid"}).status_code == 401
    expired = jwt.encode({"sub": "1", "iat": 1, "exp": 2}, JWT_SECRET, algorithm="HS256")
    assert client.get("/api/groups", headers={"Authorization": "Bearer " + expired}).status_code == 401


def test_group_create_and_join(client):
    a, ah = account(client, "Alice")
    b, bh = account(client, "Bob")
    g = group(client, ah)
    assert g["members"][0]["user_id"] == a["id"]
    assert g["role"] == "manager"
    assert client.get("/api/groups", headers=bh).json() == []
    assert client.get(f"/api/groups/{g['id']}", headers=bh).status_code == 404
    assert join(client, bh, g["join_code"].lower()).status_code == 200
    assert join(client, bh, g["join_code"]).status_code == 409
    assert join(client, bh, "0000000000000000").status_code == 404
    assert client.get("/api/groups", headers=bh).json()[0]["member_count"] == 2


def test_create_read_and_rounding(client, db):
    a, ah = account(client, "Alice")
    b, bh = account(client, "Bob")
    c, ch = account(client, "Carol")
    g = group(client, ah)
    assert join(client, bh, g["join_code"]).status_code == 200
    assert join(client, ch, g["join_code"]).status_code == 200
    ids = [a["id"], b["id"], c["id"]]
    r = create_expense(client, ah, g["id"], a["id"], ids, 100)
    assert r.status_code == 201, r.text
    e = r.json()
    assert [s["amount_tiyn"] for s in e["shares"]] == [3334, 3333, 3333]
    assert sum(s.amount_tiyn for s in db.scalars(select(ExpenseShare).where(ExpenseShare.expense_id == e["id"]))) == 10000
    assert client.get(f"/api/expenses/{e['id']}", headers=bh).json()["can_edit"] is False
    detail = client.get(f"/api/groups/{g['id']}", headers=ah).json()
    assert detail["total_tiyn"] == 10000
    assert detail["balance_tiyn"] == 6666
    assert sum(m["balance_tiyn"] for m in detail["members"]) == 0


def test_crud_and_permissions(client, db):
    a, ah = account(client, "Alice")
    b, bh = account(client, "Bob")
    c, ch = account(client, "Carol")
    g = group(client, ah)
    join(client, bh, g["join_code"])
    r = create_expense(client, bh, g["id"], a["id"], [a["id"], b["id"]], 100)
    assert r.status_code == 201, r.text
    e = r.json()
    path = f"/api/expenses/{e['id']}"
    payload = {"description": "Changed", "amount": 200, "payer_id": b["id"], "participant_ids": [a["id"], b["id"]]}
    assert client.put(path, headers=ah, json=payload).status_code == 403
    assert client.delete(path, headers=ah).status_code == 403
    assert client.get(path, headers=ch).status_code == 404
    assert client.put(path, headers=ch, json=payload).status_code == 404
    assert client.get(f"/api/groups/{g['id']}/expenses", headers=ch).status_code == 404
    updated = client.put(path, headers=bh, json=payload)
    assert updated.status_code == 200, updated.text
    assert updated.json()["amount"] == 200
    assert client.get(path, headers=ah).json()["description"] == "Changed"
    assert client.delete(path, headers=bh).status_code == 204
    assert client.get(path, headers=ah).status_code == 404
    assert list(db.scalars(select(ExpenseShare).where(ExpenseShare.expense_id == e["id"]))) == []
    assert client.get(f"/api/groups/{g['id']}", headers=bh).json()["total_tiyn"] == 0


@pytest.mark.parametrize("amount", [0, -1, 1.5, "100", True])
def test_invalid_amount(client, amount):
    a, ah = account(client, "Alice")
    g = group(client, ah)
    assert create_expense(client, ah, g["id"], a["id"], [a["id"]], amount).status_code == 422


def test_invalid_participants_and_payer(client):
    a, ah = account(client, "Alice")
    b, bh = account(client, "Bob")
    g = group(client, ah)
    for payer, ids in [(a["id"], []), (a["id"], [a["id"], a["id"]]), (a["id"], [b["id"]]), (b["id"], [a["id"]])]:
        assert create_expense(client, ah, g["id"], payer, ids).status_code == 422
    assert create_expense(client, bh, g["id"], b["id"], [b["id"]]).status_code == 404
    assert client.get(f"/api/groups/{g['id']}/expenses", headers=ah).json() == []


def test_new_member_does_not_change_shares(client):
    a, ah = account(client, "Alice")
    b, bh = account(client, "Bob")
    c, ch = account(client, "Carol")
    g = group(client, ah)
    join(client, bh, g["join_code"])
    before = create_expense(client, ah, g["id"], a["id"], [a["id"], b["id"]], 101).json()
    assert join(client, ch, g["join_code"]).status_code == 200
    after = client.get(f"/api/expenses/{before['id']}", headers=ch).json()
    assert before["shares"] == after["shares"]
    fresh = client.get(f"/api/groups/{g['id']}", headers=ch).json()
    assert fresh["balance_tiyn"] == 0
    assert fresh["total_tiyn"] == 10100


def test_validation_of_empty_names(client):
    assert client.post("/api/auth/register", json={"name": " ", "email": "test@example.com", "password": "test12345"}).status_code == 422
    a, ah = account(client, "Alice")
    assert client.post("/api/groups", headers=ah, json={"name": "  "}).status_code == 422
