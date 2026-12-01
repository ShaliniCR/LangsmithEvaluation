"""Run all four evaluations and the loop in order, then write reports/RESULTS.md.

Run:            python -m scripts.run_all
Resume from 3:  python -m scripts.run_all --from part3
"""

import argparse

from evals.report import write_markdown

STEPS = ["part1_traces", "part2_dataset", "part3_judge", "part4_production", "close_loop"]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", default="part1", help="step prefix to start from, e.g. part3")
    start = next(i for i, s in enumerate(STEPS) if s.startswith(ap.parse_args().start))
    import importlib

    for name in STEPS[start:]:
        print(f"\n===== {name} =====", flush=True)
        importlib.import_module(f"scripts.{name}").main()
    write_markdown()
