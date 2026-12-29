"""OpenCV photo quality check endpoint (proposal Figure 1 step 3)."""

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.config import get_settings
from app.services.image_quality import ImageDecodeError, check_photo_quality

router = APIRouter(prefix="/photos", tags=["Photos"])

_ALLOWED_CONTENT_PREFIXES = ("image/", "application/octet-stream")


@router.post("/check")
async def check_uploaded_photo_quality(file: UploadFile = File(...)) -> dict:
    """Validate sharpness, brightness, contrast, and resolution of a standing-crop photo."""
    settings = get_settings()
    content_type = (file.content_type or "").lower()
    if content_type and not content_type.startswith(_ALLOWED_CONTENT_PREFIXES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a valid image file (JPEG, PNG, or WebP).",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds max upload limit of {settings.max_upload_bytes // (1024 * 1024)} MB.",
        )

    try:
        result = check_photo_quality(raw_bytes)
    except ImageDecodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return result.to_dict()
