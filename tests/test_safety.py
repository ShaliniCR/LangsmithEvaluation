"""Guards against the most common reasons submissions lost points: leaked secrets,
key details in error messages, and agents that answer off-topic requests."""

import re
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from restaurant_agent.api import create_app
from restaurant_agent.prompts import SYSTEM_PROMPT_V1

ROOT = Path(__file__).resolve().parent.parent
KEY_PATTERNS = [re.compile(p) for p in (r"sk-ant-[A-Za-z0-9_-]{20,}", r"lsv2_[A-Za-z0-9_]{20,}",
                                         r"AIza[0-9A-Za-z_-]{30,}")]


def tracked_files() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
        return [ROOT / f for f in out.splitlines() if f]
    except Exception:
        return [p for p in ROOT.rglob("*") if p.is_file() and ".venv" not in p.parts and ".git" not in p.parts]


def test_no_api_keys_in_files_that_would_be_committed():
    leaks = []
    for f in tracked_files():
        if f.suffix in {".png", ".jpg", ".sqlite", ".pyc"} or not f.exists():
            continue
        text = f.read_text(encoding="utf-8", errors="ignore")
        leaks += [f"{f.name}" for p in KEY_PATTERNS if p.search(text)]
    assert not leaks, f"secret-looking strings in: {leaks}"


def test_env_file_is_git_ignored():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in ignore and (ROOT / ".env.example").exists()


def test_chat_errors_do_not_leak_key_details():
    class Boom:
        def chat(self, *a, **k):
            raise RuntimeError("401 invalid x-api-key " + "sk-ant-" + "api03-" + "X" * 30)

    r = TestClient(create_app(lambda: Boom())).post("/chat", json={"message": "hi"})
    assert r.status_code == 503
    assert "sk-ant" not in r.text and "x-api-key" not in r.text and "401" not in r.text


def test_prompt_declines_off_topic_and_never_books():
    p = SYSTEM_PROMPT_V1.lower()
    for word in ("jokes", "weather", "recipes", "cannot make bookings"):
        assert word in p
