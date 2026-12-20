from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User, utcnow
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

MAX_FAILED_ATTEMPTS = 3  # SRS BR-2
LOCK_MINUTES = 15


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

    # No email service yet, so accounts are verified at once.
    # Set AUTO_VERIFY_ACCOUNTS=false when a real verification email exists.
    if settings.auto_verify_accounts:
        user.is_verified = True
        db.commit()

    return {"message": "Registration successful", "email": user.email}


@router.post("/login")
def login(data: LoginRequest, response: Response, db: Session = Depends(get_db)):
    """FR-2: log in and receive a 24-hour token in an httpOnly cookie."""
    repo = UserRepository(db)
    user = repo.get_by_email(data.email)

    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    now = utcnow()
    if user.locked_until and user.locked_until > now:
        raise HTTPException(status_code=423, detail="Account locked. Try again later")

    if not user.is_verified or not user.is_active:
        raise HTTPException(status_code=403, detail="Account is not verified or is inactive")

    if not verify_password(data.password, user.password_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= MAX_FAILED_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=LOCK_MINUTES)
            user.failed_attempts = 0  # fresh count once the lock ends
            print(f"[DEV] Lockout email would be sent to {user.email}")
        repo.save(user)
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Correct password: reset the counters and issue the token
    user.failed_attempts = 0
    user.locked_until = None
    user.last_login = now
    repo.save(user)

    token = create_access_token(str(user.user_id), user.role)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,  # true on a host that serves HTTPS
        max_age=settings.jwt_expire_hours * 3600,
    )
    return {"message": "Login successful", "business_name": user.business_name}


@router.get("/me")
def me(current_user: User = Depends(get_current_user)):
    """Who is logged in? Used to check the cookie and by the web pages later."""
    return {"business_name": current_user.business_name, "email": current_user.email}


@router.post("/logout")
def logout(response: Response, current_user: User = Depends(get_current_user)):
    """Clear the login cookie (SDD endpoint table)."""
    response.delete_cookie("access_token")
    return {"message": "Logged out"}