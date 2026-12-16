from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.groups import GroupCreate, GroupDetail, GroupJoin, GroupOut, GroupSnapshot
from app.services.auth import current_user
from app.services import expenses, groups

router = APIRouter(prefix="/groups", tags=["Groups"])


@router.get("", response_model=list[GroupOut])
def list_groups(db: Session = Depends(get_db), user=Depends(current_user)):
    return groups.list_groups(db, user.id)


@router.post("", response_model=GroupDetail, status_code=201)
def create_group(data: GroupCreate, db: Session = Depends(get_db), user=Depends(current_user)):
    return groups.create_group(db, user.id, data)


@router.post("/join", response_model=GroupDetail)
def join_group(data: GroupJoin, db: Session = Depends(get_db), user=Depends(current_user)):
    return groups.join_group(db, user.id, data)


@router.get("/{group_id}", response_model=GroupSnapshot)
def get_group(group_id: int, db: Session = Depends(get_db), user=Depends(current_user)):
    group, _ = groups.require_group(db, group_id, user.id)
    result = groups.summarize(db, group, user.id)
    result["expenses"] = expenses.list_expenses(db, group_id, user.id)
    return result
