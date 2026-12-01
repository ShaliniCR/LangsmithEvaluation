"""Compare measured metrics against targets.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml

from restaurant_agent import config


def load_targets(path: Path = config.TARGETS_FILE) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def check(metrics: dict, targets: dict) -> list[dict]:
    """One row per target: value, threshold, pass/fail. Missing values fail loudly."""
    rows = []
    for name, rule in targets.items():
        value = metrics.get(name)
        if "min" in rule:
            op, limit = ">=", rule["min"]
            ok = value is not None and value >= limit
        else:
            op, limit = "<=", rule["max"]
            ok = value is not None and value <= limit
        rows.append({"metric": name, "value": value, "target": f"{op} {limit}", "pass": ok})
    return rows


def all_pass(rows: list[dict]) -> bool:
    return all(r["pass"] for r in rows)
