from uuid import uuid4

from sqlalchemy.exc import IntegrityError
import pytest

from app.models import Expense, ExpenseShare, Group, Membership, User


def fixture_members(db):
    a = User(name="Alice", email=f"{uuid4().hex}@example.com", password_hash="test-hash")
    b = User(name="Bob", email=f"{uuid4().hex}@example.com", password_hash="test-hash")
    first, second = Group(name="Group A"), Group(name="Group B")
    db.add_all([a, b, first, second])
    db.flush()
    db.add_all([Membership(user_id=a.id, group_id=first.id), Membership(user_id=b.id, group_id=second.id)])
    db.flush()
    return a, b, first, second


def test_membership_unique_constraint(db):
    a, b, first, second = fixture_members(db)
    with pytest.raises(IntegrityError), db.begin_nested():
        db.add(Membership(user_id=a.id, group_id=first.id))
        db.flush()


def test_expense_payer_same_group_constraint(db):
    a, b, first, second = fixture_members(db)
    with pytest.raises(IntegrityError), db.begin_nested():
        db.add(Expense(group_id=first.id, description="Dinner", amount_tiyn=10000, payer_id=b.id, created_by_id=a.id))
        db.flush()


def test_positive_amount_constraint(db):
    a, b, first, second = fixture_members(db)
    with pytest.raises(IntegrityError), db.begin_nested():
        db.add(Expense(group_id=first.id, description="Dinner", amount_tiyn=0, payer_id=a.id, created_by_id=a.id))
        db.flush()


def test_share_membership_constraint(db):
    a, b, first, second = fixture_members(db)
    expense = Expense(group_id=first.id, description="Dinner", amount_tiyn=10000, payer_id=a.id, created_by_id=a.id)
    db.add(expense)
    db.flush()
    with pytest.raises(IntegrityError), db.begin_nested():
        db.add(ExpenseShare(expense_id=expense.id, group_id=first.id, user_id=b.id, amount_tiyn=10000))
        db.flush()
