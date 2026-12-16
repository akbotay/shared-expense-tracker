from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.expenses import ExpenseInput, ExpenseOut
from app.services.auth import current_user
from app.services import expenses

router = APIRouter(tags=["Expenses"])


@router.get("/groups/{group_id}/expenses", response_model=list[ExpenseOut])
def list_expenses(group_id: int, db: Session = Depends(get_db), user=Depends(current_user)):
    return expenses.list_expenses(db, group_id, user.id)


@router.post("/groups/{group_id}/expenses", response_model=ExpenseOut, status_code=201)
def create_expense(group_id: int, data: ExpenseInput, db: Session = Depends(get_db), user=Depends(current_user)):
    return expenses.save_expense(db, group_id, user.id, data)


@router.get("/expenses/{expense_id}", response_model=ExpenseOut)
def get_expense(expense_id: int, db: Session = Depends(get_db), user=Depends(current_user)):
    return expenses.serialize(db, expenses.get_expense(db, expense_id, user.id), user.id)


@router.put("/expenses/{expense_id}", response_model=ExpenseOut)
def update_expense(expense_id: int, data: ExpenseInput, db: Session = Depends(get_db), user=Depends(current_user)):
    return expenses.save_expense(db, None, user.id, data, expense_id)


@router.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, db: Session = Depends(get_db), user=Depends(current_user)):
    expenses.delete_expense(db, expense_id, user.id)
    return Response(status_code=204)
