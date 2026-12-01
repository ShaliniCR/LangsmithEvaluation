"""Re-render reports/RESULTS.md from the saved JSON. Run: python -m scripts.make_report"""

from evals.report import write_markdown

if __name__ == "__main__":
    write_markdown()
