"""Phase 7 test: expert-agreement evaluation script (Objective O3)."""

from pathlib import Path

from scripts.evaluate_expert_cases import evaluate_cases_csv


def test_expert_agreement_example_cases_pass_o3() -> None:
    cases_file = Path(__file__).resolve().parent.parent / "scripts" / "expert_cases.example.csv"
    report = evaluate_cases_csv(cases_file, target_agreement=0.80)
    assert report["total_cases"] == 10
    assert report["agreement_rate"] >= 0.80
    assert report["meets_o3_target"] is True
    assert report["mismatches"] == []
