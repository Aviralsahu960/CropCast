"""Location & photo privacy consent endpoints (proposal Section 10)."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import ConsentRecord, User
from app.schemas.common import ConsentResponse, ConsentUpdateRequest
from app.services.security import get_current_user

router = APIRouter(prefix="/consent", tags=["Privacy & Consent"])


@router.get("", response_model=ConsentResponse | None)
def get_latest_consent(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsentResponse | None:
    """Return the latest consent decision for the authenticated user."""
    record = db.scalar(
        select(ConsentRecord)
        .where(ConsentRecord.user_id == current_user.id)
        .order_by(desc(ConsentRecord.consented_at))
        .limit(1)
    )
    if record is None:
        return None
    return ConsentResponse.model_validate(record)


@router.post("", response_model=ConsentResponse, status_code=status.HTTP_201_CREATED)
def record_consent(
    payload: ConsentUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsentResponse:
    """Record explicit farmer consent for location and photo storage."""
    record = ConsentRecord(
        user_id=current_user.id,
        location_consent=payload.location_consent,
        photo_storage_consent=payload.photo_storage_consent,
        policy_version=payload.policy_version,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return ConsentResponse.model_validate(record)
