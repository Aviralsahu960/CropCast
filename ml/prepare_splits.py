"""Strict plot-wise dataset splitter for CropCast (proposal Section 8 & Figure 4).

Keeps ALL photos of a given `plot_id` inside the same split (train, val, or test)
to prevent data leakage between correlated weekly photographs of the same field.
"""

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

VALID_STAGES = ("growing", "nearly_ready", "ready")


def load_manifest(manifest_path: Path, data_root: Path, crop_filter: str | None = None) -> list[dict]:
    rows: list[dict] = []
    missing_files = 0
    invalid_labels = 0

    with manifest_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        required = {"image_path", "crop_type", "plot_id", "stage"}
        missing_cols = required - set(reader.fieldnames or [])
        if missing_cols:
            raise ValueError(f"Manifest is missing required columns: {sorted(missing_cols)}")

        for raw in reader:
            crop = raw["crop_type"].strip().lower()
            if crop_filter and crop_filter != "all" and crop != crop_filter.lower():
                continue

            stage = raw["stage"].strip().lower()
            if stage not in VALID_STAGES:
                invalid_labels += 1
                continue

            plot_id = raw["plot_id"].strip()
            if not plot_id:
                continue

            rel_path = raw["image_path"].strip()
            full_path = data_root / rel_path
            if not full_path.exists():
                missing_files += 1
                continue

            lodging_raw = str(raw.get("lodging", "0")).strip().lower()
            lodging = 1 if lodging_raw in ("1", "true", "yes") else 0

            rows.append(
                {
                    "image_path": rel_path.replace("\\", "/"),
                    "crop_type": crop,
                    "plot_id": plot_id,
                    "stage": stage,
                    "lodging": lodging,
                    "captured_date": (raw.get("captured_date") or "").strip(),
                    "expert_verified": str(raw.get("expert_verified", "false")).strip().lower()
                    in ("1", "true", "yes"),
                }
            )

    if invalid_labels:
        print(f"[warn] Skipped {invalid_labels} rows with invalid stage labels (expected {VALID_STAGES}).")
    if missing_files:
        print(f"[warn] Skipped {missing_files} rows whose image file was not found under {data_root}.")
    return rows


def plot_wise_split(
    rows: list[dict],
    *,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
) -> tuple[list[dict], list[dict], list[dict]]:
    """Assign entire plots to train/val/test ensuring zero plot_id overlap."""
    plots: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        plots[row["plot_id"]].append(row)

    plot_ids = sorted(plots.keys())
    if len(plot_ids) < 3:
        raise ValueError(
            f"Need at least 3 distinct plot_id values for plot-wise train/val/test split; found {len(plot_ids)}."
        )

    rng = random.Random(seed)
    rng.shuffle(plot_ids)

    n_total = len(plot_ids)
    n_test = max(1, round(n_total * test_ratio))
    n_val = max(1, round(n_total * val_ratio))
    if n_test + n_val >= n_total:
        n_test = 1
        n_val = 1

    test_plots = set(plot_ids[:n_test])
    val_plots = set(plot_ids[n_test : n_test + n_val])
    train_plots = set(plot_ids[n_test + n_val :])

    # Hard leakage assertion
    assert train_plots.isdisjoint(val_plots)
    assert train_plots.isdisjoint(test_plots)
    assert val_plots.isdisjoint(test_plots)

    train_rows = [r for pid in train_plots for r in plots[pid]]
    val_rows = [r for pid in val_plots for r in plots[pid]]
    test_rows = [r for pid in test_plots for r in plots[pid]]
    return train_rows, val_rows, test_rows


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "image_path",
        "crop_type",
        "plot_id",
        "stage",
        "lodging",
        "captured_date",
        "expert_verified",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _summarize(name: str, rows: list[dict]) -> dict:
    return {
        "split": name,
        "images": len(rows),
        "plots": len({r["plot_id"] for r in rows}),
        "stages": dict(Counter(r["stage"] for r in rows)),
        "crops": dict(Counter(r["crop_type"] for r in rows)),
        "lodging_positive": sum(r["lodging"] for r in rows),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Create leak-free plot-wise train/val/test CSV splits.")
    parser.add_argument("--manifest", type=Path, required=True, help="Path to master manifest CSV.")
    parser.add_argument("--data-root", type=Path, default=Path("data"), help="Root directory containing images.")
    parser.add_argument("--out-dir", type=Path, default=Path("data/splits"), help="Output directory for split CSVs.")
    parser.add_argument("--crop", type=str, default="all", help="Filter to one crop (wheat/corn/pulses) or 'all'.")
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rows = load_manifest(args.manifest, args.data_root, crop_filter=args.crop)
    if not rows:
        raise SystemExit("No valid rows found in manifest.")

    train_rows, val_rows, test_rows = plot_wise_split(
        rows, val_ratio=args.val_ratio, test_ratio=args.test_ratio, seed=args.seed
    )

    _write_csv(args.out_dir / "train.csv", train_rows)
    _write_csv(args.out_dir / "val.csv", val_rows)
    _write_csv(args.out_dir / "test.csv", test_rows)

    summary = {
        "crop_filter": args.crop,
        "seed": args.seed,
        "splits": [
            _summarize("train", train_rows),
            _summarize("val", val_rows),
            _summarize("test", test_rows),
        ],
    }
    (args.out_dir / "split_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
