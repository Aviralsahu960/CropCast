"""Free reverse geocoding helper using OpenStreetMap Nominatim (safe fallback)."""

import httpx


def reverse_geocode_label(latitude: float, longitude: float) -> str:
    """Resolve GPS coordinates to a friendly village/city/district label."""
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {
        "format": "jsonv2",
        "lat": round(latitude, 5),
        "lon": round(longitude, 5),
        "zoom": 11,
        "addressdetails": 1,
    }
    headers = {"User-Agent": "CropCast-Student-Prototype/1.1 (VIT Bhopal)"}
    try:
        resp = httpx.get(url, params=params, headers=headers, timeout=5.0)
        if resp.status_code != 200:
            return f"{latitude:.4f}, {longitude:.4f}"
        addr = resp.json().get("address", {})
        parts = [
            addr.get("village")
            or addr.get("town")
            or addr.get("city")
            or addr.get("suburb")
            or addr.get("county"),
            addr.get("state_district") or addr.get("state"),
        ]
        cleaned = [p for p in parts if p]
        if cleaned:
            return ", ".join(dict.fromkeys(cleaned))
    except Exception:
        pass
    return f"{latitude:.4f}, {longitude:.4f}"
