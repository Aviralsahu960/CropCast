"""Open-Meteo 5-day weather forecast client and deterministic alert scorer (O2)."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any

import httpx

from app.config import get_settings
from app.services.rules import resolve_crop_rule


class WeatherServiceError(RuntimeError):
    """Raised when the weather provider cannot be reached or returns invalid data."""


@dataclass(frozen=True)
class DailyForecast:
    target_date: date
    temp_max_c: float | None
    temp_min_c: float | None
    precipitation_mm: float
    wind_speed_max_kmh: float
    wind_gusts_max_kmh: float
    weather_code: int | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "date": self.target_date.isoformat(),
            "temp_max_c": self.temp_max_c,
            "temp_min_c": self.temp_min_c,
            "precipitation_mm": self.precipitation_mm,
            "wind_speed_max_kmh": self.wind_speed_max_kmh,
            "wind_gusts_max_kmh": self.wind_gusts_max_kmh,
            "weather_code": self.weather_code,
        }


@dataclass(frozen=True)
class EvaluatedAlert:
    target_date: date
    alert_code: str
    severity: str  # "info", "warning", "critical"
    measured_value: float | None
    threshold_value: float | None
    message_en: str
    message_hi: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_date": self.target_date.isoformat(),
            "alert_code": self.alert_code,
            "severity": self.severity,
            "measured_value": self.measured_value,
            "threshold_value": self.threshold_value,
            "message_en": self.message_en,
            "message_hi": self.message_hi,
        }


@dataclass(frozen=True)
class WeatherRiskSummary:
    has_storm: bool
    has_hail: bool
    has_rain: bool
    has_strong_wind: bool
    has_heat: bool
    summary_code: str
    trigger_date: str | None


def parse_open_meteo_daily(payload: dict[str, Any]) -> list[DailyForecast]:
    """Parse an Open-Meteo JSON response into typed daily forecast records."""
    daily = payload.get("daily")
    if not isinstance(daily, dict) or not daily.get("time"):
        raise WeatherServiceError("Weather response is missing daily forecast entries.")

    dates = daily["time"]
    temp_max = daily.get("temperature_2m_max", [])
    temp_min = daily.get("temperature_2m_min", [])
    precip = daily.get("precipitation_sum", [])
    wind_max = daily.get("wind_speed_10m_max", [])
    gusts_max = daily.get("wind_gusts_10m_max", [])
    wmo_codes = daily.get("weather_code", [])

    def _at(seq: list, idx: int, default: Any = None) -> Any:
        if idx < len(seq) and seq[idx] is not None:
            return seq[idx]
        return default

    days: list[DailyForecast] = []
    for idx, iso_day in enumerate(dates):
        days.append(
            DailyForecast(
                target_date=date.fromisoformat(iso_day),
                temp_max_c=float(_at(temp_max, idx)) if _at(temp_max, idx) is not None else None,
                temp_min_c=float(_at(temp_min, idx)) if _at(temp_min, idx) is not None else None,
                precipitation_mm=float(_at(precip, idx, 0.0)),
                wind_speed_max_kmh=float(_at(wind_max, idx, 0.0)),
                wind_gusts_max_kmh=float(_at(gusts_max, idx, 0.0)),
                weather_code=int(_at(wmo_codes, idx)) if _at(wmo_codes, idx) is not None else None,
            )
        )
    return days


def fetch_5day_forecast(latitude: float, longitude: float, forecast_days: int = 5) -> tuple[list[DailyForecast], dict[str, Any], datetime]:
    """Fetch a 5-day local forecast from Open-Meteo (free, no API key required)."""
    settings = get_settings()
    params = {
        "latitude": round(latitude, 5),
        "longitude": round(longitude, 5),
        "daily": ",".join(
            [
                "weather_code",
                "temperature_2m_max",
                "temperature_2m_min",
                "precipitation_sum",
                "wind_speed_10m_max",
                "wind_gusts_10m_max",
            ]
        ),
        "forecast_days": forecast_days,
        "timezone": "auto",
    }

    try:
        response = httpx.get(settings.open_meteo_base_url, params=params, timeout=15.0)
        response.raise_for_status()
        raw_payload = response.json()
    except httpx.HTTPError as exc:
        raise WeatherServiceError(f"Failed to fetch Open-Meteo forecast: {exc}") from exc
    except ValueError as exc:
        raise WeatherServiceError(f"Invalid JSON from Open-Meteo: {exc}") from exc

    days = parse_open_meteo_daily(raw_payload)
    fetched_at = datetime.now(timezone.utc)
    return days, raw_payload, fetched_at


def evaluate_weather_alerts(crop_type: str, days: list[DailyForecast]) -> tuple[str, list[EvaluatedAlert], WeatherRiskSummary]:
    """Check every forecast day against per-crop thresholds and emit alerts for all crossings."""
    matched_crop_key, rule = resolve_crop_rule(crop_type)
    th = rule["thresholds"]
    crop_en = rule["display_name_en"]
    crop_hi = rule["display_name_hi"]

    rain_warn = float(th["rain_mm_warning"])
    rain_crit = float(th["rain_mm_critical"])
    wind_warn = float(th["wind_kmh_warning"])
    wind_crit = float(th["wind_kmh_critical"])
    storm_gust = float(th["storm_gust_kmh"])
    heat_warn = float(th["heat_c_warning"])
    hail_codes = {int(c) for c in th.get("hail_wmo_codes", [96, 99])}
    storm_codes = {int(c) for c in th.get("storm_wmo_codes", [95, 96, 99])}

    alerts: list[EvaluatedAlert] = []
    has_storm = False
    has_hail = False
    has_rain = False
    has_strong_wind = False
    has_heat = False
    first_trigger_date: str | None = None

    def _mark(d: date) -> None:
        nonlocal first_trigger_date
        if first_trigger_date is None:
            first_trigger_date = d.isoformat()

    for day in days:
        d_str = day.target_date.isoformat()

        # Hail risk (highest priority)
        if day.weather_code in hail_codes:
            has_hail = True
            has_storm = True
            _mark(day.target_date)
            alerts.append(
                EvaluatedAlert(
                    target_date=day.target_date,
                    alert_code="hail_risk",
                    severity="critical",
                    measured_value=float(day.weather_code),
                    threshold_value=None,
                    message_en=f"Hailstorm risk on {d_str} for {crop_en}.",
                    message_hi=f"{d_str} को {crop_hi} के लिए ओलावृष्टि का खतरा है।",
                )
            )
        # Thunderstorm / storm gusts
        elif day.weather_code in storm_codes or day.wind_gusts_max_kmh >= storm_gust:
            has_storm = True
            _mark(day.target_date)
            alerts.append(
                EvaluatedAlert(
                    target_date=day.target_date,
                    alert_code="storm",
                    severity="critical",
                    measured_value=day.wind_gusts_max_kmh,
                    threshold_value=storm_gust,
                    message_en=(
                        f"Storm risk on {d_str} (gusts up to {day.wind_gusts_max_kmh:.0f} km/h) "
                        f"for {crop_en}."
                    ),
                    message_hi=(
                        f"{d_str} को {crop_hi} के लिए तेज़ तूफ़ान का खतरा "
                        f"(हवा के झोंके {day.wind_gusts_max_kmh:.0f} किमी/घंटा)।"
                    ),
                )
            )

        # Rain thresholds
        if day.precipitation_mm >= rain_crit:
            has_rain = True
            _mark(day.target_date)
            alerts.append(
                EvaluatedAlert(
                    target_date=day.target_date,
                    alert_code="heavy_rain",
                    severity="critical",
                    measured_value=day.precipitation_mm,
                    threshold_value=rain_crit,
                    message_en=(
                        f"Heavy rain forecast on {d_str}: {day.precipitation_mm:.1f} mm "
                        f"(threshold {rain_crit:.0f} mm)."
                    ),
                    message_hi=(
                        f"{d_str} को भारी बारिश का अनुमान: {day.precipitation_mm:.1f} मिमी "
                        f"(सीमा {rain_crit:.0f} मिमी)।"
                    ),
                )
            )
        elif day.precipitation_mm >= rain_warn:
            has_rain = True
            _mark(day.target_date)
            alerts.append(
                EvaluatedAlert(
                    target_date=day.target_date,
                    alert_code="rain",
                    severity="warning",
                    measured_value=day.precipitation_mm,
                    threshold_value=rain_warn,
                    message_en=(
                        f"Rain forecast on {d_str}: {day.precipitation_mm:.1f} mm "
                        f"(threshold {rain_warn:.0f} mm)."
                    ),
                    message_hi=(
                        f"{d_str} को बारिश का अनुमान: {day.precipitation_mm:.1f} मिमी "
                        f"(सीमा {rain_warn:.0f} मिमी)।"
                    ),
                )
            )

        # Wind thresholds
        if day.wind_speed_max_kmh >= wind_crit:
            has_strong_wind = True
            _mark(day.target_date)
            alerts.append(
                EvaluatedAlert(
                    target_date=day.target_date,
                    alert_code="strong_wind",
                    severity="critical",
                    measured_value=day.wind_speed_max_kmh,
                    threshold_value=wind_crit,
                    message_en=(
                        f"Strong wind on {d_str}: {day.wind_speed_max_kmh:.0f} km/h "
                        f"(threshold {wind_crit:.0f} km/h)."
                    ),
                    message_hi=(
                        f"{d_str} को बहुत तेज़ हवा: {day.wind_speed_max_kmh:.0f} किमी/घंटा "
                        f"(सीमा {wind_crit:.0f} किमी/घंटा)।"
                    ),
                )
            )
        elif day.wind_speed_max_kmh >= wind_warn:
            has_strong_wind = True
            _mark(day.target_date)
            alerts.append(
                EvaluatedAlert(
                    target_date=day.target_date,
                    alert_code="wind",
                    severity="warning",
                    measured_value=day.wind_speed_max_kmh,
                    threshold_value=wind_warn,
                    message_en=(
                        f"Gusty wind on {d_str}: {day.wind_speed_max_kmh:.0f} km/h "
                        f"(threshold {wind_warn:.0f} km/h)."
                    ),
                    message_hi=(
                        f"{d_str} को तेज़ हवा: {day.wind_speed_max_kmh:.0f} किमी/घंटा "
                        f"(सीमा {wind_warn:.0f} किमी/घंटा)।"
                    ),
                )
            )

        # Heat warning
        if day.temp_max_c is not None and day.temp_max_c >= heat_warn:
            has_heat = True
            alerts.append(
                EvaluatedAlert(
                    target_date=day.target_date,
                    alert_code="high_heat",
                    severity="info",
                    measured_value=day.temp_max_c,
                    threshold_value=heat_warn,
                    message_en=f"High temperature on {d_str}: {day.temp_max_c:.1f} °C.",
                    message_hi=f"{d_str} को अधिक तापमान का अनुमान: {day.temp_max_c:.1f} °C।",
                )
            )

    if has_hail:
        summary_code = "hail"
    elif has_storm:
        summary_code = "storm"
    elif has_rain:
        summary_code = "rain"
    elif has_strong_wind:
        summary_code = "wind"
    elif has_heat:
        summary_code = "heat"
    else:
        summary_code = "clear"

    return (
        matched_crop_key,
        alerts,
        WeatherRiskSummary(
            has_storm=has_storm,
            has_hail=has_hail,
            has_rain=has_rain,
            has_strong_wind=has_strong_wind,
            has_heat=has_heat,
            summary_code=summary_code,
            trigger_date=first_trigger_date,
        ),
    )
