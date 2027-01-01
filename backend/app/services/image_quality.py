"""OpenCV photo quality verification and JPEG compression safeguards (Phase 3).

Rejects blurry, dark, overexposed, blank/low-contrast, or tiny images before ML runs,
returning actionable retake guidance in English and Hindi (proposal Figure 1 & Section 10).
"""

from dataclasses import dataclass, field

import cv2
import numpy as np

# Starting prototype thresholds (tune during Phase 7 field trials).
MIN_SHORT_SIDE_PX = 320
MIN_BLUR_VARIANCE = 60.0
MIN_BRIGHTNESS = 45.0
MAX_BRIGHTNESS = 215.0
MIN_CONTRAST_STD = 18.0
MAX_ASPECT_RATIO = 2.5

_ISSUE_GUIDANCE: dict[str, tuple[str, str]] = {
    "no_crop_found": (
        "No crop or field found. Please point your camera clearly at a standing crop (wheat, corn, or pulses) and take the photo again.",
        "कोई फसल या खेत नहीं मिला। कृपया कैमरे को खड़ी फसल (गेहूं, मक्का या दलहन) की ओर रखकर दोबारा साफ़ फ़ोटो लें।",
    ),
    "low_resolution": (
        "Image resolution is too low. Move slightly closer and retake in normal camera mode.",
        "फ़ोटो का रिज़ॉल्यूशन बहुत कम है। सामान्य कैमरा मोड में थोड़ा पास से दोबारा फ़ोटो लें।",
    ),
    "blurry": (
        "Photo looks blurry. Hold the phone steady, tap the crop to focus, and retake.",
        "फ़ोटो धुंधली लग रही है। फ़ोन को स्थिर रखें, फसल पर फ़ोकस करें और दोबारा फ़ोटो लें।",
    ),
    "too_dark": (
        "Photo is too dark. Take the picture in daylight facing away from deep shadows.",
        "फ़ोटो बहुत अंधेरी है। दिन की रोशनी में साफ़ जगह से दोबारा फ़ोटो लें।",
    ),
    "too_bright": (
        "Photo is overexposed. Avoid pointing the camera directly into the sun or bright glare.",
        "फ़ोटो में रोशनी बहुत अधिक है। कैमरे को सीधे सूरज या तेज़ चमक की ओर न रखें।",
    ),
    "low_contrast": (
        "Crop details are unclear (blank or covered lens). Clean the lens and frame the standing crop.",
        "फसल साफ नहीं दिख रही है। कैमरा लेंस साफ करें और खड़ी फसल को फ़्रेम में रखें।",
    ),
    "extreme_aspect": (
        "Photo framing is too narrow. Retake in standard 4:3 or portrait/landscape view.",
        "फ़ोटो का आकार बहुत पतला है। सामान्य 4:3 मोड में दोबारा फ़ोटो लें।",
    ),
}


class ImageDecodeError(ValueError):
    """Raised when uploaded bytes cannot be decoded as a valid image."""


@dataclass(frozen=True)
class PhotoQualityResult:
    passed: bool
    width: int
    height: int
    blur_score: float
    brightness_score: float
    contrast_score: float
    issues: list[str] = field(default_factory=list)
    guidance_en: list[str] = field(default_factory=list)
    guidance_hi: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "width": self.width,
            "height": self.height,
            "blur_score": round(self.blur_score, 2),
            "brightness_score": round(self.brightness_score, 2),
            "contrast_score": round(self.contrast_score, 2),
            "issues": self.issues,
            "guidance_en": self.guidance_en,
            "guidance_hi": self.guidance_hi,
        }


def decode_image_bytes(raw_bytes: bytes) -> np.ndarray:
    """Safely decode raw uploaded bytes into an OpenCV BGR numpy array."""
    if not raw_bytes:
        raise ImageDecodeError("Uploaded file is empty.")
    buffer = np.frombuffer(raw_bytes, dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        raise ImageDecodeError("File is not a valid image (supported: JPEG, PNG, WebP).")
    return image


def compute_crop_presence_ratio(raw_bytes: bytes) -> float:
    """Estimate fraction of pixels with natural crop/foliage/golden-grain colors (HSV)."""
    image = decode_image_bytes(raw_bytes)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    # Green leaves, yellow-green canopy, golden ripening wheat/corn, warm ochre pods
    # (S >= 55 avoids dark gray sensor noise on indoor walls/laptops/keyboards)
    mask = (h >= 14) & (h <= 92) & (s >= 55) & (v >= 35)
    return float(np.mean(mask))


def check_photo_quality(
    raw_bytes: bytes,
    *,
    min_short_side: int = MIN_SHORT_SIDE_PX,
    min_blur_variance: float = MIN_BLUR_VARIANCE,
    min_brightness: float = MIN_BRIGHTNESS,
    max_brightness: float = MAX_BRIGHTNESS,
    min_contrast_std: float = MIN_CONTRAST_STD,
    max_aspect_ratio: float = MAX_ASPECT_RATIO,
) -> PhotoQualityResult:
    """Run OpenCV quality checks on a crop photo and return EN/HI retake instructions."""
    image = decode_image_bytes(raw_bytes)
    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness_score = float(gray.mean())
    contrast_score = float(gray.std())

    issues: list[str] = []
    short_side = min(width, height)
    long_side = max(width, height)

    if short_side < min_short_side:
        issues.append("low_resolution")
    if long_side / max(short_side, 1) > max_aspect_ratio:
        issues.append("extreme_aspect")
    if contrast_score < min_contrast_std:
        issues.append("low_contrast")
    if brightness_score < min_brightness:
        issues.append("too_dark")
    elif brightness_score > max_brightness:
        issues.append("too_bright")
    if blur_score < min_blur_variance and contrast_score >= 2.0:
        issues.append("blurry")

    guidance_en = [_ISSUE_GUIDANCE[code][0] for code in issues]
    guidance_hi = [_ISSUE_GUIDANCE[code][1] for code in issues]

    return PhotoQualityResult(
        passed=len(issues) == 0,
        width=width,
        height=height,
        blur_score=blur_score,
        brightness_score=brightness_score,
        contrast_score=contrast_score,
        issues=issues,
        guidance_en=guidance_en,
        guidance_hi=guidance_hi,
    )


def compress_image_to_jpeg(
    raw_bytes: bytes,
    *,
    max_side: int = 1280,
    jpeg_quality: int = 80,
) -> tuple[bytes, int, int]:
    """Resize down to `max_side` (preserving aspect ratio) and re-encode as compact JPEG."""
    image = decode_image_bytes(raw_bytes)
    height, width = image.shape[:2]
    longest = max(width, height)

    if longest > max_side:
        scale = max_side / float(longest)
        new_w = max(1, int(round(width * scale)))
        new_h = max(1, int(round(height * scale)))
        image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
        height, width = image.shape[:2]

    ok, encoded = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), int(jpeg_quality)])
    if not ok:
        raise ImageDecodeError("Failed to encode compressed JPEG image.")
    return encoded.tobytes(), width, height
