# Restaurant Agent Evaluation Constitution

## Core Principles

### I. Every number comes from LangSmith
Scores, latency, tokens and cost in any report are read back from LangSmith through its
API, never typed by hand or estimated locally. Reports are generated, so a table can never
contradict a screenshot. Costs are shown in USD as LangSmith reports them; no currency
conversion is applied.

### II. Test the grader before trusting it
No LLM judge's score is used to make a decision until the judge has been measured against
human labels and has met the `judge` targets in `targets.yaml`. Code graders come first
wherever a rule can decide the outcome.

### III. Targets before experiments
Every experiment is gated against explicit, versioned targets (`targets.yaml`). A change
ships only when it passes the gate, and a regression in any metric is reported, not hidden.

### IV. Offline tests for everything deterministic (NON-NEGOTIABLE)
Tools, graders, targets, the loop logic, the API and memory are covered by offline pytest
tests that need no network and no keys. Live LLM behaviour is evaluated in LangSmith, not
in unit tests.

### V. Secrets never leave the machine
Keys live only in a git-ignored `.env` or the host's secret store. A test scans committed
files for key patterns. API errors shown to users never include key or provider details.

## Additional Constraints

- Agent and judge model: `claude-sonnet-5-5` (as in the reference deck), configurable.
- The dataset's first 10 examples mirror the reference deck exactly; later examples come
  only from reviewed production flags (split `production`).
- Prompt versions differ from v2 by exactly one rule (v3 = v2 + rule A, v4 = v2 + rule B)
  so every difference between experiments is attributable.

## Development Workflow

Spec Kit order: constitution -> specify -> plan -> tasks -> implement, each committed as
its own step, followed by code, tests and generated results.

## Governance

This constitution overrides convenience. Amendments are made in this file with a version
bump and a note in the commit message.

**Version**: 1.0.0 | **Ratified**: 2026-12-01 | **Last Amended**: 2026-12-01
