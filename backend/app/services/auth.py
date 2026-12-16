import os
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


def login(db, data):
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    try:
        valid = hasher.verify(user.password_hash if user else dummy_hash, data.password)
    except VerificationError:
        valid = False
    if not user or not valid:
        raise HTTPException(401, "Incorrect email or password.")
    now = datetime.now(timezone.utc)
    token = jwt.encode({"sub": str(user.id), "iat": now, "exp": now + timedelta(minutes=60)}, JWT_SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}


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
    if not user:
        raise error
    return user
