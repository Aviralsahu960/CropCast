"""Health and readiness endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import __version__
from app.config import get_settings
from app.database import check_db_connection, get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check() -> dict:
    """Basic liveness check showing active configuration mode (no secrets)."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": __version__,
        "environment": settings.app_env,
        "storage_backend": settings.storage_backend,
        "supported_default_crops": ["wheat", "corn", "pulses"],
    }


@router.get("/health/db")
def database_health(db: Session = Depends(get_db)) -> dict:
    """Verify connectivity to PostgreSQL (Supabase) or local SQLite."""
    try:
        check_db_connection(db)
        return {"status": "ok", "database": "reachable"}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database unreachable: {exc}",
        ) from exc
