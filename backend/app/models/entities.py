"""CropCast relational schema.

Designed for Supabase PostgreSQL and compatible with SQLite for offline tests.
Matches the CropCast proposal modules: Field profile, Photo check, Action card,
Alerts & dated photo diary, and Privacy consent/deletion safeguards.
"""

from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Registered farmer or tester account."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(24), unique=True, index=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(5), default="en", nullable=False)  # "en" or "hi"
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )

    consents: Mapped[list["ConsentRecord"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    fields: Mapped[list["FieldProfile"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class ConsentRecord(Base):
    """Tracks explicit consent for location and photo processing (proposal Section 10)."""

    __tablename__ = "consent_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    location_consent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    photo_storage_consent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    policy_version: Mapped[str] = mapped_column(String(20), default="v1.0", nullable=False)
    consented_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    user: Mapped["User"] = relationship(back_populates="consents")


class FieldProfile(Base):
    """Crop plot profile (crop, variety, sowing date, location, irrigation)."""

    __tablename__ = "field_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    plot_name: Mapped[str] = mapped_column(String(120), nullable=False)
    crop_type: Mapped[str] = mapped_column(String(60), index=True, nullable=False)  # wheat, corn, pulses, or custom
    variety: Mapped[str | None] = mapped_column(String(120), nullable=True)
    sowing_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    location_label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    irrigation_type: Mapped[str] = mapped_column(String(40), default="rainfed", nullable=False)
    area_acres: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="fields")
    photos: Mapped[list["PhotoEntry"]] = relationship(
        back_populates="field", cascade="all, delete-orphan"
    )
    forecasts: Mapped[list["ForecastSnapshot"]] = relationship(
        back_populates="field", cascade="all, delete-orphan"
    )
    alerts: Mapped[list["WeatherAlert"]] = relationship(
        back_populates="field", cascade="all, delete-orphan"
    )
    advisories: Mapped[list["AdvisoryLog"]] = relationship(
        back_populates="field", cascade="all, delete-orphan"
    )


class EmailOtp(Base):
    """Hashed 6-digit OTP codes for account email verification."""

    __tablename__ = "email_otps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    code_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class PhotoEntry(Base):
    """Standing-crop photo entry for the dated diary, quality check, and ML inference."""

    __tablename__ = "photo_entries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    field_id: Mapped[str] = mapped_column(
        ForeignKey("field_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    storage_backend: Mapped[str] = mapped_column(String(24), nullable=False)  # "local" or "supabase"
    storage_key: Mapped[str] = mapped_column(String(512), unique=True, nullable=False)
    content_type: Mapped[str] = mapped_column(String(64), default="image/jpeg", nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    # OpenCV quality check outputs (populated in Phase 3)
    quality_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    blur_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    brightness_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    quality_issues: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    # EfficientNet predictions (populated in Phase 4/5)
    predicted_stage: Mapped[str | None] = mapped_column(String(32), nullable=True)  # growing, nearly_ready, ready
    stage_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    lodging_detected: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    lodging_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Optional field-trial ground truth for dataset collection & evaluation
    expert_verified_stage: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    field: Mapped["FieldProfile"] = relationship(back_populates="photos")
    advisories: Mapped[list["AdvisoryLog"]] = relationship(back_populates="photo")


class ForecastSnapshot(Base):
    """Cached 5-day Open-Meteo forecast for a field plot."""

    __tablename__ = "forecast_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    field_id: Mapped[str] = mapped_column(
        ForeignKey("field_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    provider: Mapped[str] = mapped_column(String(40), default="open-meteo", nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    forecast_days: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    daily_payload: Mapped[dict] = mapped_column(JSON, nullable=False)

    field: Mapped["FieldProfile"] = relationship(back_populates="forecasts")
    alerts: Mapped[list["WeatherAlert"]] = relationship(
        back_populates="forecast", cascade="all, delete-orphan"
    )
    advisories: Mapped[list["AdvisoryLog"]] = relationship(back_populates="forecast")


class WeatherAlert(Base):
    """Alert generated whenever a 5-day forecast crosses a per-crop rule threshold (O2)."""

    __tablename__ = "weather_alerts"
    __table_args__ = (
        UniqueConstraint("forecast_id", "alert_code", "target_date", name="uq_forecast_alert_day"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    field_id: Mapped[str] = mapped_column(
        ForeignKey("field_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    forecast_id: Mapped[str] = mapped_column(
        ForeignKey("forecast_snapshots.id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_date: Mapped[date] = mapped_column(Date, nullable=False)
    alert_code: Mapped[str] = mapped_column(String(48), nullable=False)  # heavy_rain, strong_wind, hail_risk, storm, etc.
    severity: Mapped[str] = mapped_column(String(20), nullable=False)  # info, warning, critical
    measured_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    threshold_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    message_en: Mapped[str] = mapped_column(Text, nullable=False)
    message_hi: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    field: Mapped["FieldProfile"] = relationship(back_populates="alerts")
    forecast: Mapped["ForecastSnapshot"] = relationship(back_populates="alerts")


class AdvisoryLog(Base):
    """Explained action card returned to the farmer (proposal Section 5 & Figure 3)."""

    __tablename__ = "advisory_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    field_id: Mapped[str] = mapped_column(
        ForeignKey("field_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    photo_id: Mapped[str | None] = mapped_column(
        ForeignKey("photo_entries.id", ondelete="SET NULL"), index=True, nullable=True
    )
    forecast_id: Mapped[str | None] = mapped_column(
        ForeignKey("forecast_snapshots.id", ondelete="SET NULL"), index=True, nullable=True
    )

    # Decision inputs & farmer follow-up
    crop_stage_used: Mapped[str | None] = mapped_column(String(32), nullable=True)
    stage_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    farmer_confirmed_mature: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    weather_summary_code: Mapped[str] = mapped_column(String(48), nullable=False)

    # Action card outputs (bilingual EN/HI)
    action_code: Mapped[str] = mapped_column(String(48), nullable=False)
    action_en: Mapped[str] = mapped_column(String(200), nullable=False)
    action_hi: Mapped[str] = mapped_column(String(200), nullable=False)
    reason_en: Mapped[str] = mapped_column(Text, nullable=False)
    reason_hi: Mapped[str] = mapped_column(Text, nullable=False)
    follow_up_en: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_hi: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_level: Mapped[str] = mapped_column(String(20), nullable=False)  # low, medium, high
    rule_version: Mapped[str] = mapped_column(String(32), default="rules-v1.0", nullable=False)
    weather_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    field: Mapped["FieldProfile"] = relationship(back_populates="advisories")
    photo: Mapped["PhotoEntry | None"] = relationship(back_populates="advisories")
    forecast: Mapped["ForecastSnapshot | None"] = relationship(back_populates="advisories")
