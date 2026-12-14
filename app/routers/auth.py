from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest
from app.security import hash_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    """FR-1: create a new account."""
    repo = UserRepository(db)

    if repo.get_by_email(data.email):
        raise HTTPException(status_code=409, detail="Email already registered")

    user = repo.create(
        business_name=data.business_name,
        email=data.email,
        password_hash=hash_password(data.password),
    )

    # Development mode: no email service yet, so the account is verified at once.
    if settings.app_env == "development":
        user.is_verified = True
        db.commit()

    return {"message": "Registration successful", "email": user.email}