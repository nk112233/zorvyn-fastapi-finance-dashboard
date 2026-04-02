"""
User service – business logic for user management.

Keeps route handlers thin by centralizing database queries,
validation, and transformations here.
"""

from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserUpdate
from app.services.auth import hash_password, verify_password


def get_user_by_id(db: Session, user_id: int) -> User:
    """Fetch a user by primary key. Raises 404 if not found."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """Fetch a user by username (case-insensitive)."""
    return db.query(User).filter(User.username == username.lower()).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Fetch a user by email."""
    return db.query(User).filter(User.email == email.lower()).first()


def list_users(db: Session, skip: int = 0, limit: int = 20) -> List[User]:
    """Return a paginated list of all users."""
    return db.query(User).offset(skip).limit(limit).all()


def create_user(db: Session, data: UserCreate) -> User:
    """
    Register a new user.
    Raises 409 if username or email already exist.
    """
    if get_user_by_username(db, data.username):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already taken",
        )
    if get_user_by_email(db, data.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        username=data.username.lower(),
        email=data.email.lower(),
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role=data.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user_id: int, data: UserUpdate) -> User:
    """
    Update user fields. Only non-None fields in `data` are applied.
    """
    user = get_user_by_id(db, user_id)

    update_data = data.model_dump(exclude_unset=True)
    if "email" in update_data:
        existing = get_user_by_email(db, update_data["email"])
        if existing and existing.id != user_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already in use by another user",
            )

    for field, value in update_data.items():
        if field == "is_active":
            value = 1 if value else 0
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: int) -> None:
    """Permanently delete a user and all associated transactions."""
    user = get_user_by_id(db, user_id)
    db.delete(user)
    db.commit()


def authenticate_user(db: Session, username: str, password: str) -> User:
    """
    Verify credentials. Returns the User on success.
    Raises 401 with a generic message on failure (avoids username enumeration).
    """
    user = get_user_by_username(db, username)
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )
    return user
