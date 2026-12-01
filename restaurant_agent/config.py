"""Central configuration. Every name that shows up in LangSmith is defined here once,
so the README, the scripts and the screenshots always refer to the same thing."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
if not os.getenv("RESTAURANT_AGENT_NO_DOTENV"):  # tests set this to stay offline
    load_dotenv(ROOT / ".env")

AGENT_MODEL = os.getenv("AGENT_MODEL", "claude-sonnet-5-5")
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "claude-sonnet-5-5")

# LangSmith projects / datasets (one per evaluation type)
TRACE_PROJECT = os.getenv("TRACE_PROJECT", "restaurant-agent-traces-demo")
PROD_PROJECT = os.getenv("PROD_PROJECT", "restaurant-agent-prod")
DATASET_NAME = os.getenv("DATASET_NAME", "restaurant-agent-mini")
JUDGE_DATASET_NAME = os.getenv("JUDGE_DATASET_NAME", "restaurant-judge-calibration")
REVIEW_QUEUE_NAME = os.getenv("REVIEW_QUEUE_NAME", "restaurant-agent-review")

APP_VERSION = os.getenv("APP_VERSION", "v2")
MEMORY_DB = Path(os.getenv("MEMORY_DB", str(ROOT / "data" / "memory.sqlite")))

REPORTS_DIR = ROOT / "reports"
TARGETS_FILE = ROOT / "targets.yaml"


def require_keys() -> None:
    """Fail fast with a clear message instead of a stack trace deep inside an SDK."""
    missing = [k for k in ("ANTHROPIC_API_KEY", "LANGSMITH_API_KEY") if not os.getenv(k)]
    if missing:
        raise SystemExit(
            f"Missing {', '.join(missing)}. Copy .env.example to .env and fill them in."
        )
    os.environ.setdefault("LANGSMITH_TRACING", "true")
