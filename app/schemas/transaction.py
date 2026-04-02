"""
Pydantic schemas for Transaction request/response validation.
"""

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field, field_validator

from app.models.transaction import TransactionType


# ── Request Schemas ──────────────────────────────────────────────────────────

class TransactionCreate(BaseModel):
    """Schema for creating a new financial record."""
    amount: float = Field(..., gt=0, examples=[1500.00])
    type: TransactionType = Field(..., examples=["income"])
    category: str = Field(..., min_length=1, max_length=80, examples=["salary"])
    date: Optional[datetime] = Field(None, examples=["2026-04-01T10:00:00"])
    description: Optional[str] = Field(None, max_length=500, examples=["Monthly salary"])

    @field_validator("category")
    @classmethod
    def normalize_category(cls, v: str) -> str:
        return v.strip().lower()


class TransactionUpdate(BaseModel):
    """Schema for partially updating a financial record."""
    amount: Optional[float] = Field(None, gt=0)
    type: Optional[TransactionType] = None
    category: Optional[str] = Field(None, min_length=1, max_length=80)
    date: Optional[datetime] = None
    description: Optional[str] = Field(None, max_length=500)

    @field_validator("category")
    @classmethod
    def normalize_category(cls, v: Optional[str]) -> Optional[str]:
        return v.strip().lower() if v else v


class TransactionFilter(BaseModel):
    """Query parameters for filtering transactions."""
    type: Optional[TransactionType] = None
    category: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    min_amount: Optional[float] = Field(None, ge=0)
    max_amount: Optional[float] = Field(None, ge=0)


# ── Response Schemas ─────────────────────────────────────────────────────────

class TransactionResponse(BaseModel):
    """Public-facing transaction representation."""
    id: int
    amount: float
    type: TransactionType
    category: str
    date: datetime
    description: Optional[str]
    user_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PaginatedTransactions(BaseModel):
    """Paginated list of transactions."""
    items: List[TransactionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
