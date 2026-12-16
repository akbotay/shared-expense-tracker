from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

PositiveId = Annotated[int, Field(strict=True, gt=0)]


class ExpenseInput(BaseModel):
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    amount: Annotated[int, Field(strict=True, gt=0, le=1_000_000_000)]
    payer_id: PositiveId
    participant_ids: Annotated[list[PositiveId], Field(min_length=1, max_length=1000)]

    @field_validator("participant_ids")
    @classmethod
    def no_duplicates(cls, ids):
        if len(set(ids)) != len(ids):
            raise ValueError("Participants must be unique")
        return ids


class ShareOut(BaseModel):
    user_id: int
    name: str
    amount_tiyn: int


class ExpenseOut(BaseModel):
    id: int
    group_id: int
    description: str
    amount: int
    amount_tiyn: int
    payer_id: int
    payer_name: str
    created_by_id: int
    created_at: datetime
    shares: list[ShareOut]
    can_edit: bool
    can_delete: bool
