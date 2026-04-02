"""
Analytics service – financial summary and reporting logic.

Computes KPIs, category breakdowns, monthly trends, and recent activity
from the transactions table. All heavy lifting is done in SQL where possible.
"""

from sqlalchemy.orm import Session
from sqlalchemy import func, extract, case

from app.models.transaction import Transaction, TransactionType
from app.models.user import User, UserRole
from app.schemas.analytics import (
    FinancialSummary,
    CategoryBreakdown,
    MonthlyTotal,
    RecentTransaction,
)


def _scoped_query(db: Session, user: User):
    """Scope queries to the user's records (admins see all)."""
    q = db.query(Transaction)
    if user.role != UserRole.ADMIN:
        q = q.filter(Transaction.user_id == user.id)
    return q


def get_financial_summary(db: Session, user: User) -> FinancialSummary:
    """
    Build a comprehensive financial summary.

    Computes:
      - Total income / expenses / balance
      - Per-category breakdown with percentages
      - Monthly aggregates (income, expenses, net)
      - Last 10 transactions
      - Top categories
      - Average transaction value
    """
    base = _scoped_query(db, user)

    # ── Aggregate totals ─────────────────────────────────────────────────
    totals = base.with_entities(
        func.coalesce(
            func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount))),
            0,
        ).label("total_income"),
        func.coalesce(
            func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount))),
            0,
        ).label("total_expenses"),
        func.count(Transaction.id).label("count"),
        func.coalesce(func.avg(Transaction.amount), 0).label("avg_amount"),
    ).first()

    total_income = round(totals.total_income, 2)
    total_expenses = round(totals.total_expenses, 2)
    balance = round(total_income - total_expenses, 2)
    txn_count = totals.count
    avg_txn = round(totals.avg_amount, 2)

    # ── Category breakdowns ──────────────────────────────────────────────
    def _category_breakdown(txn_type: TransactionType, grand_total: float):
        rows = (
            base.filter(Transaction.type == txn_type)
            .with_entities(
                Transaction.category,
                func.sum(Transaction.amount).label("total"),
                func.count(Transaction.id).label("count"),
            )
            .group_by(Transaction.category)
            .order_by(func.sum(Transaction.amount).desc())
            .all()
        )
        return [
            CategoryBreakdown(
                category=row.category,
                total=round(row.total, 2),
                count=row.count,
                percentage=round((row.total / grand_total) * 100, 2) if grand_total else 0,
            )
            for row in rows
        ]

    income_cats = _category_breakdown(TransactionType.INCOME, total_income)
    expense_cats = _category_breakdown(TransactionType.EXPENSE, total_expenses)

    # ── Monthly totals ───────────────────────────────────────────────────
    monthly_rows = (
        base.with_entities(
            extract("year", Transaction.date).label("year"),
            extract("month", Transaction.date).label("month"),
            func.coalesce(
                func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount))),
                0,
            ).label("income"),
            func.coalesce(
                func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount))),
                0,
            ).label("expenses"),
        )
        .group_by("year", "month")
        .order_by("year", "month")
        .all()
    )
    monthly_totals = [
        MonthlyTotal(
            year=int(row.year),
            month=int(row.month),
            income=round(row.income, 2),
            expenses=round(row.expenses, 2),
            net=round(row.income - row.expenses, 2),
        )
        for row in monthly_rows
    ]

    # ── Recent transactions ──────────────────────────────────────────────
    recent = base.order_by(Transaction.date.desc()).limit(10).all()
    recent_items = [
        RecentTransaction(
            id=t.id,
            amount=t.amount,
            type=t.type.value,
            category=t.category,
            date=t.date.isoformat(),
            description=t.description,
        )
        for t in recent
    ]

    # ── Top categories ───────────────────────────────────────────────────
    top_expense = expense_cats[0].category if expense_cats else None
    top_income = income_cats[0].category if income_cats else None

    return FinancialSummary(
        total_income=total_income,
        total_expenses=total_expenses,
        current_balance=balance,
        transaction_count=txn_count,
        income_categories=income_cats,
        expense_categories=expense_cats,
        monthly_totals=monthly_totals,
        recent_transactions=recent_items,
        top_expense_category=top_expense,
        top_income_category=top_income,
        average_transaction=avg_txn,
    )
