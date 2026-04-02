# Finance Tracker API

A Python-powered finance tracking system built with **FastAPI**, **SQLAlchemy**, and **SQLite**. Provides RESTful APIs for managing financial records (income/expenses), generating analytical summaries, and enforcing role-based access control.

---

## 🏗️ Architecture

```
app/
├── main.py                  # FastAPI application entry point
├── config.py                # Centralized settings (env-based)
├── database.py              # SQLAlchemy engine, session, Base
├── seed.py                  # Sample data seeder
├── models/
│   ├── user.py              # User ORM model with roles
│   └── transaction.py       # Transaction ORM model
├── schemas/
│   ├── user.py              # User request/response validation
│   ├── transaction.py       # Transaction validation + pagination
│   └── analytics.py         # Summary/analytics response models
├── services/
│   ├── auth.py              # JWT, password hashing, RBAC guards
│   ├── user_service.py      # User business logic
│   ├── transaction_service.py  # Transaction CRUD + filtering
│   └── analytics_service.py # Financial summary computations
├── routes/
│   ├── auth_routes.py       # /api/auth/* (register, login, me)
│   ├── user_routes.py       # /api/users/* (admin CRUD)
│   ├── transaction_routes.py # /api/transactions/* (CRUD + filters)
│   ├── analytics_routes.py  # /api/analytics/* (summary)
│   └── export_routes.py     # /api/export/* (CSV/JSON download)
tests/
└── test_api.py              # 20+ automated tests
```

### Design Decisions

- **Layered architecture**: Routes → Services → Models. Route handlers stay thin; business logic lives in services.
- **Dependency injection**: Database sessions and auth are injected via FastAPI's `Depends()`.
- **Role-based access**: A factory function `require_role()` generates middleware-like guards.
- **SQL-level analytics**: Summaries use `func.sum`, `func.avg`, and `case()` expressions — no Python-level loops over rows.

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- pip

### Setup

```bash
# 1. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Seed the database with sample data
python -m app.seed

# 4. Start the server
uvicorn app.main:app --reload --port 8000
```

The API is now live at **http://localhost:8000**.

- Interactive docs: [http://localhost:8000/docs](http://localhost:8000/docs) (Swagger UI)
- Alternative docs: [http://localhost:8000/redoc](http://localhost:8000/redoc) (ReDoc)

---

## 🔐 Default Credentials

| Role     | Username   | Password     |
|----------|------------|--------------|
| Admin    | `admin`    | `admin123`   |
| Analyst  | `analyst`  | `analyst123` |
| Viewer   | `viewer`   | `viewer123`  |

---

## 📡 API Endpoints

### Authentication
| Method | Endpoint             | Description                | Auth Required |
|--------|----------------------|----------------------------|:---:|
| POST   | `/api/auth/register` | Register a new user        | ❌ |
| POST   | `/api/auth/login`    | Login and get JWT          | ❌ |
| GET    | `/api/auth/me`       | Get current user profile   | ✅ |

### Transactions
| Method | Endpoint                  | Description              | Role       |
|--------|---------------------------|--------------------------|------------|
| POST   | `/api/transactions/`      | Create a transaction     | Admin      |
| GET    | `/api/transactions/`      | List (filtered, paged)   | Any        |
| GET    | `/api/transactions/{id}`  | Get by ID                | Any (own)  |
| PUT    | `/api/transactions/{id}`  | Update a transaction     | Admin      |
| DELETE | `/api/transactions/{id}`  | Delete a transaction     | Admin      |

**Query filters**: `type`, `category`, `start_date`, `end_date`, `min_amount`, `max_amount`, `page`, `page_size`

### Analytics
| Method | Endpoint                | Description               | Role |
|--------|-------------------------|---------------------------|------|
| GET    | `/api/analytics/summary`| Full financial summary    | Any  |

### Users (Admin only)
| Method | Endpoint            | Description       |
|--------|---------------------|--------------------|
| GET    | `/api/users/`       | List all users     |
| GET    | `/api/users/{id}`   | Get user by ID     |
| PUT    | `/api/users/{id}`   | Update user        |
| DELETE | `/api/users/{id}`   | Delete user        |

### Export
| Method | Endpoint                         | Description           |
|--------|----------------------------------|-----------------------|
| GET    | `/api/export/transactions/csv`   | Download as CSV file  |
| GET    | `/api/export/transactions/json`  | Download as JSON file |

---

## 🧪 Running Tests

```bash
pip install pytest httpx
python -m pytest tests/ -v
```

Expected output: **20+ tests passing** covering:
- Authentication (register, login, duplicate handling, validation)
- Transaction CRUD (create, read, update, delete)
- Pagination and filtering
- Role-based access control (viewer vs admin permissions)
- Analytics (empty state and with data)
- Export (CSV and JSON)

---

## 📊 Summary & Analytics

The `/api/analytics/summary` endpoint returns:

```json
{
  "total_income": 15000.00,
  "total_expenses": 8500.00,
  "current_balance": 6500.00,
  "transaction_count": 35,
  "income_categories": [
    { "category": "salary", "total": 12000.00, "count": 6, "percentage": 80.00 }
  ],
  "expense_categories": [
    { "category": "rent", "total": 3600.00, "count": 3, "percentage": 42.35 }
  ],
  "monthly_totals": [
    { "year": 2026, "month": 3, "income": 5000.00, "expenses": 3200.00, "net": 1800.00 }
  ],
  "recent_transactions": [...],
  "top_expense_category": "rent",
  "top_income_category": "salary",
  "average_transaction": 671.43
}
```

---

## 🛡️ Role-Based Access Control

| Capability               | Viewer | Analyst | Admin |
|--------------------------|:------:|:-------:|:-----:|
| View own transactions    |   ✅   |   ✅    |  ✅   |
| Filter transactions      |   ✅   |   ✅    |  ✅   |
| View financial summary   |   ✅   |   ✅    |  ✅   |
| Create transactions      |   ❌   |   ❌    |  ✅   |
| Update transactions      |   ❌   |   ❌    |  ✅   |
| Delete transactions      |   ❌   |   ❌    |  ✅   |
| Manage users             |   ❌   |   ❌    |  ✅   |
| Export data              |   ✅   |   ✅    |  ✅   |
| View all users' data     |   ❌   |   ❌    |  ✅   |

---

## ⚙️ Configuration

Settings can be overridden via environment variables or a `.env` file:

| Variable                      | Default                                  |
|-------------------------------|------------------------------------------|
| `DATABASE_URL`                | `sqlite:///./finance_tracker.db`         |
| `SECRET_KEY`                  | *(change in production)*                 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60`                                     |
| `DEBUG`                       | `False`                                  |
| `DEFAULT_PAGE_SIZE`           | `20`                                     |
| `MAX_PAGE_SIZE`               | `100`                                    |

---

## 🧰 Tech Stack

- **Framework**: FastAPI 0.115
- **ORM**: SQLAlchemy 2.0
- **Database**: SQLite (swappable to PostgreSQL/MySQL)
- **Validation**: Pydantic v2
- **Authentication**: JWT via python-jose + bcrypt
- **Testing**: pytest + FastAPI TestClient

---

## 📝 Assumptions

1. **Single-user per transaction**: Each transaction belongs to exactly one user.
2. **Positive amounts**: All amounts are stored as positive floats; the `type` field determines income vs. expense.
3. **Case-insensitive categories**: Categories are normalized to lowercase on creation.
4. **Admin-scoped analytics**: Admins see aggregate data across all users; non-admins see only their own.
5. **Simplified auth**: JWT tokens are stateless (no refresh tokens or token blacklisting).
6. **SQLite for simplicity**: The `DATABASE_URL` can be changed to PostgreSQL or MySQL without code changes — only the connection string needs updating.

---


