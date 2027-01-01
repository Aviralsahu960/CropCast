"""End-to-end advisory pipeline, maturity follow-up, weather alerts, and photo diary (Phase 5)."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.entities import (
    AdvisoryLog,
    ConsentRecord,
    FieldProfile,
    ForecastSnapshot,
    PhotoEntry,
    User,
    WeatherAlert,
)
from app.services.decision_engine import CropStage, decide_advisory
from app.services.geocoding import reverse_geocode_label
from app.services.image_quality import (
    _ISSUE_GUIDANCE,
    ImageDecodeError,
    check_photo_quality,
    compress_image_to_jpeg,
    compute_crop_presence_ratio,
)
from app.services.ml_inference import CropCastPredictor, CropDiseasePredictor
from app.services.security import get_current_user
from app.services.storage import StorageError, build_storage_adapter
from app.services.weather import (
    WeatherServiceError,
    evaluate_weather_alerts,
    fetch_5day_forecast,
    parse_open_meteo_daily,
)

router = APIRouter(tags=["Advisory & Diary"])
_predictor = CropCastPredictor()
_disease_predictor = CropDiseasePredictor()


class MaturityConfirmRequest(BaseModel):
    farmer_confirmed_mature: bool


def _get_owned_field(field_id: str, user_id: str, db: Session) -> FieldProfile:
    field = db.get(FieldProfile, field_id)
    if field is None or field.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field profile not found.")
    return field


def _has_photo_consent(user_id: str, db: Session) -> bool:
    latest = db.scalar(
        select(ConsentRecord)
        .where(ConsentRecord.user_id == user_id)
        .order_by(desc(ConsentRecord.consented_at))
        .limit(1)
    )
    return bool(latest and latest.photo_storage_consent)


def _load_or_fetch_forecast(field: FieldProfile, db: Session):
    """Fetch fresh 5-day Open-Meteo forecast; fall back to latest cached snapshot if offline."""
    try:
        days, raw_payload, fetched_at = fetch_5day_forecast(field.latitude, field.longitude, forecast_days=5)
        matched_crop, alerts, summary = evaluate_weather_alerts(field.crop_type, days)
        snapshot = ForecastSnapshot(
            field_id=field.id,
            provider="open-meteo",
            fetched_at=fetched_at,
            forecast_days=len(days),
            daily_payload=raw_payload,
        )
        db.add(snapshot)
        db.flush()
        for item in alerts:
            db.add(
                WeatherAlert(
                    field_id=field.id,
                    forecast_id=snapshot.id,
                    target_date=item.target_date,
                    alert_code=item.alert_code,
                    severity=item.severity,
                    measured_value=item.measured_value,
                    threshold_value=item.threshold_value,
                    message_en=item.message_en,
                    message_hi=item.message_hi,
                )
            )
        return snapshot, matched_crop, alerts, summary, False
    except WeatherServiceError:
        cached = db.scalar(
            select(ForecastSnapshot)
            .where(ForecastSnapshot.field_id == field.id)
            .order_by(desc(ForecastSnapshot.fetched_at))
            .limit(1)
        )
        if cached is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Weather forecast is unavailable and no cached forecast exists for this field.",
            )
        days = parse_open_meteo_daily(cached.daily_payload)
        matched_crop, alerts, summary = evaluate_weather_alerts(field.crop_type, days)
        return cached, matched_crop, alerts, summary, True


MIN_CROP_COLOR_RATIO = 0.14
MIN_AUTODETECT_CROP_CONFIDENCE = 0.60


def _no_crop_response(quality) -> dict:
    en, hi = _ISSUE_GUIDANCE["no_crop_found"]
    q_dict = quality.to_dict()
    q_dict["passed"] = False
    q_dict["issues"] = ["no_crop_found"]
    q_dict["guidance_en"] = [en]
    q_dict["guidance_hi"] = [hi]
    return {"status": "retake_required", "quality": q_dict}


@router.post("/advisory/quick-scan")
async def quick_scan_crop_photo(
    file: UploadFile = File(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    crop_type: str | None = Form(default=None),
    farmer_confirmed_mature: bool | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """One-tap scan: photo + GPS -> auto location label, weather, stage check, and action card."""
    settings = get_settings()
    if not _has_photo_consent(current_user.id, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please grant photo storage consent before scanning crop photos.",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds max upload limit of {settings.max_upload_bytes // (1024 * 1024)} MB.",
        )

    try:
        quality = check_photo_quality(raw_bytes)
    except ImageDecodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not quality.passed:
        return {"status": "retake_required", "quality": quality.to_dict()}

    crop_ratio = compute_crop_presence_ratio(raw_bytes)
    if crop_ratio < MIN_CROP_COLOR_RATIO:
        return _no_crop_response(quality)

    compressed_bytes, _w, _h = compress_image_to_jpeg(raw_bytes, max_side=1280, jpeg_quality=80)

    # Auto-detect crop type & any visible disease using the trained 22-class EfficientNet model.
    disease_prediction = _disease_predictor.predict_image_bytes(compressed_bytes)

    crop_clean = (crop_type or "").strip().lower()
    if crop_clean:
        crop_detection_status = "user_selected"
        effective_crop = crop_clean
    elif (
        disease_prediction.model_status == "trained"
        and disease_prediction.detected_crop
        and (disease_prediction.confidence or 0.0) >= MIN_AUTODETECT_CROP_CONFIDENCE
    ):
        crop_detection_status = "auto_detected"
        effective_crop = disease_prediction.detected_crop
    elif disease_prediction.model_status == "trained":
        # Non-crop / ambiguous photo (e.g., laptop, desk, wall): never guess a fake crop or disease.
        return _no_crop_response(quality)
    else:
        crop_detection_status = "needs_confirmation"
        effective_crop = "wheat"

    location_label = reverse_geocode_label(latitude, longitude)

    # Match an existing quick-scan field near the same coordinates, or create one automatically.
    field = db.scalar(
        select(FieldProfile)
        .where(
            FieldProfile.user_id == current_user.id,
            FieldProfile.plot_name == "Quick Scan Field",
        )
        .limit(1)
    )
    if field is None:
        field = FieldProfile(
            user_id=current_user.id,
            plot_name="Quick Scan Field",
            crop_type=effective_crop,
            latitude=latitude,
            longitude=longitude,
            location_label=location_label,
            irrigation_type="rainfed",
        )
        db.add(field)
        db.flush()
    else:
        field.latitude = latitude
        field.longitude = longitude
        field.location_label = location_label
        field.crop_type = effective_crop

    photo_id = str(uuid4())
    date_prefix = datetime.now(timezone.utc).strftime("%Y/%m")
    storage_key = f"{current_user.id}/{field.id}/{date_prefix}/{photo_id}.jpg"
    try:
        storage = build_storage_adapter(settings)
        saved_key = storage.upload_bytes(storage_key, compressed_bytes, content_type="image/jpeg")
        photo_url = storage.get_access_url(saved_key)
    except StorageError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    prediction = _predictor.predict_image_bytes(compressed_bytes)

    photo = PhotoEntry(
        id=photo_id,
        field_id=field.id,
        storage_backend=storage.backend_name,
        storage_key=saved_key,
        content_type="image/jpeg",
        size_bytes=len(compressed_bytes),
        quality_passed=True,
        blur_score=quality.blur_score,
        brightness_score=quality.brightness_score,
        quality_issues=[],
        predicted_stage=prediction.predicted_stage,
        stage_confidence=prediction.stage_confidence,
        lodging_detected=prediction.lodging_detected,
        lodging_confidence=prediction.lodging_confidence,
        model_version=prediction.model_version,
    )
    db.add(photo)
    db.flush()

    snapshot, matched_crop, alerts, summary, used_cached_weather = _load_or_fetch_forecast(field, db)
    stage_typed: CropStage | None = (
        prediction.predicted_stage  # type: ignore[assignment]
        if prediction.predicted_stage in ("growing", "nearly_ready", "ready")
        else None
    )
    decision = decide_advisory(
        crop_type=effective_crop,
        crop_stage=stage_typed,
        stage_confidence=prediction.stage_confidence,
        weather_summary=summary,
        farmer_confirmed_mature=farmer_confirmed_mature,
        lodging_detected=prediction.lodging_detected,
    )

    advisory = AdvisoryLog(
        field_id=field.id,
        photo_id=photo.id,
        forecast_id=snapshot.id,
        crop_stage_used=prediction.predicted_stage,
        stage_confidence=prediction.stage_confidence,
        farmer_confirmed_mature=farmer_confirmed_mature,
        weather_summary_code=decision.weather_summary_code,
        action_code=decision.action_code,
        action_en=decision.action_en,
        action_hi=decision.action_hi,
        reason_en=decision.reason_en,
        reason_hi=decision.reason_hi,
        follow_up_en=decision.follow_up_en,
        follow_up_hi=decision.follow_up_hi,
        confidence_level=decision.confidence_level,
        rule_version=decision.rule_version,
        weather_updated_at=snapshot.fetched_at,
    )
    db.add(advisory)
    db.commit()
    db.refresh(advisory)

    return {
        "status": "ok",
        "advisory_id": advisory.id,
        "field_id": field.id,
        "photo_id": photo.id,
        "photo_url": photo_url,
        "location_label": location_label,
        "latitude": round(latitude, 5),
        "longitude": round(longitude, 5),
        "crop_type": effective_crop,
        "crop_detection_status": crop_detection_status,
        "crop_detection_note_en": (
            f"Auto-detected {effective_crop} from photo."
            if crop_detection_status == "auto_detected"
            else (
                "Using your selected crop type."
                if crop_detection_status == "user_selected"
                else "Low confidence — please confirm crop type."
            )
        ),
        "crop_detection_note_hi": (
            f"फ़ोटो से फसल अपने आप पहचानी गई: {effective_crop}।"
            if crop_detection_status == "auto_detected"
            else (
                "आपकी चुनी हुई फसल लागू है।"
                if crop_detection_status == "user_selected"
                else "पहचान का विश्वास स्तर कम है — कृपया फसल की पुष्टि करें।"
            )
        ),
        "matched_rule_crop": matched_crop,
        "used_cached_weather": used_cached_weather,
        "weather_updated_at": snapshot.fetched_at.isoformat(),
        "quality": quality.to_dict(),
        "prediction": prediction.to_dict(),
        "disease_check": disease_prediction.to_dict(),
        "alerts": [a.to_dict() for a in alerts],
        "action_card": decision.to_dict(),
    }


@router.post("/fields/{field_id}/advisory")
async def analyze_field_photo(
    field_id: str,
    file: UploadFile = File(...),
    farmer_confirmed_mature: bool | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Full CropCast pipeline: quality check -> compress -> store -> ML -> weather -> action card."""
    settings = get_settings()
    field = _get_owned_field(field_id, current_user.id, db)

    if not _has_photo_consent(current_user.id, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please grant photo storage consent before uploading crop photos.",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds max upload limit of {settings.max_upload_bytes // (1024 * 1024)} MB.",
        )

    # Step 1: OpenCV photo quality check (Figure 1 step 3 retake loop)
    try:
        quality = check_photo_quality(raw_bytes)
    except ImageDecodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not quality.passed:
        return {
            "status": "retake_required",
            "quality": quality.to_dict(),
        }

    if compute_crop_presence_ratio(raw_bytes) < MIN_CROP_COLOR_RATIO:
        return _no_crop_response(quality)

    # Step 2: Compress image for poor connectivity & free-tier storage efficiency (Section 10)
    compressed_bytes, _w, _h = compress_image_to_jpeg(raw_bytes, max_side=1280, jpeg_quality=80)

    # Step 3: Store privately in Supabase Storage (or local dev adapter)
    photo_id = str(uuid4())
    date_prefix = datetime.now(timezone.utc).strftime("%Y/%m")
    storage_key = f"{current_user.id}/{field.id}/{date_prefix}/{photo_id}.jpg"
    try:
        storage = build_storage_adapter(settings)
        saved_key = storage.upload_bytes(storage_key, compressed_bytes, content_type="image/jpeg")
        photo_url = storage.get_access_url(saved_key)
    except StorageError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    # Step 4: EfficientNet growth stage/lodging + crop disease inference
    prediction = _predictor.predict_image_bytes(compressed_bytes)
    disease_prediction = _disease_predictor.predict_image_bytes(compressed_bytes)

    photo = PhotoEntry(
        id=photo_id,
        field_id=field.id,
        storage_backend=storage.backend_name,
        storage_key=saved_key,
        content_type="image/jpeg",
        size_bytes=len(compressed_bytes),
        quality_passed=True,
        blur_score=quality.blur_score,
        brightness_score=quality.brightness_score,
        quality_issues=[],
        predicted_stage=prediction.predicted_stage,
        stage_confidence=prediction.stage_confidence,
        lodging_detected=prediction.lodging_detected,
        lodging_confidence=prediction.lodging_confidence,
        model_version=prediction.model_version,
    )
    db.add(photo)
    db.flush()

    # Step 5: 5-day Open-Meteo forecast (with cached fallback) + alert evaluation
    snapshot, matched_crop, alerts, summary, used_cached_weather = _load_or_fetch_forecast(field, db)

    # Step 6: Figure 3 rule-based decision engine
    stage_typed: CropStage | None = (
        prediction.predicted_stage  # type: ignore[assignment]
        if prediction.predicted_stage in ("growing", "nearly_ready", "ready")
        else None
    )
    decision = decide_advisory(
        crop_type=field.crop_type,
        crop_stage=stage_typed,
        stage_confidence=prediction.stage_confidence,
        weather_summary=summary,
        farmer_confirmed_mature=farmer_confirmed_mature,
        lodging_detected=prediction.lodging_detected,
    )

    advisory = AdvisoryLog(
        field_id=field.id,
        photo_id=photo.id,
        forecast_id=snapshot.id,
        crop_stage_used=prediction.predicted_stage,
        stage_confidence=prediction.stage_confidence,
        farmer_confirmed_mature=farmer_confirmed_mature,
        weather_summary_code=decision.weather_summary_code,
        action_code=decision.action_code,
        action_en=decision.action_en,
        action_hi=decision.action_hi,
        reason_en=decision.reason_en,
        reason_hi=decision.reason_hi,
        follow_up_en=decision.follow_up_en,
        follow_up_hi=decision.follow_up_hi,
        confidence_level=decision.confidence_level,
        rule_version=decision.rule_version,
        weather_updated_at=snapshot.fetched_at,
    )
    db.add(advisory)
    db.commit()
    db.refresh(advisory)

    return {
        "status": "ok",
        "advisory_id": advisory.id,
        "photo_id": photo.id,
        "photo_url": photo_url,
        "photo_size_bytes": len(compressed_bytes),
        "matched_rule_crop": matched_crop,
        "used_cached_weather": used_cached_weather,
        "weather_updated_at": snapshot.fetched_at.isoformat(),
        "quality": quality.to_dict(),
        "prediction": prediction.to_dict(),
        "disease_check": disease_prediction.to_dict(),
        "alerts": [a.to_dict() for a in alerts],
        "action_card": decision.to_dict(),
    }


@router.post("/advisories/{advisory_id}/confirm-maturity")
def confirm_crop_maturity(
    advisory_id: str,
    payload: MaturityConfirmRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Re-run Figure 3 ready branch after the farmer confirms or denies crop maturity."""
    advisory = db.get(AdvisoryLog, advisory_id)
    if advisory is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Advisory not found.")

    field = _get_owned_field(advisory.field_id, current_user.id, db)
    snapshot = db.get(ForecastSnapshot, advisory.forecast_id) if advisory.forecast_id else None
    if snapshot is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Linked weather snapshot missing.")

    days = parse_open_meteo_daily(snapshot.daily_payload)
    _, alerts, summary = evaluate_weather_alerts(field.crop_type, days)

    photo = db.get(PhotoEntry, advisory.photo_id) if advisory.photo_id else None
    decision = decide_advisory(
        crop_type=field.crop_type,
        crop_stage=advisory.crop_stage_used,  # type: ignore[arg-type]
        stage_confidence=advisory.stage_confidence,
        weather_summary=summary,
        farmer_confirmed_mature=payload.farmer_confirmed_mature,
        lodging_detected=photo.lodging_detected if photo else None,
    )

    advisory.farmer_confirmed_mature = payload.farmer_confirmed_mature
    advisory.action_code = decision.action_code
    advisory.action_en = decision.action_en
    advisory.action_hi = decision.action_hi
    advisory.reason_en = decision.reason_en
    advisory.reason_hi = decision.reason_hi
    advisory.follow_up_en = decision.follow_up_en
    advisory.follow_up_hi = decision.follow_up_hi
    advisory.confidence_level = decision.confidence_level
    db.commit()

    return {
        "advisory_id": advisory.id,
        "farmer_confirmed_mature": payload.farmer_confirmed_mature,
        "weather_updated_at": snapshot.fetched_at.isoformat(),
        "alerts": [a.to_dict() for a in alerts],
        "action_card": decision.to_dict(),
    }


@router.get("/fields/{field_id}/diary")
def get_field_photo_diary(
    field_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return dated photo diary with signed URLs, quality info, predictions, and advice."""
    field = _get_owned_field(field_id, current_user.id, db)
    photos = db.scalars(
        select(PhotoEntry)
        .where(PhotoEntry.field_id == field.id)
        .order_by(desc(PhotoEntry.captured_at))
    ).all()

    storage = build_storage_adapter()
    entries: list[dict] = []
    for photo in photos:
        try:
            url = storage.get_access_url(photo.storage_key)
        except StorageError:
            url = None

        latest_adv = db.scalar(
            select(AdvisoryLog)
            .where(AdvisoryLog.photo_id == photo.id)
            .order_by(desc(AdvisoryLog.created_at))
            .limit(1)
        )
        entries.append(
            {
                "photo_id": photo.id,
                "captured_at": photo.captured_at.isoformat(),
                "photo_url": url,
                "size_bytes": photo.size_bytes,
                "predicted_stage": photo.predicted_stage,
                "stage_confidence": photo.stage_confidence,
                "lodging_detected": photo.lodging_detected,
                "model_version": photo.model_version,
                "blur_score": photo.blur_score,
                "brightness_score": photo.brightness_score,
                "action_code": latest_adv.action_code if latest_adv else None,
                "action_en": latest_adv.action_en if latest_adv else None,
                "action_hi": latest_adv.action_hi if latest_adv else None,
            }
        )
    return entries


@router.get("/fields/{field_id}/advisories")
def list_field_advisories(
    field_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return chronological advisory history (supports offline last-advice caching)."""
    field = _get_owned_field(field_id, current_user.id, db)
    rows = db.scalars(
        select(AdvisoryLog)
        .where(AdvisoryLog.field_id == field.id)
        .order_by(desc(AdvisoryLog.created_at))
    ).all()
    return [
        {
            "advisory_id": row.id,
            "photo_id": row.photo_id,
            "created_at": row.created_at.isoformat(),
            "weather_updated_at": row.weather_updated_at.isoformat() if row.weather_updated_at else None,
            "crop_stage_used": row.crop_stage_used,
            "stage_confidence": row.stage_confidence,
            "farmer_confirmed_mature": row.farmer_confirmed_mature,
            "action_code": row.action_code,
            "action_en": row.action_en,
            "action_hi": row.action_hi,
            "reason_en": row.reason_en,
            "reason_hi": row.reason_hi,
            "follow_up_en": row.follow_up_en,
            "follow_up_hi": row.follow_up_hi,
            "confidence_level": row.confidence_level,
            "weather_summary_code": row.weather_summary_code,
        }
        for row in rows
    ]


@router.get("/fields/{field_id}/alerts")
def list_field_alerts(
    field_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return saved weather alerts for a field plot."""
    field = _get_owned_field(field_id, current_user.id, db)
    rows = db.scalars(
        select(WeatherAlert)
        .where(WeatherAlert.field_id == field.id)
        .order_by(desc(WeatherAlert.target_date))
    ).all()
    return [
        {
            "id": row.id,
            "target_date": row.target_date.isoformat(),
            "alert_code": row.alert_code,
            "severity": row.severity,
            "measured_value": row.measured_value,
            "threshold_value": row.threshold_value,
            "message_en": row.message_en,
            "message_hi": row.message_hi,
        }
        for row in rows
    ]


@router.delete("/photos/{photo_id}")
def delete_single_photo(
    photo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Delete one crop photo from private storage and the diary (Section 10 safeguard)."""
    photo = db.get(PhotoEntry, photo_id)
    if photo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found.")
    _get_owned_field(photo.field_id, current_user.id, db)

    try:
        storage = build_storage_adapter()
        storage.delete_object(photo.storage_key)
    except StorageError:
        pass

    db.delete(photo)
    db.commit()
    return {
        "message_en": "Photo deleted from storage and diary.",
        "message_hi": "फ़ोटो स्टोरेज और डायरी से हटा दी गई है।",
    }
