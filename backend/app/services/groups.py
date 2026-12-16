from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import Expense, ExpenseShare, Group, Membership, User


def require_group(db, group_id, user_id, write=False):
    group = db.scalar(select(Group).where(Group.id == group_id).with_for_update(read=not write))
    membership = db.scalar(select(Membership).where(Membership.group_id == group_id, Membership.user_id == user_id))
    if not group or not membership:
        raise HTTPException(404, "Group not found or you are not a member.")
    return group, membership


def summarize(db, group, user_id):
    rows = db.execute(select(Membership, User).join(User, User.id == Membership.user_id)
                      .where(Membership.group_id == group.id).order_by(User.id)).all()
    members = {user.id: {"user_id": user.id, "name": user.name, "role": member.role, "balance_tiyn": 0}
               for member, user in rows}
    expenses = db.scalars(select(Expense).where(Expense.group_id == group.id)).all()
    for expense in expenses:
        members[expense.payer_id]["balance_tiyn"] += expense.amount_tiyn
    for share in db.scalars(select(ExpenseShare).where(ExpenseShare.group_id == group.id)):
        members[share.user_id]["balance_tiyn"] -= share.amount_tiyn
    return {
        "id": group.id, "name": group.name, "join_code": group.join_code,
        "role": members[user_id]["role"], "member_count": len(members),
        "expense_count": len(expenses), "total_tiyn": sum(e.amount_tiyn for e in expenses),
        "balance_tiyn": members[user_id]["balance_tiyn"], "members": list(members.values()),
    }


def list_groups(db, user_id):
    groups = db.scalars(select(Group).join(Membership, Membership.group_id == Group.id)
                        .where(Membership.user_id == user_id).order_by(Group.id)
                        .with_for_update(read=True, of=Group)).all()
    return [summarize(db, group, user_id) for group in groups]


def create_group(db, user_id, data):
    for attempt in range(3):
        group = Group(name=data.name)
        db.add(group)
        try:
            db.flush()
            db.add(Membership(group_id=group.id, user_id=user_id, role="manager"))
            db.flush()
            result = summarize(db, group, user_id)
            db.commit()
            return result
        except IntegrityError:
            db.rollback()
    raise HTTPException(409, "Could not create a unique invitation code. Try again.")


def join_group(db, user_id, data):
    group = db.scalar(select(Group).where(Group.join_code == data.join_code).with_for_update())
    if not group:
        raise HTTPException(404, "Invitation code not found.")
    if db.scalar(select(Membership).where(Membership.group_id == group.id, Membership.user_id == user_id)):
        raise HTTPException(409, "You are already a member of this group.")
    db.add(Membership(group_id=group.id, user_id=user_id, role="member"))
    db.flush()
    result = summarize(db, group, user_id)
    db.commit()
    return result
