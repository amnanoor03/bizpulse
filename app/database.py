from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Parent class of all table models."""


def get_db():
    """Give one database session to a request, and close it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()