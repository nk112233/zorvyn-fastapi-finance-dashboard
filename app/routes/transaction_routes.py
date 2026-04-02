"""
Transaction routes – CRUD and filtered listing for financial records.

Access control:
  - Viewer:  Can list and view own transactions.
  - Analyst: Same as viewer (filtering done via query params).
  - Admin:   Full CRUD, can see all users' transactions.
"""

import math
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.user import User, UserRole
from app.models.transaction import TransactionType
from app.schemas.transaction import (
    TransactionCreate,
    TransactionUpdate,
    TransactionResponse,
    PaginatedTransactions,
)
from app.services import transaction_service
from app.services.auth import get_current_user, require_role

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])


@router.post(
    "/",
    response_model=TransactionResponse,
    status_code=201,
    summary="Create a transaction",
    description="Add a new income or expense record. Requires Admin role.",
)
def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    return transaction_service.create_transaction(db, data, current_user)


@router.get(
    "/",
    response_model=PaginatedTransactions,
    summary="List transactions",
    description=(
        "Paginated, filterable transaction list. "
        "Non-admin users see only their own records."
    ),
)
def list_transactions(
    type: Optional[TransactionType] = Query(None, description="Filter by income/expense"),
    category: Optional[str] = Query(None, description="Filter by category name"),
    start_date: Optional[datetime] = Query(None, description="From date (inclusive)"),
    end_date: Optional[datetime] = Query(None, description="To date (inclusive)"),
    min_amount: Optional[float] = Query(None, ge=0, description="Minimum amount"),
    max_amount: Optional[float] = Query(None, ge=0, description="Maximum amount"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="Items per page",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = transaction_service.list_transactions(
        db,
        current_user,
        txn_type=type,
        category=category,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
        page=page,
        page_size=page_size,
    )
    return PaginatedTransactions(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )


@router.get(
    "/{txn_id}",
    response_model=TransactionResponse,
    summary="Get a transaction by ID",
)
def get_transaction(
    txn_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return transaction_service.get_transaction(db, txn_id, current_user)


@router.put(
    "/{txn_id}",
    response_model=TransactionResponse,
    summary="Update a transaction",
    description="Partially update a record. Only the owner or an admin may update.",
)
def update_transaction(
    txn_id: int,
    data: TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    return transaction_service.update_transaction(db, txn_id, data, current_user)


@router.delete(
    "/{txn_id}",
    status_code=204,
    summary="Delete a transaction",
    description="Remove a record. Only the owner or an admin may delete.",
)
def delete_transaction(
    txn_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    transaction_service.delete_transaction(db, txn_id, current_user)
