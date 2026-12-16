from sqlalchemy import select

from app.database import SessionLocal
from app.models import User
from app.schemas.auth import Register
from app.schemas.expenses import ExpenseInput
from app.schemas.groups import GroupCreate, GroupJoin
from app.services.auth import register
from app.services.expenses import save_expense
from app.services.groups import create_group, join_group

PASSWORD = "demo-pass-123"
ACCOUNTS = [("Alice", "alice@example.com"), ("Bob", "bob@example.com"), ("Carol", "carol@example.com")]
EXPENSES = [("Groceries", 9000, 0), ("Internet", 6000, 1), ("Cleaning supplies", 100, 0)]


def main():
    with SessionLocal() as db:
        emails = [email for _, email in ACCOUNTS]
        if db.scalar(select(User.id).where(User.email.in_(emails))):
            print("Demo data already exists.")
            return
        users = [register(db, Register(name=name, email=email, password=PASSWORD)).id for name, email in ACCOUNTS]
        group = create_group(db, users[0], GroupCreate(name="Apartment 24"))
        for user_id in users[1:]:
            join_group(db, user_id, GroupJoin(join_code=group["join_code"]))
        for description, amount, payer in EXPENSES:
            data = ExpenseInput(description=description, amount=amount, payer_id=users[payer], participant_ids=users)
            save_expense(db, group["id"], users[payer], data)
        print(f"Demo users: {', '.join(emails)}  password: {PASSWORD}")


if __name__ == "__main__":
    main()
