import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.services import rate_limit

JWT_SECRET = os.environ.get("JWT_SECRET", "")
if len(JWT_SECRET) < 32 or JWT_SECRET.startswith("REPLACE_"):
    raise RuntimeError("Set a random JWT_SECRET of at least 32 characters in backend/.env")

hasher = PasswordHasher()
dummy_hash = hasher.hash("not-a-valid-user-password")
bearer = HTTPBearer(auto_error=False)


def register(db, data):
    user = User(name=data.name, email=str(data.email).lower(), password_hash=hasher.hash(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists.")
    db.refresh(user)
    return user


def verify(stored_hash, value):
    try:
        return hasher.verify(stored_hash, value)
    except VerificationError:
        return False


def create_token(user):
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user.id), "ver": user.token_version, "iat": now, "exp": now + timedelta(minutes=60)}
    return {"access_token": jwt.encode(claims, JWT_SECRET, algorithm="HS256"), "token_type": "bearer"}


def login(db, data, client_ip):
    key = ("login", client_ip, str(data.email).lower())
    rate_limit.check(key)
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    valid = verify(user.password_hash if user else dummy_hash, data.password)
    if not user or not valid:
        rate_limit.fail(key)
        raise HTTPException(401, "Incorrect email or password.")
    rate_limit.clear(key)
    return create_token(user)


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)):
    error = HTTPException(401, "Invalid or expired authentication.", headers={"WWW-Authenticate": "Bearer"})
    if not credentials:
        raise error
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"], options={"require": ["sub", "exp", "iat"]})
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise error
    user = db.get(User, user_id)
    if not user or payload.get("ver", 0) != user.token_version:
        raise error
    return user


def normalize_code(code):
    return code.replace("-", "").replace(" ", "").upper()


def new_recovery_code(user):
    code = secrets.token_hex(10).upper()
    user.recovery_code_hash = hasher.hash(code)
    return "-".join(code[i:i + 4] for i in range(0, len(code), 4))


def lock_user(db, user_id):
    return db.scalar(select(User).where(User.id == user_id).with_for_update().execution_options(populate_existing=True))


def require_password(user, password):
    key = ("password", user.id)
    rate_limit.check(key)
    if not verify(user.password_hash, password):
        rate_limit.fail(key)
        raise HTTPException(400, "Current password is incorrect.")
    rate_limit.clear(key)


def issue_recovery_code(db, user_id, password):
    user = lock_user(db, user_id)
    require_password(user, password)
    code = new_recovery_code(user)
    db.commit()
    return {"recovery_code": code}


def change_password(db, user_id, data):
    user = lock_user(db, user_id)
    require_password(user, data.current_password)
    user.password_hash = hasher.hash(data.new_password)
    user.token_version += 1
    db.commit()
    return create_token(user)


def reset_password(db, data, client_ip):
    email = str(data.email).lower()
    key = ("reset", client_ip, email)
    rate_limit.check(key)
    user = db.scalar(select(User).where(User.email == email).with_for_update())
    stored = user.recovery_code_hash if user else None
    if not verify(stored or dummy_hash, normalize_code(data.recovery_code)) or not stored:
        rate_limit.fail(key)
        raise HTTPException(400, "Incorrect email or recovery code.")
    user.password_hash = hasher.hash(data.new_password)
    user.token_version += 1
    code = new_recovery_code(user)
    db.commit()
    rate_limit.clear(key)
    rate_limit.clear(("login", client_ip, email))
    return {"recovery_code": code}
