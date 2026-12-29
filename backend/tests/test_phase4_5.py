"""Phase 4 & 5 tests: plot-wise leakage check, honest untrained predictor, and full advisory API."""

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

TEST_DB = Path(__file__).parent / "test_cropcast_phase5.db"
TEST_UPLOADS = Path(__file__).parent / "test_uploads_phase5"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["STORAGE_BACKEND"] = "local"
os.environ["LOCAL_STORAGE_DIR"] = str(TEST_UPLOADS)
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-32plus-bytes"

from app.config import get_settings  # noqa: E402
from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.routers import advisory as advisory_router  # noqa: E402
from app.services.ml_inference import CropCastPredictor, StagePrediction  # noqa: E402
from app.services.weather import DailyForecast  # noqa: E402


def _make_sharp_png() -> bytes:
    rng = np.random.default_rng(7)
    img = np.full((600, 800, 3), (45, 130, 90), dtype=np.uint8)
    for x in range(0, 800, 14):
        cv2.line(img, (x, 0), (x + 5, 600), (40, 200, 145), 2)
    img = np.clip(img.astype(np.int16) + rng.integers(-30, 31, img.shape), 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


def test_plot_wise_split_has_zero_leakage() -> None:
    ml_dir = str(Path(__file__).resolve().parents[2] / "ml")
    if ml_dir not in sys.path:
        sys.path.insert(0, ml_dir)
    from prepare_splits import plot_wise_split

    rows = []
    for plot_idx in range(10):
        for week in range(4):
            rows.append(
                {
                    "image_path": f"raw/wheat/p{plot_idx}/w{week}.jpg",
                    "crop_type": "wheat",
                    "plot_id": f"plot_{plot_idx}",
                    "stage": ["growing", "growing", "nearly_ready", "ready"][week],
                    "lodging": 0,
                }
            )
    train, val, test = plot_wise_split(rows, val_ratio=0.2, test_ratio=0.2, seed=7)
    train_plots = {r["plot_id"] for r in train}
    val_plots = {r["plot_id"] for r in val}
    test_plots = {r["plot_id"] for r in test}
    assert train_plots.isdisjoint(val_plots)
    assert train_plots.isdisjoint(test_plots)
    assert val_plots.isdisjoint(test_plots)
    assert len(train) + len(val) + len(test) == len(rows)


def test_predictor_reports_untrained_when_no_checkpoint(tmp_path: Path) -> None:
    predictor = CropCastPredictor(checkpoint_path=tmp_path / "missing.pt")
    assert predictor.is_available is False
    pred = predictor.predict_image_bytes(b"unused")
    assert pred.model_status == "not_trained_yet"
    assert pred.predicted_stage is None


def test_full_advisory_pipeline_diary_and_maturity_confirm(monkeypatch) -> None:
    get_settings.cache_clear()
    if TEST_DB.exists():
        TEST_DB.unlink()

    # Stub weather API & ML predictor so tests run 100% offline & deterministically
    def fake_weather(_lat: float, _lon: float, forecast_days: int = 5):
        raw = {
            "daily": {
                "time": ["2026-03-20", "2026-03-21"],
                "temperature_2m_max": [31.0, 29.0],
                "temperature_2m_min": [17.0, 16.0],
                "precipitation_sum": [18.0, 0.0],
                "wind_speed_10m_max": [22.0, 10.0],
                "wind_gusts_10m_max": [30.0, 15.0],
                "weather_code": [63, 1],
            }
        }
        days = [
            DailyForecast(date.fromisoformat("2026-03-20"), 31.0, 17.0, 18.0, 22.0, 30.0, 63),
            DailyForecast(date.fromisoformat("2026-03-21"), 29.0, 16.0, 0.0, 10.0, 15.0, 1),
        ]
        return days, raw, datetime.now(timezone.utc)

    from datetime import date

    class FakePredictor:
        def predict_image_bytes(self, _raw: bytes) -> StagePrediction:
            return StagePrediction(
                model_status="trained",
                model_version="test-v1",
                predicted_stage="ready",
                stage_confidence=0.91,
                lodging_detected=False,
                lodging_confidence=0.08,
                stage_probabilities={"growing": 0.03, "nearly_ready": 0.06, "ready": 0.91},
            )

    monkeypatch.setattr(advisory_router, "fetch_5day_forecast", fake_weather)
    monkeypatch.setattr(advisory_router, "_predictor", FakePredictor())

    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Kisan Demo",
                "email": "kisan@example.com",
                "password": "strongpassword1",
                "preferred_language": "en",
            },
        )
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
        field = client.post(
            "/api/v1/fields",
            headers=headers,
            json={"plot_name": "South Corn", "crop_type": "corn", "latitude": 23.25, "longitude": 77.41},
        ).json()

        sharp_bytes = _make_sharp_png()

        # Without consent -> blocked (403)
        blocked = client.post(
            f"/api/v1/fields/{field['id']}/advisory",
            headers=headers,
            files={"file": ("crop.png", sharp_bytes, "image/png")},
        )
        assert blocked.status_code == 403

        # Grant consent
        client.post(
            "/api/v1/consent",
            headers=headers,
            json={"location_consent": True, "photo_storage_consent": True},
        )

        # Blurry photo -> retake_required
        blurry = cv2.GaussianBlur(cv2.imdecode(np.frombuffer(sharp_bytes, np.uint8), cv2.IMREAD_COLOR), (31, 31), 10)
        ok, blurry_buf = cv2.imencode(".png", blurry)
        assert ok
        retake = client.post(
            f"/api/v1/fields/{field['id']}/advisory",
            headers=headers,
            files={"file": ("blur.png", blurry_buf.tobytes(), "image/png")},
        )
        assert retake.status_code == 200
        assert retake.json()["status"] == "retake_required"

        # Valid sharp photo -> confirm_maturity follow-up first
        adv = client.post(
            f"/api/v1/fields/{field['id']}/advisory",
            headers=headers,
            files={"file": ("crop.png", sharp_bytes, "image/png")},
        )
        assert adv.status_code == 200, adv.text
        body = adv.json()
        assert body["status"] == "ok"
        assert body["action_card"]["action_code"] == "confirm_maturity"
        advisory_id = body["advisory_id"]
        photo_id = body["photo_id"]

        # Farmer confirms mature with rain forecast -> harvest_promptly!
        confirmed = client.post(
            f"/api/v1/advisories/{advisory_id}/confirm-maturity",
            headers=headers,
            json={"farmer_confirmed_mature": True},
        )
        assert confirmed.status_code == 200, confirmed.text
        assert confirmed.json()["action_card"]["action_code"] == "harvest_promptly"

        # Diary, advisories, and alerts endpoints populated
        assert len(client.get(f"/api/v1/fields/{field['id']}/diary", headers=headers).json()) == 1
        assert len(client.get(f"/api/v1/fields/{field['id']}/advisories", headers=headers).json()) == 1
        assert len(client.get(f"/api/v1/fields/{field['id']}/alerts", headers=headers).json()) >= 1

        # Delete single photo safeguard
        del_resp = client.delete(f"/api/v1/photos/{photo_id}", headers=headers)
        assert del_resp.status_code == 200
        assert len(client.get(f"/api/v1/fields/{field['id']}/diary", headers=headers).json()) == 0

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
