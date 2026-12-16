from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.auth import Login, Register, TokenOut, UserOut
from app.services.auth import current_user, login, register

router = APIRouter(tags=["Authentication"])


@router.post("/auth/register", response_model=UserOut, status_code=201)
def register_user(data: Register, db: Session = Depends(get_db)):
    return register(db, data)


@router.post("/auth/login", response_model=TokenOut)
def login_user(data: Login, db: Session = Depends(get_db)):
    return login(db, data)


@router.get("/users/me", response_model=UserOut)
def me(user=Depends(current_user)):
    return user
