"""Phase 2 tests: per-crop threshold alerts (O2) and every branch of Figure 3 decision engine."""

from datetime import date

from fastapi.testclient import TestClient

from app.main import app
from app.services.decision_engine import decide_advisory
from app.services.rules import resolve_crop_rule
from app.services.weather import DailyForecast, evaluate_weather_alerts


def _clear_day(d: date = date(2026, 3, 15)) -> DailyForecast:
    return DailyForecast(
        target_date=d,
        temp_max_c=29.0,
        temp_min_c=16.0,
        precipitation_mm=0.0,
        wind_speed_max_kmh=10.0,
        wind_gusts_max_kmh=18.0,
        weather_code=1,
    )


def _storm_day(d: date = date(2026, 3, 16)) -> DailyForecast:
    return DailyForecast(
        target_date=d,
        temp_max_c=25.0,
        temp_min_c=15.0,
        precipitation_mm=30.0,
        wind_speed_max_kmh=46.0,
        wind_gusts_max_kmh=62.0,
        weather_code=95,
    )


def _hail_day(d: date = date(2026, 3, 16)) -> DailyForecast:
    return DailyForecast(
        target_date=d,
        temp_max_c=22.0,
        temp_min_c=14.0,
        precipitation_mm=22.0,
        wind_speed_max_kmh=35.0,
        wind_gusts_max_kmh=55.0,
        weather_code=96,
    )


def _rain_day(mm: float = 12.0, d: date = date(2026, 3, 17)) -> DailyForecast:
    return DailyForecast(
        target_date=d,
        temp_max_c=27.0,
        temp_min_c=18.0,
        precipitation_mm=mm,
        wind_speed_max_kmh=12.0,
        wind_gusts_max_kmh=20.0,
        weather_code=63,
    )


def test_alias_resolution_for_wheat_corn_pulses() -> None:
    assert resolve_crop_rule("gehu")[0] == "wheat"
    assert resolve_crop_rule("maize")[0] == "corn"
    assert resolve_crop_rule("chana")[0] == "pulses"
    assert resolve_crop_rule("unknown_crop")[0] == "default"


def test_every_threshold_crossing_raises_alert() -> None:
    # Pulses rain warning is 8 mm; 9 mm should trigger for pulses but NOT for corn (15 mm)
    _, pulse_alerts, pulse_summary = evaluate_weather_alerts("pulses", [_rain_day(9.0)])
    assert any(a.alert_code == "rain" for a in pulse_alerts)
    assert pulse_summary.has_rain is True

    _, corn_alerts, corn_summary = evaluate_weather_alerts("corn", [_rain_day(9.0)])
    assert not any(a.alert_code == "rain" for a in corn_alerts)
    assert corn_summary.has_rain is False

    # Hail triggers critical alert
    _, hail_alerts, hail_summary = evaluate_weather_alerts("wheat", [_hail_day()])
    assert any(a.alert_code == "hail_risk" and a.severity == "critical" for a in hail_alerts)
    assert hail_summary.has_hail is True


def test_decision_engine_all_figure3_branches() -> None:
    _, _, clear_sum = evaluate_weather_alerts("wheat", [_clear_day()])
    _, _, storm_sum = evaluate_weather_alerts("wheat", [_storm_day()])
    _, _, rain_sum = evaluate_weather_alerts("wheat", [_rain_day(14.0)])

    # 1. Low confidence
    d = decide_advisory(crop_type="wheat", crop_stage="ready", stage_confidence=0.40, weather_summary=clear_sum)
    assert d.action_code == "retake_or_expert"
    assert d.confidence_level == "low"

    # 2. Growing + storm -> protect_field
    d = decide_advisory(crop_type="wheat", crop_stage="growing", stage_confidence=0.90, weather_summary=storm_sum)
    assert d.action_code == "protect_field"

    # 3. Growing + clear -> monitor
    d = decide_advisory(crop_type="wheat", crop_stage="growing", stage_confidence=0.90, weather_summary=clear_sum)
    assert d.action_code == "monitor"

    # 4. Nearly ready + rain -> wait_check_drainage
    d = decide_advisory(crop_type="wheat", crop_stage="nearly_ready", stage_confidence=0.80, weather_summary=rain_sum)
    assert d.action_code == "wait_check_drainage"

    # 5. Nearly ready + clear -> wait_recheck
    d = decide_advisory(crop_type="wheat", crop_stage="nearly_ready", stage_confidence=0.80, weather_summary=clear_sum)
    assert d.action_code == "wait_recheck"

    # 6. Ready + no farmer confirmation -> confirm_maturity follow-up
    d = decide_advisory(
        crop_type="wheat",
        crop_stage="ready",
        stage_confidence=0.88,
        weather_summary=clear_sum,
        farmer_confirmed_mature=None,
    )
    assert d.action_code == "confirm_maturity"

    # 7. Ready + not mature -> wait_test_maturity
    d = decide_advisory(
        crop_type="wheat",
        crop_stage="ready",
        stage_confidence=0.88,
        weather_summary=rain_sum,
        farmer_confirmed_mature=False,
    )
    assert d.action_code == "wait_test_maturity"

    # 8. Ready + mature + rain/wind/hail -> harvest_promptly
    d = decide_advisory(
        crop_type="wheat",
        crop_stage="ready",
        stage_confidence=0.88,
        weather_summary=rain_sum,
        farmer_confirmed_mature=True,
        lodging_detected=True,
    )
    assert d.action_code == "harvest_promptly"
    assert "lodging" in d.reason_en.lower()
    assert d.action_hi

    # 9. Ready + mature + clear -> plan_harvest
    d = decide_advisory(
        crop_type="wheat",
        crop_stage="ready",
        stage_confidence=0.88,
        weather_summary=clear_sum,
        farmer_confirmed_mature=True,
    )
    assert d.action_code == "plan_harvest"


def test_simulate_endpoint_and_rules_endpoint() -> None:
    with TestClient(app) as client:
        r = client.get("/api/v1/rules/crops")
        assert r.status_code == 200
        assert "pulses" in r.json()["crops"]

        sim = client.post(
            "/api/v1/advice/simulate",
            json={
                "crop_type": "chana",
                "crop_stage": "ready",
                "stage_confidence": 0.91,
                "farmer_confirmed_mature": True,
                "daily_forecast": [
                    {"date": "2026-03-20", "precipitation_mm": 10.5, "wind_speed_max_kmh": 15.0}
                ],
            },
        )
        assert sim.status_code == 200, sim.text
        data = sim.json()
        assert data["matched_rule_crop"] == "pulses"
        assert data["decision"]["action_code"] == "harvest_promptly"
