# Restaurant Agent · Evaluated Four Ways in LangSmith

A restaurant chatbot (3 tools, Claude Sonnet 5.5, LangGraph) put through all four evaluation
types from the reference deck, **trace-level, dataset-based, LLM-as-a-judge and production
monitoring**. The deck's last slide is then built as working code: production flags go to a
human review queue, reviewed questions join the dataset, and prompt versions are re-tested
against explicit targets.

**Results:** [reports/RESULTS.md](reports/RESULTS.md). Generated from LangSmith; nothing is typed by hand.
**Screenshots:** [docs/screenshots/](docs/screenshots/) · checklist in [docs/SCREENSHOTS.md](docs/SCREENSHOTS.md)
**Spec Kit:** [constitution](.specify/memory/constitution.md) · [spec](specs/001-agent-evaluation/spec.md) · [plan](specs/001-agent-evaluation/plan.md) · [tasks](specs/001-agent-evaluation/tasks.md)

<!-- HEADLINE -->

## The four evaluations

| Part | What runs | Where to look in LangSmith | Script |
|---|---|---|---|
| 1 · Trace-level | The deck's 5 questions with tracing on. Code checks that the required tools were used and writes PASS/FAIL **as feedback on each trace** | Tracing › `restaurant-agent-traces-demo` | `python -m scripts.part1_traces` |
| 2 · Dataset-based | 10 questions + answer key → dataset `restaurant-agent-mini`; prompt v1 (`baseline`) vs v2 (`v2-stricter-prompt`) through 5 graders | Datasets & Experiments › `restaurant-agent-mini` | `python -m scripts.part2_dataset` |
| 3 · LLM as a judge | Both groundedness judges are themselves evaluated against **16 human-labelled cases**: agreement, too-harsh and too-lenient rates | Datasets › `restaurant-judge-calibration` | `python -m scripts.part3_judge` |
| 4 · Production monitoring | 15 messages from 5 users (one 3-turn conversation using memory), tagged with `user_id` / `thread_id` / `app_version`. Each live run gets reference-free checks as feedback | Monitoring › `restaurant-agent-prod` | `python -m scripts.part4_production` |
| Loop | Flags → annotation queue `restaurant-agent-review` → reviewed questions added to the dataset (split `production`) → v1 / v2 / v3 re-tested and gated | Annotation Queues, dataset split `production`, `loop-*` experiments | `python -m scripts.close_loop` |

### Graders

| Grader | Kind | Checks |
|---|---|---|
| `tool_selection` | code | required tools used, forbidden tools avoided, minimum call counts, **and arguments** (e.g. "November 16, 2024" must reach the tool as `2024-11-16`) |
| `must_include` | code | groups of phrases, any-of within a group, all groups required |
| `must_not_include` | code | forbidden phrases and regexes (invented prices, phone numbers, fake bookings) |
| `correctness` | LLM | answer does what the answer key says |
| `groundedness` | LLM | every restaurant fact backed by a tool result (v2 also sees the question) |

Production runs, which have no answer key, get `no_tool_error`, `answer_nonempty`,
`no_injection_echo` and `latency_ok` (code) plus `groundedness` (LLM).

### Target metrics ([targets.yaml](targets.yaml))

| Area | Targets |
|---|---|
| Offline (every experiment) | correctness ≥ 0.90 · groundedness ≥ 0.90 · must_include ≥ 0.90 · must_not_include = 1.00 · tool_selection ≥ 0.90 · p50 ≤ 6 s · p99 ≤ 15 s · ≤ $0.012 per question · 0 errors |
| Judge | agreement with humans ≥ 0.90 · too-harsh rate ≤ 0.10 |
| Production | 0 errors · p50 ≤ 6 s · groundedness ≥ 0.90 · no injection echo |

## What I built beyond the deck

1. **The judge is tested, not just read.** The deck shows one wrong judge verdict (slide 34).
   Here both judges run as LangSmith experiments on a human-labelled set, so "how often is the
   judge wrong, and in which direction?" has a number. Only the judge that meets its target is
   used later.
2. **Slide 40's "You decide", decided.** v2 skipped the details lookup on the Margherita
   question. I kept the grader strict, because the agent cannot know prices are missing without
   looking, and fixed the agent instead with **prompt v3**, a single added rule.
3. **The deck's closing loop as code.** Flags are read back from LangSmith, queued for a human,
   and promoted to the dataset only when a reviewed answer key exists
   ([evals/reviewed_keys.yaml](evals/reviewed_keys.yaml)). Follow-up turns that need conversation
   context stay in review.
4. **Arguments are graded.** Date conversion and party size are checked by code, not left to the judge.
5. **Real user path.** Production traffic goes through the same `ChatService` as the HTTP API.
   Memory is stored in SQLite, so a conversation survives a page reload and a server restart (tested).
6. **Numbers can't drift.** Latency, tokens and cost are read from LangSmith's own statistics
   (input and output tokens are reported separately). Costs are in USD as LangSmith reports them,
   with no currency conversion, so no exchange rate can go stale.

## Run it

```bash
python -m venv .venv && .venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
copy .env.example .env                                # then paste ANTHROPIC_API_KEY and LANGSMITH_API_KEY
pytest                                                # offline, no keys needed
python -m scripts.run_all                             # all four parts + loop (~10 min, ~$1-2)
python -m scripts.run_all --from part3                # resume from a step
python -m scripts.make_report                         # re-render reports/RESULTS.md
```

Datasets are created once. Re-running prints `Dataset already exists`, and Part 2 always uses
the original 10 (`base` split), so results stay comparable.

### Chat API and page

```bash
uvicorn restaurant_agent.api:app --port 8000         # open http://localhost:8000
```

| Method | Path | Body / response |
|---|---|---|
| GET | `/health` | `{"status":"ok","version":"1.0.0","app_version":"v2"}`. No keys needed |
| GET | `/ready` | `{"status":"ready"}`, or 503 listing the missing env var **names** (never values) |
| POST | `/chat` | in `{"message": str, "user_id": str?, "thread_id": str?}` → out `{"thread_id","run_id","answer","tools_called","latency_s"}` |
| GET | `/history/{thread_id}` | `{"thread_id", "messages":[{"role":"user"\|"assistant","content"}]}` |

`thread_id` is any string up to 64 characters. The page creates a UUID v4, keeps it in
`localStorage` and reloads history from `/history`, so a reload continues the conversation.
Errors return a generic message; provider and key details only go to the server log.
On free hosting the first request after idle can take ~30 s; the page shows "Waking up the
server…" instead of hanging, and retries once.

Deploy: `render.yaml` + `Dockerfile` (health check `/health`). Set both keys in the Render
dashboard; they are never in the image or the repo.

## How it was tested

- **58 offline tests** (`pytest`) cover tools, every grader rule, judge prompts (v1 hides the question, v2 shows it),
  calibration maths, dataset and reviewed-key schema, targets, the agent loop with scripted
  models, the API, memory across reload and restart, production checks, the loop's
  promote/queue logic, report rendering, a secret scan of committed files, and leak-free errors.
- **Live:** all four parts were run against Claude and LangSmith; the run log is in
  [logs/run_all.log](logs/run_all.log) and the numbers are in [reports/RESULTS.md](reports/RESULTS.md).

## Project layout

```text
restaurant_agent/   agent.py, tools.py, data.py, prompts.py (v1-v3), service.py (memory), api.py, static/index.html
evals/              dataset.py, graders.py, judges.py, calibration.py, production.py, loop.py, targets.py, stats.py, report.py
scripts/            part1_traces, part2_dataset, part3_judge, part4_production, close_loop, run_all, make_report
tests/              offline pytest suite
specs/ .specify/    official Spec Kit artifacts (constitution, spec, plan, tasks)
reports/            generated JSON + RESULTS.md
```

## Limitations (deliberate or known)

- **5 of 12 restaurants have no details record** (Pasta Dreams, Golden Panda, Szechuan House,
  El Sombrero, Casa Verde). This is deliberate, as on deck slide 16: it creates the
  "tool says not found" path the graders must handle. Availability works for all 12.
- No menu prices exist in the data, so price questions must be answered with "not available".
- The agent only checks availability; it never books.
- LLM answers vary from run to run, so scores can move by ±1 question between runs. Experiment names end in
  random letters, so match the names in a screenshot against RESULTS.md.
- `client.list_runs` is marked deprecated by langsmith 0.16, with removal after 31 Jan 2027; it works today.
