from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class Register(BaseModel):
    name: Name
    email: EmailStr
    password: Password


class Login(BaseModel):
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: EmailStr


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PasswordConfirm(BaseModel):
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class PasswordChange(BaseModel):
    current_password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    new_password: Password


class PasswordReset(BaseModel):
    email: EmailStr
    recovery_code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
    new_password: Password


class RecoveryCodeOut(BaseModel):
    recovery_code: str
