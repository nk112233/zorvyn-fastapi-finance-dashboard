"""
Transaction ORM model.
Represents a financial record (income or expense).
"""

import enum
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.database import Base


class TransactionType(str, enum.Enum):
    """Whether a transaction adds or removes money."""
    INCOME = "income"
    EXPENSE = "expense"


class Transaction(Base):
    """
    A single financial record belonging to a user.

    Fields:
      - amount:      Positive float representing the monetary value.
      - type:        'income' or 'expense'.
      - category:    Free-text category (e.g. 'salary', 'groceries').
      - date:        When the transaction occurred.
      - description: Optional notes about the transaction.
    """
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    amount = Column(Float, nullable=False)
    type = Column(Enum(TransactionType), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    date = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    description = Column(Text, nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Back-reference to the owning user
    owner = relationship("User", back_populates="transactions")

    def __repr__(self) -> str:
        return (
            f"<Transaction(id={self.id}, type='{self.type}', "
            f"amount={self.amount}, category='{self.category}')>"
        )
