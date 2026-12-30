"""Pydantic v2 request and response schemas for CropCast Phase 1 APIs."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

LanguageCode = Literal["en", "hi"]
IrrigationType = Literal["rainfed", "canal", "borewell", "drip", "sprinkler", "other"]


class MessageResponse(BaseModel):
    message_en: str
    message_hi: str


# --- Auth & User ---


class UserRegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=24)
    password: str = Field(min_length=6, max_length=128)
    preferred_language: LanguageCode = "en"

    @model_validator(mode="after")
    def require_email_or_phone(self):
        if not self.email and not self.phone:
            raise ValueError("Provide either an email address or a phone number.")
        return self


class UserLoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=255, description="Email or phone number")
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: str | None
    phone: str | None
    preferred_language: str
    is_verified: bool = False
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    requires_verification: bool = False
    otp_delivery: str = "none"
    dev_otp_preview: str | None = None


class VerifyOtpRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6, description="6-digit email verification code")


class OtpDispatchResponse(BaseModel):
    otp_delivery: str
    message_en: str
    message_hi: str
    dev_otp_preview: str | None = None


# --- Consent ---


class ConsentUpdateRequest(BaseModel):
    location_consent: bool
    photo_storage_consent: bool
    policy_version: str = Field(default="v1.0", max_length=20)


class ConsentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    location_consent: bool
    photo_storage_consent: bool
    policy_version: str
    consented_at: datetime


# --- Field Profiles ---


class FieldProfileCreate(BaseModel):
    plot_name: str = Field(min_length=1, max_length=120)
    crop_type: str = Field(min_length=1, max_length=60, description="e.g. wheat, corn, pulses, or custom")
    variety: str | None = Field(default=None, max_length=120)
    sowing_date: date | None = None
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    location_label: str | None = Field(default=None, max_length=160)
    irrigation_type: IrrigationType = "rainfed"
    area_acres: float | None = Field(default=None, gt=0, le=10000)
    notes: str | None = Field(default=None, max_length=1000)


class FieldProfileUpdate(BaseModel):
    plot_name: str | None = Field(default=None, min_length=1, max_length=120)
    crop_type: str | None = Field(default=None, min_length=1, max_length=60)
    variety: str | None = Field(default=None, max_length=120)
    sowing_date: date | None = None
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    location_label: str | None = Field(default=None, max_length=160)
    irrigation_type: IrrigationType | None = None
    area_acres: float | None = Field(default=None, gt=0, le=10000)
    notes: str | None = Field(default=None, max_length=1000)


class FieldProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    plot_name: str
    crop_type: str
    variety: str | None
    sowing_date: date | None
    latitude: float
    longitude: float
    location_label: str | None
    irrigation_type: str
    area_acres: float | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
