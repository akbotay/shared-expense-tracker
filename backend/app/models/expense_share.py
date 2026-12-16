from sqlalchemy import BigInteger, CheckConstraint, ForeignKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ExpenseShare(Base):
    __tablename__ = "expense_shares"
    __table_args__ = (
        ForeignKeyConstraint(["expense_id", "group_id"], ["expenses.id", "expenses.group_id"], ondelete="CASCADE", name="fk_shares_expense_group"),
        ForeignKeyConstraint(["user_id", "group_id"], ["memberships.user_id", "memberships.group_id"], name="fk_shares_member_group"),
        CheckConstraint("amount_tiyn >= 0", name="share_nonnegative"),
    )

    expense_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(index=True)
    amount_tiyn: Mapped[int] = mapped_column(BigInteger)
