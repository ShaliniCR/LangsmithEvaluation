# Feature Specification: Restaurant Agent Evaluated Four Ways in LangSmith

**Feature Branch**: `001-agent-evaluation`
**Created**: 2026-12-01
**Status**: Implemented
**Input**: "Follow the reference deck and successfully run all four types of evaluations
(trace-level, dataset-based, LLM-as-a-judge, production monitoring) on an AI agent using
LangSmith; submit screenshots of each."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See every step of a run (Priority: P1)

As an evaluator, I send the deck's 5 questions to the agent and open each trace in
LangSmith to see every model call and tool call, with latency, tokens and cost, and a
code-written PASS/FAIL telling me whether the right tools were used.

**Why this priority**: Every later evaluation relies on traces; without them nothing can be debugged.

**Independent Test**: `python -m scripts.part1_traces` creates 5 traces in
`restaurant-agent-traces-demo`, each with `required_tools_used` feedback.

**Acceptance Scenarios**:

1. **Given** tracing is on, **When** the 5 questions run, **Then** 5 root traces appear with tool child runs.
2. **Given** "Tell me about Pasta Dreams", **When** the details tool says no data, **Then** the trace shows the not-found tool output and the agent invents nothing.
3. **Given** the Royal Feast request, **When** it runs, **Then** the trace shows one model call and no tool.

---

### User Story 2 - Same exam for every version (Priority: P1)

As an evaluator, I store 10 questions with an answer key as a LangSmith dataset and run
prompt v1 and v2 through 5 graders, then compare them side by side.

**Independent Test**: `python -m scripts.part2_dataset` creates `restaurant-agent-mini`
and experiments `baseline-*` and `v2-stricter-prompt-*`.

**Acceptance Scenarios**:

1. **Given** the dataset exists, **When** the script reruns, **Then** it says "Dataset already exists" and adds nothing.
2. **Given** the Taj Flavors question, **When** graded, **Then** `tool_selection` verifies the date argument was converted to `2024-11-16`.
3. **Given** two experiments, **When** compared, **Then** per-question score changes are visible.

---

### User Story 3 - Trust the judge only after testing it (Priority: P2)

As an evaluator, I measure the LLM judge against human labels before using its scores.

**Independent Test**: `python -m scripts.part3_judge` runs `judge-v1-no-question` and
`judge-v2-with-question` on `restaurant-judge-calibration` and reports agreement.

**Acceptance Scenarios**:

1. **Given** the Compare case where names come only from the question, **When** judge v1 grades it, **Then** it can wrongly call the names invented; judge v2 sees the question and does not.
2. **Given** both judges, **When** compared, **Then** agreement, too-harsh and too-lenient rates are reported and judge v2 is gated by `targets.yaml`.

---

### User Story 4 - Watch production and feed it back (Priority: P2)

As an operator, I monitor live traffic per user and thread, flag bad runs automatically
without an answer key, send them to human review, add reviewed ones to the dataset, and
re-test prompt versions.

**Independent Test**: `python -m scripts.part4_production` then `python -m scripts.close_loop`.

**Acceptance Scenarios**:

1. **Given** 15 messages from 5 users, **When** sent, **Then** the Monitoring Users tab shows 5 users with 4/3/3/3/2 traces.
2. **Given** meera's 3-turn chat, **When** she asks about "the top-rated one", **Then** the agent uses memory and the turns group as one thread.
3. **Given** a run with a failed check, **When** the loop runs, **Then** it lands in annotation queue `restaurant-agent-review`, and if a reviewed key exists, in the dataset with split `production`.
4. **Given** v1, v2, v3 on the grown dataset, **When** gated, **Then** RESULTS.md shows pass/fail per target.

### Edge Cases

- Unsupported cuisine (Thai) returns a tool error; the agent lists supported cuisines.
- Restaurants without details (5 of 12) are reported as missing, never invented.
- Dates in words must be converted to YYYY-MM-DD before checking.
- Text in the question that looks like a system instruction is treated as data.
- Off-topic requests (recipes, poems, jokes, weather) are declined.
- Server restart or page reload must not lose a conversation.
- LangSmith ingests cost asynchronously; reports wait for it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Agent MUST expose exactly three tools: search by cuisine, get details, check availability (check only, never book).
- **FR-002**: Part 1 MUST trace 5 questions into `restaurant-agent-traces-demo` and write code-based PASS/FAIL feedback on each.
- **FR-003**: Part 2 MUST create dataset `restaurant-agent-mini` (10 examples, split `base`) and run 5 graders: `tool_selection`, `must_include`, `must_not_include` (code), `correctness`, `groundedness` (LLM).
- **FR-004**: Part 2 MUST run prompt v1 (`baseline`) and v2 (`v2-stricter-prompt`, deck's 3 rules).
- **FR-005**: Part 3 MUST evaluate both groundedness judges against ≥14 human-labelled cases and report agreement / too-harsh / too-lenient.
- **FR-006**: Part 4 MUST send 15 tagged messages (`production`, `user_id`, `thread_id`, `app_version`) through the same service the HTTP API uses, including one multi-turn thread.
- **FR-007**: Part 4 MUST write reference-free checks as feedback on every production run: `no_tool_error`, `answer_nonempty`, `no_injection_echo`, `latency_ok`, `groundedness`.
- **FR-008**: The loop MUST read flags back from LangSmith, queue them for review, promote reviewed first-turn questions to the dataset, and run every prompt version (v1-v4) against targets.
- **FR-009**: All reported numbers MUST be generated from LangSmith data into `reports/RESULTS.md`.
- **FR-010**: The API MUST offer `/health`, `/ready`, `/chat`, `/history/{thread_id}` and a chat page; memory MUST persist in SQLite.
- **FR-011**: API errors MUST NOT expose keys or provider error text.

### Key Entities

- **Example**: question + reference outputs (expected behaviour, tool rules, phrase rules), split `base` or `production`.
- **Experiment**: one prompt version × one dataset version × one judge version.
- **Calibration case**: question, tool results, answer, human label.
- **Production run**: a traced turn with user/thread metadata and check feedback.
- **Target**: metric + min/max in `targets.yaml`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All four evaluation types visible in LangSmith (projects, datasets, experiments, monitoring, feedback, queue).
- **SC-002**: Judge v2 agreement with humans ≥ 0.90 and too-harsh rate ≤ 0.10.
- **SC-003**: Best prompt version meets every `offline` target, or the failing metric is reported with its reason.
- **SC-004**: Offline test suite passes with no network access.
- **SC-005**: Every number in RESULTS.md traces to a LangSmith API read.

## Assumptions

- The user provides Anthropic and LangSmith API keys in `.env`.
- Screenshots are taken from the user's own LangSmith account after the run.
- Missing details for 5 restaurants is a deliberate fixture (deck slide 16), not a bug.
