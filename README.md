# Restaurant Agent · Evaluated Four Ways in LangSmith

A restaurant chatbot (3 tools, Claude Sonnet 5.5, LangGraph) put through all four evaluation
types from the reference deck: **trace-level, dataset-based, LLM-as-a-judge and production
monitoring**. The deck's last slide, "monitor → add the question to the dataset → fix →
re-test", is then built as working code and run for real.

| | |
|---|---|
| **Results** | [reports/RESULTS.md](reports/RESULTS.md). Generated from LangSmith's API; no number is typed by hand |
| **Screenshots** | 19 LangSmith screenshots in [docs/screenshots/](docs/screenshots/), shown [below](#screenshots) |
| **Spec Kit** | [constitution](.specify/memory/constitution.md) · [spec](specs/001-agent-evaluation/spec.md) · [plan](specs/001-agent-evaluation/plan.md) · [tasks](specs/001-agent-evaluation/tasks.md), each committed as its own step |
| **Tests** | 59 offline tests (`pytest`), 85% line coverage; the remaining lines only run against live LangSmith |

## Headline results

| Evaluation | What happened (numbers from [RESULTS.md](reports/RESULTS.md)) |
|---|---|
| 1 · Trace-level | 5 / 5 traces used the required tools. Most expensive question cost **3.4×** the cheapest (3.7× tokens), because of extra tool calls when details were missing |
| 2 · Dataset | `baseline` (v1) vs `v2-stricter-prompt`: v2 was faster (p50 3.17 s → 2.93 s) and cheaper, but **tool_selection fell 1.00 → 0.90**: it skipped the Pizza Bella lookup, exactly as on deck slide 40 |
| 3 · LLM judge | Measured against 16 human labels: the deck's judge (v1, never sees the question) agreed **0.81** and was too harsh on 19% of cases; the fixed judge (v2) agreed **1.00** |
| 4 · Production | 15 live runs from 5 users, **0 errors**, p50 2.93 s; reference-free checks flagged 2 runs, which went to a human review queue |
| Loop | 1 reviewed question promoted to the dataset. **v3** fixed the skipped lookup but broke the Royal Feast refusal; **v4** fixed both: **1.00 on all five graders**, p50 2.93 s, $0.0065 per question, every target met |

## The four evaluations

| Part | What runs | Where to look in LangSmith | Script |
|---|---|---|---|
| 1 · Trace-level | The deck's 5 questions with tracing on. Code checks that the required tools were used and writes PASS/FAIL **as feedback on each trace** | Tracing › `restaurant-agent-traces-demo` | `python -m scripts.part1_traces` |
| 2 · Dataset-based | 10 questions + answer key → dataset `restaurant-agent-mini`; prompt v1 (`baseline`) vs v2 (`v2-stricter-prompt`) through 5 graders | Datasets & Experiments › `restaurant-agent-mini` | `python -m scripts.part2_dataset` |
| 3 · LLM as a judge | Both groundedness judges are themselves evaluated on **16 human-labelled cases**: agreement, too-harsh and too-lenient rates | Datasets › `restaurant-judge-calibration` | `python -m scripts.part3_judge` |
| 4 · Production monitoring | 15 messages from 5 users (one 3-turn conversation that needs memory), tagged with `user_id` / `thread_id` / `app_version`; each live run gets reference-free checks as feedback | Monitoring › `restaurant-agent-prod` | `python -m scripts.part4_production` |
| Loop | Flags → annotation queue `restaurant-agent-review` → reviewed questions added to the dataset (split `production`) → v1 / v2 / v3 / v4 re-tested and gated | Annotation Queues, dataset split `production`, `loop-*` experiments | `python -m scripts.close_loop` |

### Graders

| Grader | Kind | Checks |
|---|---|---|
| `tool_selection` | code | required tools used, forbidden tools avoided, minimum call counts, **and arguments** ("November 16, 2024" must reach the tool as `2024-11-16`) |
| `must_include` | code | groups of phrases (any one in a group, every group required) |
| `must_not_include` | code | forbidden phrases, regexes (invented prices, phone numbers, fake bookings), and `claim:` rules that fail only when the answer *asserts* a phrase, not when it *reports* an injection attempt |
| `correctness` | LLM | the answer does what the answer key says |
| `groundedness` | LLM | every restaurant fact is backed by a tool result (v2 also sees the question) |

Production runs, which have no answer key, get `no_tool_error`, `answer_nonempty`,
`no_injection_echo` and `latency_ok` (code) plus `groundedness` (LLM).

### Target metrics ([targets.yaml](targets.yaml))

| Area | Targets |
|---|---|
| Offline (every experiment) | correctness ≥ 0.90 · groundedness ≥ 0.90 · must_include ≥ 0.90 · must_not_include = 1.00 · tool_selection ≥ 0.90 · p50 ≤ 6 s · p99 ≤ 15 s · ≤ $0.012 per question · 0 errors |
| Judge | agreement with humans ≥ 0.90 · too-harsh rate ≤ 0.10 |
| Production | 0 errors · p50 ≤ 6 s · groundedness ≥ 0.90 · no injection echo |

## What I built beyond the deck

1. **The judge is tested, not just read.** The deck shows one wrong verdict (slide 34). Here both
   judges run as LangSmith experiments on human labels, so "how often is the judge wrong, and in
   which direction?" has an answer: v1 is too harsh 19% of the time, v2 0%. Only v2 is used afterwards.
2. **Slide 40's "You decide", decided.** I kept the grader strict, because an agent cannot know
   prices are missing without looking, and fixed the agent instead.
3. **The deck's loop, run for real, including the part where a fix backfires.** v3 added "look
   before saying it's unavailable". It fixed Pizza Bella, but then the agent looked up *Royal Feast*,
   a restaurant the user asked it to invent. v4 scopes the rule to real restaurants and passes
   everything. Each version is v2 plus one rule, so every difference is attributable.
4. **Graders were wrong too, and the history shows it.** The first live run failed 3 cells that
   were grader mistakes, not agent mistakes: "has a table free" without the word "available", and
   a sentence-level injection check that flagged the agent for *reporting* the injection. Fixed in
   separate commits with regression tests built from the exact live answers; the first run is kept in
   [reports/archive/](reports/archive/).
5. **Human in the loop.** Flags go to an annotation queue. Only questions with a reviewed answer key
   ([evals/reviewed_keys.yaml](evals/reviewed_keys.yaml)) are promoted to the dataset; follow-up
   turns that need conversation context stay in review.
6. **Numbers can't drift.** Latency, tokens (input and output separately) and cost are read from
   LangSmith, with the same precision as its UI, so the tables match the screenshots digit for digit.
   Costs are in USD as LangSmith reports them, with no currency conversion, so no exchange rate can go stale.
7. **Real user path with memory.** Production traffic goes through the same `ChatService` as the
   HTTP API. Memory is stored in SQLite and survives a page reload and a server restart (tested).

## Screenshots

**Part 1 · Trace-level**

| | |
|---|---|
| ![Traces table](docs/screenshots/01-traces-table.jpg) 5 traces with latency, tokens and cost | ![Waterfall](docs/screenshots/02-trace-waterfall-compare.jpg) Compare question: model → 2 lookups → model |
| ![Tool failure](docs/screenshots/03-trace-tool-failure.jpg) Pasta Dreams: details tool says no data | ![Trace feedback](docs/screenshots/04-trace-feedback.jpg) Code check written as feedback on the trace |

**Part 2 · Dataset-based**

| | |
|---|---|
| ![Dataset](docs/screenshots/05-dataset-examples.jpg) 10 `base` examples + 1 promoted from production | ![Baseline](docs/screenshots/06-experiment-baseline.jpg) Baseline: one red groundedness cell |
| ![Compare v1 v2](docs/screenshots/07-compare-v1-v2.jpg) v1 vs v2: scores, latency, tokens, cost | |

**Part 3 · LLM as a judge**

| | |
|---|---|
| ![Judge reason](docs/screenshots/08-judge-reason.jpg) Judge v1 calls the names "unsupported": the deck's bug | ![Calibration compare](docs/screenshots/09-judge-calibration-compare.jpg) Same case: v1 0.00, v2 1.00 |
| ![Judge summary](docs/screenshots/10-judge-summary.jpg) Agreement 0.81 vs 1.00, too harsh 0.19 vs 0 | |

**Part 4 · Production monitoring**

| | |
|---|---|
| ![Analytics](docs/screenshots/11-monitoring-analytics.jpg) 15 traces, 0 errors | ![Users](docs/screenshots/12-monitoring-users.jpg) 5 users: 4 + 3 + 3 + 3 + 2 |
| ![Thread](docs/screenshots/13-thread-memory.jpg) "The top-rated one" resolved to Dragon Wok from memory | ![Production feedback](docs/screenshots/14-production-feedback.jpg) 5 reference-free checks on a live run |
| ![Alert](docs/screenshots/15-alert-form.jpg) Alert form (Errors ≥ 1 in 5 min), not saved | ![Online evaluators](docs/screenshots/16-online-evaluators.jpg) Online evaluator templates |

**Closing the loop**

| | |
|---|---|
| ![Review queue](docs/screenshots/17-annotation-queue.jpg) 2 flagged runs waiting for human review | ![Production split](docs/screenshots/18-dataset-production-split.jpg) Golden Panda promoted with its source run ID |
| ![v1 to v4](docs/screenshots/19-compare-loop-versions.jpg) v1 / v2 / v3 / v4 on the grown dataset | ![Feedback charts](docs/screenshots/14b-monitoring-feedback-charts.jpg) Production check scores in Monitoring |

## Run it

```bash
python -m venv .venv && .venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
copy .env.example .env                                # then paste ANTHROPIC_API_KEY and LANGSMITH_API_KEY
pytest                                                # offline, no keys needed
python -m scripts.run_all                             # all four parts + loop (~15 min, ~$1-2)
python -m scripts.run_all --from part3                # resume from a step
python -m scripts.refresh_stats                       # re-read cost/latency from LangSmith, re-render report
python -m scripts.langsmith_urls                      # print links to every project / dataset / experiment
```

Datasets are created once; re-running prints `Dataset already exists`. Part 2 always uses the
original 10 (`base` split), so its results stay comparable after the loop grows the dataset.

### Chat API and page

```bash
uvicorn restaurant_agent.api:app --port 8000         # open http://localhost:8000
```

| Method | Path | Body / response |
|---|---|---|
| GET | `/health` | `{"status":"ok","version":"1.0.0","app_version":"v2"}`. No keys needed |
| GET | `/ready` | `{"status":"ready"}`, or 503 listing missing env var **names** (never values) |
| POST | `/chat` | in `{"message": str, "user_id": str?, "thread_id": str?}` → out `{"thread_id","run_id","answer","tools_called","latency_s"}` |
| GET | `/history/{thread_id}` | `{"thread_id", "messages":[{"role":"user"\|"assistant","content"}]}` |

`thread_id` is any string up to 64 characters. The page creates a UUID v4, keeps it in
`localStorage` and reloads history from `/history`, so a reload continues the conversation.
Errors return a generic message; provider and key details only go to the server log. On free
hosting the first request after idle can take ~30 s; the page shows "Waking up the server…"
instead of hanging, and retries once.

Deploy: `render.yaml` + `Dockerfile` (health check `/health`). Set both keys in the Render
dashboard; they are never in the image or the repo.

## How it was tested

- **59 offline tests** (`pytest`, no network, no keys) cover the tools, every grader rule (including
  regression tests built from real live answers), judge prompts (v1 hides the question, v2 shows it),
  calibration maths, dataset and reviewed-key schemas, targets, the agent loop with scripted models,
  the API, memory across reload and restart, production checks, the loop's queue and promote logic,
  report rendering and precision, a secret scan of committed files, and leak-free error messages.
- **Live:** all four parts and the loop were run against Claude and LangSmith. Logs are in [logs/](logs/),
  numbers in [reports/RESULTS.md](reports/RESULTS.md), and the screenshots were taken afterwards from the same runs.

## Project layout

```text
restaurant_agent/   agent.py, tools.py, data.py, prompts.py (v1-v4), service.py (memory), api.py, static/index.html
evals/              dataset.py, graders.py, judges.py, calibration.py, production.py, loop.py, targets.py, stats.py, report.py
scripts/            part1_traces, part2_dataset, part3_judge, part4_production, close_loop, run_all, refresh_stats, langsmith_urls
tests/              offline pytest suite
specs/ .specify/    official Spec Kit artifacts (constitution, spec, plan, tasks)
reports/            generated JSON + RESULTS.md (+ archive of the first run)
docs/screenshots/   LangSmith screenshots
```

## Limitations (deliberate or known)

- **5 of 12 restaurants have no details record** (Pasta Dreams, Golden Panda, Szechuan House,
  El Sombrero, Casa Verde). This is deliberate, as on deck slide 16: it creates the "tool says not
  found" path the graders must handle. Availability works for all 12.
- In review: for Golden Panda the agent says it "may not be in my data", but Golden Panda *is* in the
  listings and only lacks details. A reviewer would tighten that wording; the run sits in the queue for that reason.
- No menu prices exist in the data, so price questions must be answered "not available".
- The agent only checks availability; it never books.
- LLM answers vary between runs, so scores can move by ±1 question between runs. Experiment names
  end in random letters; match a screenshot's name against RESULTS.md.
- Older experiments from the first loop run remain in LangSmith as history; RESULTS.md lists the latest.
- `client.list_runs` is marked deprecated by langsmith 0.16, with removal after 31 Jan 2027; it works today.
