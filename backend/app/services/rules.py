"""Load and resolve per-crop deterministic threshold rules from crop_rules.json."""

import json
from functools import lru_cache
from typing import Any

from app.config import get_settings


@lru_cache
def load_rules_config() -> dict[str, Any]:
    """Load the JSON rule config once and cache it."""
    path = get_settings().crop_rules_path
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_crop_rule(crop_type: str) -> tuple[str, dict[str, Any]]:
    """Map free-text crop name (or alias like 'chana'/'makka'/'gehu') to a rule entry."""
    config = load_rules_config()
    crops: dict[str, dict[str, Any]] = config["crops"]
    normalized = crop_type.strip().lower()

    if normalized in crops and normalized != "default":
        return normalized, crops[normalized]

    for key, entry in crops.items():
        if key == "default":
            continue
        aliases = [a.lower() for a in entry.get("aliases", [])]
        if normalized in aliases:
            return key, entry

    return "default", crops["default"]


def get_confidence_thresholds() -> tuple[float, float]:
    """Return (min_stage_confidence, high_confidence_threshold)."""
    conf = load_rules_config()["confidence"]
    return float(conf["min_stage_confidence"]), float(conf["high_confidence_threshold"])


def get_rule_version() -> str:
    return str(load_rules_config()["metadata"].get("rule_version", "rules-v1.0"))
