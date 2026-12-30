"""Weather forecast, per-crop alerts, and decision-engine simulation routes (Phase 2)."""

from datetime import date

import json

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.entities import FieldProfile, ForecastSnapshot, User, WeatherAlert
from app.services.decision_engine import CropStage, decide_advisory
from app.services.geocoding import reverse_geocode_label
from app.services.rules import load_rules_config
from app.services.security import get_current_user
from app.services.weather import (
    DailyForecast,
    WeatherServiceError,
    evaluate_weather_alerts,
    fetch_5day_forecast,
)

router = APIRouter(tags=["Weather & Rules"])


class ForecastDayInput(BaseModel):
    date: date
    temp_max_c: float | None = None
    temp_min_c: float | None = None
    precipitation_mm: float = Field(default=0.0, ge=0.0)
    wind_speed_max_kmh: float = Field(default=0.0, ge=0.0)
    wind_gusts_max_kmh: float = Field(default=0.0, ge=0.0)
    weather_code: int | None = None


class AdviceSimulationRequest(BaseModel):
    crop_type: str = Field(default="wheat", min_length=1, max_length=60)
    crop_stage: CropStage | None = "ready"
    stage_confidence: float | None = Field(default=0.88, ge=0.0, le=1.0)
    farmer_confirmed_mature: bool | None = None
    lodging_detected: bool | None = False
    daily_forecast: list[ForecastDayInput] = Field(min_length=1, max_length=10)


@router.get("/rules/crops")
def list_crop_rules() -> dict:
    """Expose starting crop threshold rules and expert-review metadata."""
    return load_rules_config()


@router.get("/rules/crop-guide")
def get_crop_guide() -> dict:
    """Return bilingual (EN/HI) educational crop guide for wheat, corn, and pulses."""
    path = get_settings().crop_guide_path
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/geocode/reverse")
def reverse_geocode(
    lat: float = Query(ge=-90.0, le=90.0),
    lon: float = Query(ge=-180.0, le=180.0),
) -> dict:
    """Convert GPS coordinates into a human-friendly village/district name."""
    return {
        "latitude": round(lat, 5),
        "longitude": round(lon, 5),
        "location_label": reverse_geocode_label(lat, lon),
    }


@router.get("/weather/local")
def get_local_weather_for_home(
    lat: float = Query(ge=-90.0, le=90.0),
    lon: float = Query(ge=-180.0, le=180.0),
    crop: str = Query(default="wheat", min_length=1, max_length=60),
) -> dict:
    """Return live 5-day Open-Meteo weather, alerts, and location label for Home screen."""
    try:
        days, _raw_payload, fetched_at = fetch_5day_forecast(lat, lon, forecast_days=5)
    except WeatherServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    matched_crop, alerts, summary = evaluate_weather_alerts(crop, days)
    return {
        "latitude": round(lat, 5),
        "longitude": round(lon, 5),
        "location_label": reverse_geocode_label(lat, lon),
        "crop_type": crop.strip().lower(),
        "matched_rule_crop": matched_crop,
        "fetched_at": fetched_at.isoformat(),
        "weather_summary_code": summary.summary_code,
        "daily": [d.to_dict() for d in days],
        "alerts": [a.to_dict() for a in alerts],
    }


@router.get("/fields/{field_id}/weather")
def get_field_weather_and_alerts(
    field_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Fetch 5-day Open-Meteo forecast for a field, persist snapshot & alerts (O2)."""
    field = db.get(FieldProfile, field_id)
    if field is None or field.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field profile not found.")

    try:
        days, raw_payload, fetched_at = fetch_5day_forecast(field.latitude, field.longitude, forecast_days=5)
    except WeatherServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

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
    db.commit()

    return {
        "field_id": field.id,
        "crop_type": field.crop_type,
        "matched_rule_crop": matched_crop,
        "fetched_at": fetched_at.isoformat(),
        "weather_summary_code": summary.summary_code,
        "daily": [d.to_dict() for d in days],
        "alerts": [a.to_dict() for a in alerts],
    }


@router.post("/advice/simulate")
def simulate_advisory(payload: AdviceSimulationRequest) -> dict:
    """Test the deterministic Figure 3 decision engine offline (for expert comparison O3)."""
    days = [
        DailyForecast(
            target_date=d.date,
            temp_max_c=d.temp_max_c,
            temp_min_c=d.temp_min_c,
            precipitation_mm=d.precipitation_mm,
            wind_speed_max_kmh=d.wind_speed_max_kmh,
            wind_gusts_max_kmh=d.wind_gusts_max_kmh,
            weather_code=d.weather_code,
        )
        for d in payload.daily_forecast
    ]
    matched_crop, alerts, summary = evaluate_weather_alerts(payload.crop_type, days)
    decision = decide_advisory(
        crop_type=payload.crop_type,
        crop_stage=payload.crop_stage,
        stage_confidence=payload.stage_confidence,
        weather_summary=summary,
        farmer_confirmed_mature=payload.farmer_confirmed_mature,
        lodging_detected=payload.lodging_detected,
    )
    return {
        "matched_rule_crop": matched_crop,
        "alerts": [a.to_dict() for a in alerts],
        "decision": decision.to_dict(),
    }
