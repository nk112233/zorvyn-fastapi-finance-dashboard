"""
Transaction service – business logic for financial records.

Handles CRUD operations and query filtering for transactions,
keeping route handlers focused on HTTP concerns.
"""

import math
from datetime import datetime, timezone
from typing import Optional, Tuple, List

from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.transaction import Transaction, TransactionType
from app.models.user import User, UserRole
from app.schemas.transaction import TransactionCreate, TransactionUpdate


def _base_query(db: Session, user: User):
    """
    Return a query scoped to the user's own transactions,
    unless the user is an admin (who can see everything).
    """
    query = db.query(Transaction)
    if user.role != UserRole.ADMIN:
        query = query.filter(Transaction.user_id == user.id)
    return query


def create_transaction(db: Session, data: TransactionCreate, user: User) -> Transaction:
    """Create a new financial record for the given user."""
    txn = Transaction(
        amount=data.amount,
        type=data.type,
        category=data.category,
        date=data.date or datetime.now(timezone.utc),
        description=data.description,
        user_id=user.id,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


def get_transaction(db: Session, txn_id: int, user: User) -> Transaction:
    """
    Fetch a single transaction by ID.
    Non-admin users can only access their own records.
    """
    txn = _base_query(db, user).filter(Transaction.id == txn_id).first()
    if not txn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return txn


def update_transaction(
    db: Session, txn_id: int, data: TransactionUpdate, user: User
) -> Transaction:
    """
    Partially update a transaction.
    Only the owner or an admin may update.
    """
    txn = get_transaction(db, txn_id, user)

    if txn.user_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(txn, field, value)

    db.commit()
    db.refresh(txn)
    return txn


def delete_transaction(db: Session, txn_id: int, user: User) -> None:
    """Delete a transaction. Only the owner or an admin may delete."""
    txn = get_transaction(db, txn_id, user)

    if txn.user_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    db.delete(txn)
    db.commit()


def list_transactions(
    db: Session,
    user: User,
    *,
    txn_type: Optional[TransactionType] = None,
    category: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    page: int = 1,
    page_size: int = 20,
) -> Tuple[List[Transaction], int]:
    """
    List transactions with optional filters and pagination.
    Returns (items, total_count).
    """
    query = _base_query(db, user)

    # Apply filters
    filters = []
    if txn_type:
        filters.append(Transaction.type == txn_type)
    if category:
        filters.append(Transaction.category == category.lower())
    if start_date:
        filters.append(Transaction.date >= start_date)
    if end_date:
        filters.append(Transaction.date <= end_date)
    if min_amount is not None:
        filters.append(Transaction.amount >= min_amount)
    if max_amount is not None:
        filters.append(Transaction.amount <= max_amount)

    if filters:
        query = query.filter(and_(*filters))

    total = query.count()
    items = (
        query.order_by(Transaction.date.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total
