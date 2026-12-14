from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """All database queries for the users table."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        """Find a user by email (emails are stored in lower case)."""
        return self.db.scalar(select(User).where(User.email == email.lower()))

    def create(self, business_name: str, email: str, password_hash: str) -> User:
        """Insert a new, unverified user and return it."""
        user = User(
            business_name=business_name,
            email=email.lower(),
            password_hash=password_hash,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user