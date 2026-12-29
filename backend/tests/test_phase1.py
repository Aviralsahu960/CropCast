"""Phase 1 smoke tests: health, auth, consent, field CRUD, crop rules, and storage adapter."""

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

# Force isolated SQLite DB & local temp storage before importing the app
TEST_DB = Path(__file__).parent / "test_cropcast_phase1.db"
TEST_UPLOADS = Path(__file__).parent / "test_uploads"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["STORAGE_BACKEND"] = "local"
os.environ["LOCAL_STORAGE_DIR"] = str(TEST_UPLOADS)
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-32plus-bytes"

from app.config import get_settings  # noqa: E402
from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.storage import LocalStorageAdapter  # noqa: E402


def _reset_test_state() -> None:
    get_settings.cache_clear()
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


def test_phase1_end_to_end() -> None:
    _reset_test_state()

    with TestClient(app) as client:
        # 1. Health endpoints
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["supported_default_crops"] == ["wheat", "corn", "pulses"]

        r = client.get("/health/db")
        assert r.status_code == 200
        assert r.json()["database"] == "reachable"

        # 2. Register & login
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Aviral Tester",
                "phone": "+919876543210",
                "password": "securepassword123",
                "preferred_language": "hi",
            },
        )
        assert reg.status_code == 201, reg.text
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        dup = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Duplicate",
                "phone": "+919876543210",
                "password": "securepassword123",
            },
        )
        assert dup.status_code == 409

        login = client.post(
            "/api/v1/auth/login",
            json={"identifier": "+919876543210", "password": "securepassword123"},
        )
        assert login.status_code == 200

        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["preferred_language"] == "hi"

        # 3. Consent recording
        consent = client.post(
            "/api/v1/consent",
            headers=headers,
            json={"location_consent": True, "photo_storage_consent": True},
        )
        assert consent.status_code == 201
        latest = client.get("/api/v1/consent", headers=headers)
        assert latest.status_code == 200
        assert latest.json()["photo_storage_consent"] is True

        # 4. Field profile CRUD across wheat, corn, pulses
        created = client.post(
            "/api/v1/fields",
            headers=headers,
            json={
                "plot_name": "North Plot",
                "crop_type": "Wheat",
                "variety": "HD-2967",
                "sowing_date": "2026-11-10",
                "latitude": 23.2599,
                "longitude": 77.4126,
                "location_label": "Bhopal, MP",
                "irrigation_type": "canal",
                "area_acres": 2.5,
            },
        )
        assert created.status_code == 201, created.text
        field = created.json()
        assert field["crop_type"] == "wheat"
        field_id = field["id"]

        listed = client.get("/api/v1/fields", headers=headers)
        assert listed.status_code == 200
        assert len(listed.json()) == 1

        updated = client.patch(
            f"/api/v1/fields/{field_id}",
            headers=headers,
            json={"crop_type": "pulses", "variety": "JG-11"},
        )
        assert updated.status_code == 200
        assert updated.json()["crop_type"] == "pulses"

        # 5. Delete account safeguard (cascades fields & consents)
        deleted = client.delete("/api/v1/auth/me", headers=headers)
        assert deleted.status_code == 200
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401

    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


def test_crop_rules_seed_contains_required_crops() -> None:
    rules_path = get_settings().crop_rules_path
    data = json.loads(rules_path.read_text(encoding="utf-8"))
    assert data["metadata"]["reviewed_by_expert"] is False
    for crop in ("wheat", "corn", "pulses", "default"):
        assert crop in data["crops"]
        thresholds = data["crops"][crop]["thresholds"]
        assert thresholds["rain_mm_warning"] < thresholds["rain_mm_critical"]
        assert thresholds["wind_kmh_warning"] < thresholds["wind_kmh_critical"]


def test_local_storage_adapter_roundtrip() -> None:
    adapter = LocalStorageAdapter(TEST_UPLOADS)
    key = adapter.upload_bytes("field-1/sample.jpg", b"fake-jpeg-bytes")
    assert key == "field-1/sample.jpg"
    assert adapter.get_access_url(key) == "local://field-1/sample.jpg"
    adapter.delete_object(key)
    assert not (TEST_UPLOADS / "field-1" / "sample.jpg").exists()
    if TEST_UPLOADS.exists():
        for child in sorted(TEST_UPLOADS.rglob("*"), reverse=True):
            if child.is_dir():
                child.rmdir()
        TEST_UPLOADS.rmdir()
