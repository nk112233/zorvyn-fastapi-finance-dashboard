"""
Pydantic schemas for analytics/summary responses.
"""

from typing import List, Optional

from pydantic import BaseModel


class CategoryBreakdown(BaseModel):
    """Spending or income breakdown for a single category."""
    category: str
    total: float
    count: int
    percentage: float  # percentage of total income or expenses


class MonthlyTotal(BaseModel):
    """Aggregated totals for a single month."""
    year: int
    month: int
    income: float
    expenses: float
    net: float


class RecentTransaction(BaseModel):
    """Lightweight transaction for the "recent activity" view."""
    id: int
    amount: float
    type: str
    category: str
    date: str
    description: Optional[str]


class FinancialSummary(BaseModel):
    """
    High-level financial overview returned by the summary endpoint.
    Provides KPIs, breakdowns, trends, and recent activity.
    """
    total_income: float
    total_expenses: float
    current_balance: float
    transaction_count: int
    income_categories: List[CategoryBreakdown]
    expense_categories: List[CategoryBreakdown]
    monthly_totals: List[MonthlyTotal]
    recent_transactions: List[RecentTransaction]
    top_expense_category: Optional[str]
    top_income_category: Optional[str]
    average_transaction: float
