from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.auth import (Login, PasswordChange, PasswordConfirm, PasswordReset, RecoveryCodeOut,
                              Register, TokenOut, UserOut)
from app.services.auth import (change_password, current_user, issue_recovery_code, login, register,
                               reset_password)

router = APIRouter(tags=["Authentication"])


@router.post("/auth/register", response_model=UserOut, status_code=201)
def register_user(data: Register, db: Session = Depends(get_db)):
    return register(db, data)


@router.post("/auth/login", response_model=TokenOut)
def login_user(data: Login, request: Request, db: Session = Depends(get_db)):
    return login(db, data, request.client.host if request.client else "")


@router.get("/users/me", response_model=UserOut)
def me(user=Depends(current_user)):
    return user


@router.post("/auth/reset-password", response_model=RecoveryCodeOut)
def reset(data: PasswordReset, request: Request, db: Session = Depends(get_db)):
    return reset_password(db, data, request.client.host if request.client else "")


@router.post("/users/me/recovery-code", response_model=RecoveryCodeOut)
def recovery_code(data: PasswordConfirm, db: Session = Depends(get_db), user=Depends(current_user)):
    return issue_recovery_code(db, user.id, data.password)


@router.put("/users/me/password", response_model=TokenOut)
def update_password(data: PasswordChange, db: Session = Depends(get_db), user=Depends(current_user)):
    return change_password(db, user.id, data)
