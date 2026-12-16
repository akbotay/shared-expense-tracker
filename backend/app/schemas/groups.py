from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.schemas.expenses import ExpenseOut


class GroupCreate(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class GroupJoin(BaseModel):
    join_code: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[0-9A-Fa-f]{16}$")]


class MemberOut(BaseModel):
    user_id: int
    name: str
    role: str
    balance_tiyn: int


class GroupOut(BaseModel):
    id: int
    name: str
    join_code: str
    role: str
    member_count: int
    expense_count: int
    total_tiyn: int
    balance_tiyn: int


class GroupDetail(GroupOut):
    members: list[MemberOut]


class GroupSnapshot(GroupDetail):
    expenses: list[ExpenseOut]
