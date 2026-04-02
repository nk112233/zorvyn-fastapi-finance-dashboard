"""
Export route – download transactions as CSV or JSON.
Optional enhancement for data portability.
"""

import csv
import io
import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.transaction import TransactionType
from app.services import transaction_service
from app.services.auth import get_current_user

router = APIRouter(prefix="/api/export", tags=["Export"])


@router.get(
    "/transactions/csv",
    summary="Export transactions as CSV",
    description="Download filtered transactions as a CSV file.",
)
def export_csv(
    type: Optional[TransactionType] = None,
    category: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, _ = transaction_service.list_transactions(
        db, current_user,
        txn_type=type, category=category,
        start_date=start_date, end_date=end_date,
        page=1, page_size=10_000,  # export all matching
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "amount", "type", "category", "date", "description"])
    for t in items:
        writer.writerow([t.id, t.amount, t.type.value, t.category, t.date.isoformat(), t.description or ""])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=transactions.csv"},
    )


@router.get(
    "/transactions/json",
    summary="Export transactions as JSON",
    description="Download filtered transactions as a JSON file.",
)
def export_json(
    type: Optional[TransactionType] = None,
    category: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, _ = transaction_service.list_transactions(
        db, current_user,
        txn_type=type, category=category,
        start_date=start_date, end_date=end_date,
        page=1, page_size=10_000,
    )

    data = [
        {
            "id": t.id,
            "amount": t.amount,
            "type": t.type.value,
            "category": t.category,
            "date": t.date.isoformat(),
            "description": t.description,
        }
        for t in items
    ]

    content = json.dumps(data, indent=2)
    return StreamingResponse(
        iter([content]),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=transactions.json"},
    )
