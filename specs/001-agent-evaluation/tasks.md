# Tasks: Restaurant Agent Evaluated Four Ways in LangSmith

**Input**: Design documents from `specs/001-agent-evaluation/`
**Tests**: requested (offline pytest for all deterministic code)

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup (Shared Infrastructure)

- [x] T001 Scaffold official Spec Kit (`specify init --here --integration claude --script ps`)
- [x] T002 Create venv and `pyproject.toml` with pinned minimum versions
- [x] T003 [P] `.gitignore`, `.env.example`, `targets.yaml`

## Phase 2: Foundational (Blocking Prerequisites)

- [x] T004 `restaurant_agent/data.py`: 12 restaurants, 7 detail records, booking book
- [x] T005 `restaurant_agent/tools.py`: 3 deterministic tools with validation
- [x] T006 `restaurant_agent/prompts.py`: v1, v2 (deck's 3 rules), v3 (one clarifying rule)
- [x] T007 `restaurant_agent/agent.py`: `build_agent`, `summarize` (answer, tools, args, outputs), `make_target`
- [x] T008 [P] `tests/test_tools.py`, `tests/test_agent.py`

## Phase 3: User Story 1 - Trace-level (Priority: P1) 🎯 MVP

- [x] T009 [US1] `scripts/part1_traces.py`: 5 questions, run_id per trace, code PASS/FAIL feedback, stats read back
- [x] T010 [P] [US1] `evals/graders.py::required_tools_ok` + test

## Phase 4: User Story 2 - Dataset-based (Priority: P1)

- [x] T011 [US2] `evals/dataset.py`: 10 examples + answer key, idempotent `ensure_dataset`
- [x] T012 [P] [US2] `evals/graders.py`: tool_selection (tools, forbidden, min calls, args), must_include, must_not_include (+regex)
- [x] T013 [P] [US2] `evals/judges.py`: correctness, groundedness v1 and v2 (json_schema structured output)
- [x] T014 [US2] `evals/experiment.py`, `evals/stats.py`: run, aggregate, read stats from LangSmith, gate
- [x] T015 [US2] `scripts/part2_dataset.py`: baseline + v2-stricter-prompt on split `base`
- [x] T016 [P] [US2] `tests/test_graders.py`, `tests/test_dataset.py`, `tests/test_judges.py`, `tests/test_targets.py`

## Phase 5: User Story 3 - LLM as a judge (Priority: P2)

- [x] T017 [US3] `evals/calibration.py`: 16 human-labelled cases from real tool outputs, agreement + confusion
- [x] T018 [US3] `scripts/part3_judge.py`: both judges as LangSmith experiments, gated
- [x] T019 [P] [US3] `tests/test_calibration.py`

## Phase 6: User Story 4 - Production monitoring and the loop (Priority: P2)

- [x] T020 [US4] `restaurant_agent/service.py`: ChatService with SQLite memory, tags + metadata
- [x] T021 [US4] `restaurant_agent/api.py` + `static/index.html`: health, ready, chat, history, safe errors, cold-start message
- [x] T022 [US4] `evals/production.py`: 15-message traffic, reference-free checks
- [x] T023 [US4] `scripts/part4_production.py`: traffic + feedback on every run
- [x] T024 [US4] `evals/loop.py`, `evals/reviewed_keys.yaml`, `scripts/close_loop.py`: flags -> queue -> dataset -> v1/v2/v3
- [x] T025 [P] [US4] `tests/test_api.py` (memory survives reload + restart), `tests/test_production.py`, `tests/test_loop.py`

## Phase N: Polish & Cross-Cutting Concerns

- [x] T026 `evals/report.py` + `scripts/make_report.py`: RESULTS.md from JSON only; `tests/test_report.py`
- [x] T027 `tests/test_safety.py`: secret scan, generic errors, off-topic guard
- [x] T028 Dockerfile, render.yaml
- [x] T029 Run all four evaluations live; commit generated reports
- [x] T030 Fix graders found wrong by the first live run (availability wording, `claim:` rule, judge v1 fidelity); archive run 1
- [x] T031 Loop found v3 regression (Royal Feast lookup) -> prompt v4 (v2 + one scoped rule); rerun loop v1-v4
- [x] T032 Stop calibration from tracing tool calls; reset and rerun Part 1 into a clean project
- [x] T033 `scripts/refresh_stats.py`: re-read cost/latency at UI precision; `scripts/langsmith_urls.py`
- [x] T034 Take 19 LangSmith screenshots into `docs/screenshots/` (see docs/SCREENSHOTS.md)
- [ ] T035 Push to GitHub and add the repo link to the submission (manual)

## Dependencies & Execution Order

Setup -> Foundational -> US1 -> US2 -> US3 -> US4 -> Polish. US3 depends on US2's judge
module; the loop in US4 uses the judge validated in US3.

### Parallel Opportunities

Tasks marked [P] touch separate files and can run in parallel.

## Implementation Strategy

MVP is US1 (traces). Each later story is independently runnable through its own script;
`scripts/run_all.py` runs them in order and is resumable with `--from`.
