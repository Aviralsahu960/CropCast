"""Tests for v1.1 backend upgrades: email OTP, crop guide, local weather, geocode, and quick scan."""

import os
from datetime import date, datetime, timezone
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

TEST_DB = Path(__file__).parent / "test_cropcast_v2.db"
TEST_UPLOADS = Path(__file__).parent / "test_uploads_v2"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["STORAGE_BACKEND"] = "local"
os.environ["LOCAL_STORAGE_DIR"] = str(TEST_UPLOADS)
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-32plus-bytes"
os.environ["APP_ENV"] = "development"
os.environ["SMTP_HOST"] = ""

from app.config import get_settings  # noqa: E402
from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.routers import advisory as advisory_router  # noqa: E402
from app.routers import weather as weather_router  # noqa: E402
from app.services.ml_inference import CropDiseasePrediction, StagePrediction  # noqa: E402
from app.services.weather import DailyForecast  # noqa: E402


def _sharp_png() -> bytes:
    rng = np.random.default_rng(11)
    img = np.full((600, 800, 3), (45, 130, 90), dtype=np.uint8)
    for x in range(0, 800, 14):
        cv2.line(img, (x, 0), (x + 5, 600), (40, 200, 145), 2)
    img = np.clip(img.astype(np.int16) + rng.integers(-30, 31, img.shape), 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


def test_otp_crop_guide_local_weather_and_quick_scan(monkeypatch) -> None:
    get_settings.cache_clear()
    if TEST_DB.exists():
        TEST_DB.unlink()

    def fake_weather(_lat: float, _lon: float, forecast_days: int = 5):
        raw = {
            "daily": {
                "time": ["2026-03-20", "2026-03-21"],
                "temperature_2m_max": [31.0, 29.0],
                "temperature_2m_min": [17.0, 16.0],
                "precipitation_sum": [12.0, 0.0],
                "wind_speed_10m_max": [18.0, 10.0],
                "wind_gusts_10m_max": [24.0, 14.0],
                "weather_code": [61, 1],
            }
        }
        days = [
            DailyForecast(date(2026, 3, 20), 31.0, 17.0, 12.0, 18.0, 24.0, 61),
            DailyForecast(date(2026, 3, 21), 29.0, 16.0, 0.0, 10.0, 14.0, 1),
        ]
        return days, raw, datetime.now(timezone.utc)

    class FakePred:
        def predict_image_bytes(self, _raw: bytes) -> StagePrediction:
            return StagePrediction(
                model_status="trained",
                model_version="test-v1",
                predicted_stage="nearly_ready",
                stage_confidence=0.89,
                lodging_detected=False,
                lodging_confidence=0.1,
                stage_probabilities={"growing": 0.05, "nearly_ready": 0.89, "ready": 0.06},
            )

    class FakeDiseasePred:
        def predict_image_bytes(self, _raw: bytes) -> CropDiseasePrediction:
            return CropDiseasePrediction(
                model_status="not_trained_yet",
                model_version="untrained",
                class_key=None,
                detected_crop=None,
                confidence=None,
                healthy=None,
                label_en=None,
                label_hi=None,
                advice_en=None,
                advice_hi=None,
                top_predictions=[],
            )

    monkeypatch.setattr(weather_router, "fetch_5day_forecast", fake_weather)
    monkeypatch.setattr(weather_router, "reverse_geocode_label", lambda _a, _b: "Sehore, Madhya Pradesh")
    monkeypatch.setattr(advisory_router, "fetch_5day_forecast", fake_weather)
    monkeypatch.setattr(advisory_router, "reverse_geocode_label", lambda _a, _b: "Sehore, Madhya Pradesh")
    monkeypatch.setattr(advisory_router, "_predictor", FakePred())
    monkeypatch.setattr(advisory_router, "_disease_predictor", FakeDiseasePred())

    with TestClient(app) as client:
        # 1. Register with email -> receives OTP metadata
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Ramesh Patel",
                "email": "ramesh@example.com",
                "password": "password123",
                "preferred_language": "hi",
            },
        )
        assert reg.status_code == 201, reg.text
        reg_data = reg.json()
        assert reg_data["requires_verification"] is True
        assert reg_data["otp_delivery"] == "dev_console"
        code = reg_data["dev_otp_preview"]
        assert code and len(code) == 6
        headers = {"Authorization": f"Bearer {reg_data['access_token']}"}

        # Wrong OTP fails
        bad = client.post("/api/v1/auth/verify-otp", headers=headers, json={"code": "000000"})
        assert bad.status_code == 400

        # Valid OTP verifies account
        ok = client.post("/api/v1/auth/verify-otp", headers=headers, json={"code": code})
        assert ok.status_code == 200
        assert ok.json()["is_verified"] is True

        # 2. Crop guide endpoint
        guide = client.get("/api/v1/rules/crop-guide")
        assert guide.status_code == 200
        crop_ids = [c["id"] for c in guide.json()["crops"]]
        assert crop_ids == ["wheat", "corn", "pulses"]

        # 3. Local weather endpoint for Home screen
        w = client.get("/api/v1/weather/local?lat=23.20&lon=77.08&crop=wheat")
        assert w.status_code == 200
        assert w.json()["location_label"] == "Sehore, Madhya Pradesh"
        assert len(w.json()["alerts"]) >= 1

        # 4. Consent + Quick Scan (photo + GPS -> auto field & advice)
        client.post(
            "/api/v1/consent",
            headers=headers,
            json={"location_consent": True, "photo_storage_consent": True},
        )
        # 4b. Sharp high-contrast non-crop photo (e.g. laptop keyboard/screen) is rejected with no_crop_found
        rng = np.random.default_rng(7)
        laptop = np.full((600, 800, 3), (45, 45, 50), dtype=np.uint8)
        cv2.rectangle(laptop, (80, 40), (720, 340), (215, 215, 220), -1)  # bright gray screen
        for y in range(380, 560, 40):
            for x in range(80, 720, 44):
                cv2.rectangle(laptop, (x, y), (x + 32, y + 26), (160, 160, 170), -1)
        laptop = np.clip(laptop.astype(np.int16) + rng.integers(-12, 13, laptop.shape), 0, 255).astype(np.uint8)
        ok_lap, lap_buf = cv2.imencode(".png", laptop)
        assert ok_lap
        lap_scan = client.post(
            "/api/v1/advisory/quick-scan",
            headers=headers,
            data={"latitude": "23.20", "longitude": "77.08"},
            files={"file": ("laptop.png", lap_buf.tobytes(), "image/png")},
        )
        assert lap_scan.status_code == 200, lap_scan.text
        lap_body = lap_scan.json()
        assert lap_body["status"] == "retake_required"
        assert lap_body["quality"]["issues"] == ["no_crop_found"]
        assert "No crop or field found" in lap_body["quality"]["guidance_en"][0]
        assert client.get("/api/v1/fields", headers=headers).json() == []

        scan = client.post(
            "/api/v1/advisory/quick-scan",
            headers=headers,
            data={"latitude": "23.20", "longitude": "77.08"},
            files={"file": ("field.png", _sharp_png(), "image/png")},
        )
        assert scan.status_code == 200, scan.text
        body = scan.json()
        assert body["status"] == "ok"
        assert body["location_label"] == "Sehore, Madhya Pradesh"
        assert body["crop_detection_status"] == "needs_confirmation"
        assert body["action_card"]["action_code"] == "wait_check_drainage"

    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()
    if TEST_UPLOADS.exists():
        for child in sorted(TEST_UPLOADS.rglob("*"), reverse=True):
            if child.is_dir():
                child.rmdir()
            else:
                child.unlink()
        TEST_UPLOADS.rmdir()
