# Screenshot checklist

Take these **after** `python -m scripts.run_all` has finished, so every screenshot shows the
same runs as `reports/RESULTS.md`. Save each file in `docs/screenshots/` with the name
given; the README embeds them by these names.

| # | File | Where in LangSmith | What must be visible |
|---|---|---|---|
| **Part 1 · Trace-level** ||||
| 1 | `01-traces-table.png` | Tracing › `restaurant-agent-traces-demo` › Traces | 5 rows, Input, Output, Latency, Tokens, Cost columns (turn on with the Columns button) |
| 2 | `02-trace-waterfall-compare.png` | Click row "Compare Spice Palace…" › Waterfall | model → 2× get_restaurant_details → model |
| 3 | `03-trace-tool-failure.png` | Row "Tell me about Pasta Dreams" › Waterfall, click a get_restaurant_details step | Output `No details available` |
| 4 | `04-trace-feedback.png` | Any trace › Feedback tab | `required_tools_used` = 1 (code score) |
| **Part 2 · Dataset-based** ||||
| 5 | `05-dataset-examples.png` | Datasets & Experiments › `restaurant-agent-mini` › Examples | Inputs + Reference Outputs, split column |
| 6 | `06-experiment-baseline.png` | Experiments tab › `baseline-…` | 5 grader averages + red cells |
| 7 | `07-compare-v1-v2.png` | Tick `baseline-…` and `v2-stricter-prompt-…` › Compare › Charts | Feedback, latency, tokens, cost bars |
| **Part 3 · LLM as a judge** ||||
| 8 | `08-judge-reason.png` | `baseline-…` › a groundedness 0 row › Feedback | The judge's written reasoning |
| 9 | `09-judge-calibration-compare.png` | `restaurant-judge-calibration` › tick both judge experiments › Compare | `agrees_with_human` per case, judge v1 vs v2 |
| 10 | `10-judge-summary.png` | `restaurant-judge-calibration` › Experiments tab | `agreement`, `too_harsh_rate`, `too_lenient_rate` columns |
| **Part 4 · Production monitoring** ||||
| 11 | `11-monitoring-analytics.png` | Monitoring › `restaurant-agent-prod` › Analytics | Trace Count + Latency charts |
| 12 | `12-monitoring-users.png` | Monitoring › Users | asha 4, john 3, meera 3, ravi 3, kiran 2 |
| 13 | `13-thread-memory.png` | Tracing › `restaurant-agent-prod` › Threads › meera's thread | 3 turns; turn 2 answers "the top-rated one" |
| 14 | `14-production-feedback.png` | Monitoring › Feedback Scores (or a run's Feedback tab) | no_tool_error, groundedness, … |
| 15 | `15-alert-form.png` | Monitoring › + Alert | Form filled (e.g. Errors ≥ 1 in 5 min). Saving is optional |
| 16 | `16-online-evaluators.png` | Tracing › `restaurant-agent-prod` › Online Evaluators | Template list (deck slide 49) |
| **Closing the loop** ||||
| 17 | `17-annotation-queue.png` | Annotation Queues › `restaurant-agent-review` | Flagged production runs waiting for review |
| 18 | `18-dataset-production-split.png` | `restaurant-agent-mini` › Examples, filter split = production | Questions promoted from production |
| 19 | `19-compare-v1-v2-v3.png` | Tick `loop-v1`, `loop-v2`, `loop-v3-verify-rule` › Compare | Three versions on the grown dataset |

Tip: before each screenshot, check the experiment name in the screenshot matches the one in
`reports/RESULTS.md` (names end in random letters, so they differ between runs).
