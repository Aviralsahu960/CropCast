"""Phase 3 tests: OpenCV quality checks, EN/HI retake guidance, and JPEG compression."""

import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from app.services.image_quality import check_photo_quality, compress_image_to_jpeg


def _encode_png(image_bgr: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", image_bgr)
    assert ok
    return buf.tobytes()


def _make_sharp_crop_like(width: int = 800, height: int = 600) -> np.ndarray:
    """Create a deterministic high-texture sky + crop image simulating standing crop."""
    rng = np.random.default_rng(42)
    img = np.zeros((height, width, 3), dtype=np.uint8)
    horizon = height // 3
    img[:horizon, :] = (205, 165, 115)  # sky tone
    img[horizon:, :] = (40, 135, 95)    # green canopy tone
    # Add sharp vertical stalks and fine grain texture
    for x in range(0, width, 16):
        cv2.line(img, (x, horizon), (x + 4, height), (35, 190, 140), 2)
    noise = rng.integers(-35, 36, size=(height, width, 3), dtype=np.int16)
    return np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)


def test_sharp_photo_passes_quality_check() -> None:
    raw = _encode_png(_make_sharp_crop_like())
    res = check_photo_quality(raw)
    assert res.passed is True
    assert res.issues == []
    assert res.blur_score > 60.0
    assert 45.0 < res.brightness_score < 215.0


def test_blurry_dark_bright_and_blank_photos_are_rejected() -> None:
    sharp = _make_sharp_crop_like()

    # Blurry
    blurry = cv2.GaussianBlur(sharp, (31, 31), 10)
    res_blur = check_photo_quality(_encode_png(blurry))
    assert res_blur.passed is False
    assert "blurry" in res_blur.issues
    assert len(res_blur.guidance_hi) >= 1

    # Too dark
    dark = (sharp.astype(np.float32) * 0.15).astype(np.uint8)
    res_dark = check_photo_quality(_encode_png(dark))
    assert res_dark.passed is False
    assert "too_dark" in res_dark.issues

    # Too bright / washed out
    bright = np.full((600, 800, 3), 245, dtype=np.uint8)
    res_bright = check_photo_quality(_encode_png(bright))
    assert res_bright.passed is False
    assert "too_bright" in res_bright.issues
    assert "low_contrast" in res_bright.issues

    # Low resolution
    tiny = cv2.resize(sharp, (200, 150))
    res_tiny = check_photo_quality(_encode_png(tiny))
    assert res_tiny.passed is False
    assert "low_resolution" in res_tiny.issues


def test_jpeg_compression_resizes_and_shrinks() -> None:
    large = _make_sharp_crop_like(width=2400, height=1800)
    raw_png = _encode_png(large)
    compressed, w, h = compress_image_to_jpeg(raw_png, max_side=1280, jpeg_quality=80)
    assert max(w, h) == 1280
    assert len(compressed) < len(raw_png)


def test_photos_check_api_endpoint() -> None:
    sharp_bytes = _encode_png(_make_sharp_crop_like())
    with TestClient(app) as client:
        ok = client.post(
            "/api/v1/photos/check",
            files={"file": ("crop.png", sharp_bytes, "image/png")},
        )
        assert ok.status_code == 200, ok.text
        assert ok.json()["passed"] is True

        bad = client.post(
            "/api/v1/photos/check",
            files={"file": ("broken.jpg", b"not-an-image", "image/jpeg")},
        )
        assert bad.status_code == 400
