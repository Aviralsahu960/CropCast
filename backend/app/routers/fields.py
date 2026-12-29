"""CRUD endpoints for farmer field profiles (wheat, corn, pulses, or custom crop)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import FieldProfile, User
from app.schemas.common import (
    FieldProfileCreate,
    FieldProfileResponse,
    FieldProfileUpdate,
    MessageResponse,
)
from app.services.security import get_current_user
from app.services.storage import StorageError, build_storage_adapter

router = APIRouter(prefix="/fields", tags=["Field Profiles"])


def _get_owned_field(field_id: str, user_id: str, db: Session) -> FieldProfile:
    field = db.get(FieldProfile, field_id)
    if field is None or field.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field profile not found.")
    return field


@router.get("", response_model=list[FieldProfileResponse])
def list_fields(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FieldProfileResponse]:
    """List all field profiles belonging to the authenticated user."""
    rows = db.scalars(
        select(FieldProfile)
        .where(FieldProfile.user_id == current_user.id)
        .order_by(desc(FieldProfile.created_at))
    ).all()
    return [FieldProfileResponse.model_validate(row) for row in rows]


@router.post("", response_model=FieldProfileResponse, status_code=status.HTTP_201_CREATED)
def create_field(
    payload: FieldProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FieldProfileResponse:
    """Create a new crop plot profile."""
    field = FieldProfile(
        user_id=current_user.id,
        plot_name=payload.plot_name.strip(),
        crop_type=payload.crop_type.strip().lower(),
        variety=payload.variety.strip() if payload.variety else None,
        sowing_date=payload.sowing_date,
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_label=payload.location_label.strip() if payload.location_label else None,
        irrigation_type=payload.irrigation_type,
        area_acres=payload.area_acres,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(field)
    db.commit()
    db.refresh(field)
    return FieldProfileResponse.model_validate(field)


@router.get("/{field_id}", response_model=FieldProfileResponse)
def get_field(
    field_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FieldProfileResponse:
    """Retrieve a single field profile owned by the authenticated user."""
    field = _get_owned_field(field_id, current_user.id, db)
    return FieldProfileResponse.model_validate(field)


@router.patch("/{field_id}", response_model=FieldProfileResponse)
def update_field(
    field_id: str,
    payload: FieldProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FieldProfileResponse:
    """Update selected fields on a crop plot profile."""
    field = _get_owned_field(field_id, current_user.id, db)
    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        if key == "crop_type" and isinstance(value, str):
            value = value.strip().lower()
        elif isinstance(value, str):
            value = value.strip()
        setattr(field, key, value)

    db.commit()
    db.refresh(field)
    return FieldProfileResponse.model_validate(field)


@router.delete("/{field_id}", response_model=MessageResponse)
def delete_field(
    field_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete a field profile along with its stored photos, forecasts, and advice."""
    field = _get_owned_field(field_id, current_user.id, db)
    storage_keys = [photo.storage_key for photo in field.photos]
    if storage_keys:
        try:
            adapter = build_storage_adapter()
            for key in storage_keys:
                adapter.delete_object(key)
        except StorageError:
            pass

    db.delete(field)
    db.commit()
    return MessageResponse(
        message_en="Field profile and its associated records were deleted.",
        message_hi="खेत की जानकारी और उससे जुड़े रिकॉर्ड हटा दिए गए हैं।",
    )
