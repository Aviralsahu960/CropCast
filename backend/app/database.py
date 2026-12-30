"""SQLAlchemy 2.0 database engine and session management.

Supports Supabase PostgreSQL (via psycopg3) and SQLite fallback for local dev/tests.
"""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Base class for all CropCast ORM models."""


def _build_engine(database_url: str):
    connect_args: dict = {}
    engine_kwargs: dict = {"pool_pre_ping": True}

    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    else:
        # Friendly defaults for Supabase PostgreSQL poolers
        engine_kwargs["pool_size"] = 5
        engine_kwargs["max_overflow"] = 10

    return create_engine(database_url, connect_args=connect_args, **engine_kwargs)


settings = get_settings()
engine = _build_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db() -> None:
    """Create tables if missing and apply safe additive column migrations."""
    # Import entities so all metadata tables are registered before create_all.
    from sqlalchemy import inspect

    from app.models import entities  # noqa: F401

    Base.metadata.create_all(bind=engine)

    # Safe migration for existing databases created before `users.is_verified` existed.
    inspector = inspect(engine)
    if "users" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("users")}
        if "is_verified" not in cols:
            default_sql = "FALSE" if not str(engine.url).startswith("sqlite") else "0"
            with engine.begin() as conn:
                conn.execute(text(f"ALTER TABLE users ADD COLUMN is_verified BOOLEAN NOT NULL DEFAULT {default_sql}"))


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection(db: Session) -> bool:
    """Run a lightweight connectivity check against the active database."""
    db.execute(text("SELECT 1"))
    return True
