# Implementation Plan: Restaurant Agent Evaluated Four Ways in LangSmith

**Branch**: `001-agent-evaluation` | **Date**: 2026-12-01 | **Spec**: [spec.md](spec.md)

## Summary

A LangGraph tool-calling agent (3 restaurant tools) is evaluated with LangSmith in the
deck's four ways, then the deck's last slide is implemented as code: production flags go
to a human review queue, reviewed questions join the dataset, and prompt versions are
re-tested against explicit targets. All reported numbers are generated from LangSmith.

## Technical Context

**Language/Version**: Python 3.12 (3.11+ supported)
**Primary Dependencies**: langchain 1.5 (`create_agent`), langgraph 1.2 + sqlite checkpointer, langchain-anthropic 1.7, langsmith 0.16, FastAPI
**Storage**: LangSmith (traces, datasets, experiments, feedback, queue); SQLite for chat memory
**Testing**: pytest, offline, scripted fake chat models; coverage via pytest-cov
**Target Platform**: local / Colab for scripts; Docker (Render) for the API
**Project Type**: single project (library + scripts + small API)
**Performance Goals**: p50 ≤ 6 s, p99 ≤ 15 s per question; ≤ $0.012 per question
**Constraints**: Sonnet 5.5 rejects forced `tool_choice`, so the judge uses `with_structured_output(method="json_schema")`
**Scale/Scope**: 10 + N dataset examples, 16 calibration cases, 15 production messages

## Constitution Check

| Principle | How the design satisfies it |
|---|---|
| I. Numbers from LangSmith | `evals/stats.py` reads `read_project(include_stats=True)` / `read_run`; `evals/report.py` renders only saved JSON |
| II. Test the grader | `evals/calibration.py` + `scripts/part3_judge.py`, gated by `targets.yaml: judge` |
| III. Targets first | `targets.yaml` + `evals/targets.py`, applied in every experiment |
| IV. Offline tests | `tests/` (tools, graders, judges, calibration, dataset, targets, agent, API/memory, production, loop, report, safety) |
| V. Secrets | `.gitignore`, `.env.example`, `tests/test_safety.py`, generic 503 in `/chat` |

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-evaluation/
├── spec.md
├── plan.md
└── tasks.md
```

### Source Code (repository root)

```text
restaurant_agent/      agent, tools, data, prompts v1-v3, ChatService (memory), FastAPI app, chat page
evals/                 dataset, code graders, LLM judges, calibration, production checks, loop, targets, stats, report
scripts/               part1_traces, part2_dataset, part3_judge, part4_production, close_loop, run_all, make_report
tests/                 offline pytest suite
reports/               generated JSON + RESULTS.md
docs/screenshots/      LangSmith screenshots for submission
targets.yaml           target metrics
```

**Structure Decision**: single project; evaluation code is kept separate from the agent so
the agent can be deployed without it.

## Design decisions

1. **Tool calls carry arguments into graders.** `tool_selection` checks arguments too, so the
   date-conversion question (Taj Flavors, "November 16, 2024") is verified by code.
2. **Two groundedness judges.** v1 reproduces the deck's bug (never sees the question); v2
   fixes it. Both are measured on human labels; only v2 is used after Part 3.
3. **Margherita decision ("You decide", deck slide 40).** The grader stays strict: the agent
   cannot know prices are missing without looking, so `get_restaurant_details` is required.
   The regression is fixed in the agent, not by loosening the grader. v3's rule over-applied
   (it looked up a restaurant the user asked to invent), so v4 = v2 + one scoped rule.
4. **Reference-free production checks in code.** Online evaluators in the UI need a model key
   stored in LangSmith and cost money per trace; the same checks run in code and are written
   as feedback, so they appear on the runs and in Monitoring › Feedback Scores.
5. **Same service for API and traffic.** `ChatService` serves both, so monitored behaviour is
   what users get; SQLite memory survives reloads and restarts.
6. **Human in the loop.** Flags go to an annotation queue; only questions with a reviewed key
   are promoted, and follow-up turns that need context stay in review.

## Complexity Tracking

| Addition beyond the deck | Why needed | Simpler alternative rejected because |
|---|---|---|
| Judge calibration dataset | Deck shows the judge erred but never measures it | Reading one red cell does not tell you how often it errs |
| Prompt v3 | v2 regressed tool_selection | Loosening the grader would hide a real grounding risk |
| Loop + review queue | Deck's last slide describes it | Manual copy-paste is not reproducible |
| API + memory | Monitoring needs a real user path with threads | Plain loop has no conversations to monitor |
