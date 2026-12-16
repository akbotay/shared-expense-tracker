from fastapi import HTTPException
from sqlalchemy import delete, select

from app.models import Expense, ExpenseShare, Membership, User
from app.services.groups import require_group


def serialize(db, expense, actor):
    payer = db.get(User, expense.payer_id)
    rows = db.execute(select(ExpenseShare, User).join(User, User.id == ExpenseShare.user_id)
                      .where(ExpenseShare.expense_id == expense.id).order_by(User.id)).all()
    editable = expense.created_by_id == actor
    return {
        "id": expense.id, "group_id": expense.group_id, "description": expense.description,
        "amount": expense.amount_tiyn // 100, "amount_tiyn": expense.amount_tiyn,
        "payer_id": expense.payer_id, "payer_name": payer.name,
        "created_by_id": expense.created_by_id, "created_at": expense.created_at,
        "shares": [{"user_id": user.id, "name": user.name, "amount_tiyn": share.amount_tiyn}
                   for share, user in rows],
        "can_edit": editable, "can_delete": editable,
    }


def get_expense(db, expense_id, user_id, write=False):
    group_id = db.scalar(select(Expense.group_id).where(Expense.id == expense_id))
    if group_id is None:
        raise HTTPException(404, "Expense not found.")
    require_group(db, group_id, user_id, write)
    expense = db.get(Expense, expense_id)
    if not expense:
        raise HTTPException(404, "Expense not found.")
    if write and expense.created_by_id != user_id:
        raise HTTPException(403, "Only the creator can change this expense.")
    return expense


def list_expenses(db, group_id, user_id):
    require_group(db, group_id, user_id)
    expenses = db.scalars(select(Expense).where(Expense.group_id == group_id)
                          .order_by(Expense.created_at.desc(), Expense.id.desc())).all()
    return [serialize(db, expense, user_id) for expense in expenses]


def validate_members(db, group_id, data):
    members = set(db.scalars(select(Membership.user_id).where(Membership.group_id == group_id)))
    if not set(data.participant_ids + [data.payer_id]).issubset(members):
        raise HTTPException(422, "The payer and all participants must be group members.")


def store_shares(db, expense, ids):
    ids = sorted(ids)
    base, remainder = divmod(expense.amount_tiyn, len(ids))
    for i, user_id in enumerate(ids):
        db.add(ExpenseShare(expense_id=expense.id, group_id=expense.group_id,
                            user_id=user_id, amount_tiyn=base + int(i < remainder)))


def save_expense(db, group_id, user_id, data, expense_id=None):
    if expense_id is None:
        require_group(db, group_id, user_id, write=True)
        expense = Expense(group_id=group_id, created_by_id=user_id)
    else:
        expense = get_expense(db, expense_id, user_id, write=True)
        group_id = expense.group_id
    validate_members(db, group_id, data)
    expense.description = data.description
    expense.amount_tiyn = data.amount * 100
    expense.payer_id = data.payer_id
    db.add(expense)
    db.flush()
    if expense_id is not None:
        db.execute(delete(ExpenseShare).where(ExpenseShare.expense_id == expense.id))
    store_shares(db, expense, data.participant_ids)
    db.flush()
    result = serialize(db, expense, user_id)
    db.commit()
    return result


def delete_expense(db, expense_id, user_id):
    expense = get_expense(db, expense_id, user_id, write=True)
    db.delete(expense)
    db.commit()
