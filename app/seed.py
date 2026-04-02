"""
Seed script – populates the database with sample users and transactions.

Run with:  python -m app.seed

Creates:
  - 3 users (admin, analyst, viewer) with known credentials
  - 30+ realistic transactions across various categories
"""

import random
from datetime import datetime, timedelta, timezone

from app.database import SessionLocal, init_db
from app.models.user import User, UserRole
from app.models.transaction import Transaction, TransactionType
from app.services.auth import hash_password


CATEGORIES_INCOME = ["salary", "freelance", "investments", "dividends", "refund", "bonus"]
CATEGORIES_EXPENSE = [
    "groceries", "rent", "utilities", "entertainment", "transport",
    "healthcare", "dining", "subscriptions", "clothing", "education",
]

SAMPLE_USERS = [
    {
        "username": "admin",
        "email": "admin@fintrack.com",
        "password": "admin123",
        "full_name": "Admin User",
        "role": UserRole.ADMIN,
    },
    {
        "username": "analyst",
        "email": "analyst@fintrack.com",
        "password": "analyst123",
        "full_name": "Data Analyst",
        "role": UserRole.ANALYST,
    },
    {
        "username": "viewer",
        "email": "viewer@fintrack.com",
        "password": "viewer123",
        "full_name": "Read-Only User",
        "role": UserRole.VIEWER,
    },
]


def seed():
    """Insert sample data into a freshly initialized database."""
    init_db()
    db = SessionLocal()

    try:
        # Check if data already exists
        if db.query(User).first():
            print("Database already seeded. Skipping.")
            return

        # ── Create users ─────────────────────────────────────────────────
        users = []
        for u in SAMPLE_USERS:
            user = User(
                username=u["username"],
                email=u["email"],
                hashed_password=hash_password(u["password"]),
                full_name=u["full_name"],
                role=u["role"],
            )
            db.add(user)
            users.append(user)

        db.flush()  # Assign IDs without committing

        # ── Create transactions ──────────────────────────────────────────
        now = datetime.now(timezone.utc)
        transactions = []

        for user in users:
            # Generate 10-15 transactions per user spanning the last 6 months
            num_txns = random.randint(10, 15)
            for _ in range(num_txns):
                is_income = random.random() < 0.35  # ~35% income, 65% expense
                txn_type = TransactionType.INCOME if is_income else TransactionType.EXPENSE
                category = random.choice(
                    CATEGORIES_INCOME if is_income else CATEGORIES_EXPENSE
                )

                if is_income:
                    amount = round(random.uniform(500, 8000), 2)
                else:
                    amount = round(random.uniform(10, 2000), 2)

                date = now - timedelta(days=random.randint(0, 180))

                descriptions = {
                    "salary": "Monthly salary payment",
                    "freelance": "Client project payment",
                    "investments": "Stock market returns",
                    "dividends": "Quarterly dividend payout",
                    "refund": "Product return refund",
                    "bonus": "Performance bonus",
                    "groceries": "Weekly grocery shopping",
                    "rent": "Monthly rent payment",
                    "utilities": "Electricity and water bill",
                    "entertainment": "Movie tickets and streaming",
                    "transport": "Fuel and metro pass",
                    "healthcare": "Doctor visit and medicines",
                    "dining": "Restaurant dinner",
                    "subscriptions": "Software subscriptions",
                    "clothing": "New seasonal clothing",
                    "education": "Online course purchase",
                }

                txn = Transaction(
                    amount=amount,
                    type=txn_type,
                    category=category,
                    date=date,
                    description=descriptions.get(category, "General transaction"),
                    user_id=user.id,
                )
                transactions.append(txn)

        db.add_all(transactions)
        db.commit()

        print(f"✅ Seeded {len(users)} users and {len(transactions)} transactions.")
        print("\n📋 Test Credentials:")
        for u in SAMPLE_USERS:
            print(f"   {u['role'].value:>8}  →  username: {u['username']}, password: {u['password']}")

    except Exception as e:
        db.rollback()
        print(f"❌ Seeding failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
