"""Evaluate CropCast advisory agreement against expert judgement on identical cases (O3).

Usage (from backend/):
    python -m scripts.evaluate_expert_cases --cases scripts/expert_cases.example.csv
"""

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.decision_engine import CropStage, decide_advisory  # noqa: E402
from app.services.weather import DailyForecast, evaluate_weather_alerts  # noqa: E402


def _parse_optional_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    cleaned = value.strip().lower()
    if cleaned in ("", "none", "null", "unknown"):
        return None
    return cleaned in ("1", "true", "yes", "y")


def evaluate_cases_csv(cases_path: Path, target_agreement: float = 0.80) -> dict:
    """Compare CropCast decision engine outputs against expert-expected actions."""
    results: list[dict] = []
    mismatches: list[dict] = []
    agreements = 0

    with cases_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            day = DailyForecast(
                target_date=date(2026, 3, 20),
                temp_max_c=30.0,
                temp_min_c=17.0,
                precipitation_mm=float(row.get("precip_mm") or 0.0),
                wind_speed_max_kmh=float(row.get("wind_kmh") or 0.0),
                wind_gusts_max_kmh=float(row.get("gust_kmh") or 0.0),
                weather_code=int(row["weather_code"]) if (row.get("weather_code") or "").strip() else None,
            )
            matched_crop, alerts, summary = evaluate_weather_alerts(row["crop_type"], [day])
            stage_raw = (row.get("crop_stage") or "").strip().lower()
            stage: CropStage | None = stage_raw if stage_raw in ("growing", "nearly_ready", "ready") else None  # type: ignore[assignment]
            conf = float(row["stage_confidence"]) if (row.get("stage_confidence") or "").strip() else None

            decision = decide_advisory(
                crop_type=row["crop_type"],
                crop_stage=stage,
                stage_confidence=conf,
                weather_summary=summary,
                farmer_confirmed_mature=_parse_optional_bool(row.get("farmer_confirmed_mature")),
                lodging_detected=_parse_optional_bool(row.get("lodging_detected")),
            )

            expected = row["expert_expected_action"].strip().lower()
            predicted = decision.action_code
            matched = predicted == expected
            if matched:
                agreements += 1

            item = {
                "case_id": row["case_id"].strip(),
                "crop_type": row["crop_type"].strip(),
                "matched_rule_crop": matched_crop,
                "alerts_triggered": [a.alert_code for a in alerts],
                "predicted_action": predicted,
                "expert_expected_action": expected,
                "agreement": matched,
                "notes": (row.get("expert_notes") or "").strip(),
            }
            results.append(item)
            if not matched:
                mismatches.append(item)

    total = len(results)
    agreement_rate = (agreements / total) if total > 0 else 0.0
    return {
        "cases_file": str(cases_path),
        "total_cases": total,
        "agreements": agreements,
        "agreement_rate": round(agreement_rate, 4),
        "agreement_percent": round(agreement_rate * 100, 1),
        "target_agreement": target_agreement,
        "meets_o3_target": agreement_rate >= target_agreement,
        "mismatches": mismatches,
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure CropCast vs expert judgement agreement (O3).")
    parser.add_argument("--cases", type=Path, default=Path("scripts/expert_cases.example.csv"))
    parser.add_argument("--target", type=float, default=0.80)
    parser.add_argument("--out", type=Path, default=None, help="Optional path to save JSON report.")
    args = parser.parse_args()

    summary = evaluate_cases_csv(args.cases, target_agreement=args.target)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(
        f"[CropCast O3 Eval] Agreement: {summary['agreements']}/{summary['total_cases']} "
        f"({summary['agreement_percent']}%) | Target >= {args.target * 100:.0f}% | "
        f"PASS={summary['meets_o3_target']}"
    )
    if summary["mismatches"]:
        print("Mismatches:")
        for m in summary["mismatches"]:
            print(f"  - {m['case_id']}: predicted={m['predicted_action']} vs expert={m['expert_expected_action']}")


if __name__ == "__main__":
    main()
