from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Expense(Base):
    __tablename__ = "expenses"
    __table_args__ = (
        UniqueConstraint("id", "group_id"),
        ForeignKeyConstraint(["payer_id", "group_id"], ["memberships.user_id", "memberships.group_id"], name="fk_expenses_payer_membership"),
        ForeignKeyConstraint(["created_by_id", "group_id"], ["memberships.user_id", "memberships.group_id"], name="fk_expenses_creator_membership"),
        CheckConstraint("amount_tiyn > 0", name="amount_positive"),
        CheckConstraint("length(trim(description)) > 0", name="description_not_blank"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"), index=True)
    description: Mapped[str] = mapped_column(String(150))
    amount_tiyn: Mapped[int] = mapped_column(BigInteger)
    payer_id: Mapped[int] = mapped_column()
    created_by_id: Mapped[int] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
