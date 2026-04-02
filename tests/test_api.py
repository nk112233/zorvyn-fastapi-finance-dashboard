"""
Test suite for the Finance Tracker API.

Uses FastAPI's TestClient with an in-memory SQLite database
so tests are fast and isolated.

Run with:  python -m pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

# ── Test database setup ──────────────────────────────────────────────────────

SQLALCHEMY_TEST_URL = "sqlite:///./test_finance_tracker.db"

engine = create_engine(SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database():
    """Create tables before each test, drop after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


# ── Helper ───────────────────────────────────────────────────────────────────

def register_user(username="testuser", password="testpass123", role="admin"):
    """Register a user and return the auth token."""
    response = client.post("/api/auth/register", json={
        "username": username,
        "email": f"{username}@test.com",
        "password": password,
        "full_name": f"Test {username.title()}",
        "role": role,
    })
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ── Health Check ─────────────────────────────────────────────────────────────

class TestHealthCheck:
    def test_health(self):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


# ── Auth Tests ───────────────────────────────────────────────────────────────

class TestAuth:
    def test_register_success(self):
        response = client.post("/api/auth/register", json={
            "username": "newuser",
            "email": "new@test.com",
            "password": "password123",
            "role": "viewer",
        })
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert data["user"]["username"] == "newuser"
        assert data["user"]["role"] == "viewer"

    def test_register_duplicate_username(self):
        register_user("dupuser")
        response = client.post("/api/auth/register", json={
            "username": "dupuser",
            "email": "different@test.com",
            "password": "password123",
        })
        assert response.status_code == 409

    def test_register_invalid_password(self):
        response = client.post("/api/auth/register", json={
            "username": "short",
            "email": "short@test.com",
            "password": "12",  # Too short
        })
        assert response.status_code == 422

    def test_login_success(self):
        register_user("logintest", "mypassword")
        response = client.post("/api/auth/login", json={
            "username": "logintest",
            "password": "mypassword",
        })
        assert response.status_code == 200
        assert "access_token" in response.json()

    def test_login_wrong_password(self):
        register_user("wrongpw")
        response = client.post("/api/auth/login", json={
            "username": "wrongpw",
            "password": "wrongpassword",
        })
        assert response.status_code == 401

    def test_get_me(self):
        token = register_user("meuser")
        response = client.get("/api/auth/me", headers=auth_headers(token))
        assert response.status_code == 200
        assert response.json()["username"] == "meuser"


# ── Transaction Tests ────────────────────────────────────────────────────────

class TestTransactions:
    def test_create_transaction(self):
        token = register_user("txnuser", role="admin")
        response = client.post("/api/transactions/", json={
            "amount": 1500.00,
            "type": "income",
            "category": "salary",
            "description": "Monthly salary",
        }, headers=auth_headers(token))
        assert response.status_code == 201
        data = response.json()
        assert data["amount"] == 1500.00
        assert data["type"] == "income"
        assert data["category"] == "salary"

    def test_create_transaction_invalid_amount(self):
        token = register_user("badamt", role="admin")
        response = client.post("/api/transactions/", json={
            "amount": -100,
            "type": "expense",
            "category": "food",
        }, headers=auth_headers(token))
        assert response.status_code == 422

    def test_list_transactions_with_pagination(self):
        token = register_user("listuser", role="admin")
        # Create 5 transactions
        for i in range(5):
            client.post("/api/transactions/", json={
                "amount": 100 + i,
                "type": "expense",
                "category": "groceries",
            }, headers=auth_headers(token))

        response = client.get(
            "/api/transactions/?page=1&page_size=3",
            headers=auth_headers(token),
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 3
        assert data["total"] == 5
        assert data["total_pages"] == 2

    def test_filter_by_type(self):
        token = register_user("filteruser", role="admin")
        client.post("/api/transactions/", json={
            "amount": 500, "type": "income", "category": "salary",
        }, headers=auth_headers(token))
        client.post("/api/transactions/", json={
            "amount": 50, "type": "expense", "category": "food",
        }, headers=auth_headers(token))

        response = client.get(
            "/api/transactions/?type=income",
            headers=auth_headers(token),
        )
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["type"] == "income"

    def test_update_transaction(self):
        token = register_user("upduser", role="admin")
        create_resp = client.post("/api/transactions/", json={
            "amount": 100, "type": "expense", "category": "food",
        }, headers=auth_headers(token))
        txn_id = create_resp.json()["id"]

        response = client.put(f"/api/transactions/{txn_id}", json={
            "amount": 200,
            "category": "dining",
        }, headers=auth_headers(token))
        assert response.status_code == 200
        assert response.json()["amount"] == 200
        assert response.json()["category"] == "dining"

    def test_delete_transaction(self):
        token = register_user("deluser", role="admin")
        create_resp = client.post("/api/transactions/", json={
            "amount": 75, "type": "expense", "category": "transport",
        }, headers=auth_headers(token))
        txn_id = create_resp.json()["id"]

        response = client.delete(f"/api/transactions/{txn_id}", headers=auth_headers(token))
        assert response.status_code == 204

        get_resp = client.get(f"/api/transactions/{txn_id}", headers=auth_headers(token))
        assert get_resp.status_code == 404


# ── Role-Based Access Tests ─────────────────────────────────────────────────

class TestRoleAccess:
    def test_viewer_cannot_create_transaction(self):
        token = register_user("viewonly", role="viewer")
        response = client.post("/api/transactions/", json={
            "amount": 100, "type": "expense", "category": "food",
        }, headers=auth_headers(token))
        assert response.status_code == 403

    def test_viewer_cannot_delete_transaction(self):
        admin_token = register_user("adminfor_del", role="admin")
        create_resp = client.post("/api/transactions/", json={
            "amount": 100, "type": "expense", "category": "food",
        }, headers=auth_headers(admin_token))
        txn_id = create_resp.json()["id"]

        viewer_token = register_user("viewer_del", role="viewer")
        response = client.delete(
            f"/api/transactions/{txn_id}",
            headers=auth_headers(viewer_token),
        )
        assert response.status_code == 403

    def test_viewer_cannot_list_users(self):
        token = register_user("viewerlist", role="viewer")
        response = client.get("/api/users/", headers=auth_headers(token))
        assert response.status_code == 403

    def test_admin_can_list_users(self):
        token = register_user("adminlist", role="admin")
        response = client.get("/api/users/", headers=auth_headers(token))
        assert response.status_code == 200


# ── Analytics Tests ──────────────────────────────────────────────────────────

class TestAnalytics:
    def test_summary_empty(self):
        token = register_user("emptyuser", role="admin")
        response = client.get("/api/analytics/summary", headers=auth_headers(token))
        assert response.status_code == 200
        data = response.json()
        assert data["total_income"] == 0
        assert data["total_expenses"] == 0
        assert data["current_balance"] == 0

    def test_summary_with_data(self):
        token = register_user("sumuser", role="admin")
        client.post("/api/transactions/", json={
            "amount": 5000, "type": "income", "category": "salary",
        }, headers=auth_headers(token))
        client.post("/api/transactions/", json={
            "amount": 1200, "type": "expense", "category": "rent",
        }, headers=auth_headers(token))
        client.post("/api/transactions/", json={
            "amount": 300, "type": "expense", "category": "groceries",
        }, headers=auth_headers(token))

        response = client.get("/api/analytics/summary", headers=auth_headers(token))
        assert response.status_code == 200
        data = response.json()
        assert data["total_income"] == 5000
        assert data["total_expenses"] == 1500
        assert data["current_balance"] == 3500
        assert data["transaction_count"] == 3
        assert len(data["expense_categories"]) == 2
        assert data["top_expense_category"] == "rent"


# ── Export Tests ─────────────────────────────────────────────────────────────

class TestExport:
    def test_export_csv(self):
        token = register_user("csvuser", role="admin")
        client.post("/api/transactions/", json={
            "amount": 100, "type": "expense", "category": "food",
        }, headers=auth_headers(token))

        response = client.get("/api/export/transactions/csv", headers=auth_headers(token))
        assert response.status_code == 200
        assert "text/csv" in response.headers["content-type"]
        assert "food" in response.text

    def test_export_json(self):
        token = register_user("jsonuser", role="admin")
        client.post("/api/transactions/", json={
            "amount": 200, "type": "income", "category": "freelance",
        }, headers=auth_headers(token))

        response = client.get("/api/export/transactions/json", headers=auth_headers(token))
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["category"] == "freelance"
