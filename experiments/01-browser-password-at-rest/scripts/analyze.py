#!/usr/bin/env python3
"""Build the paper table and figure from the raw JSON files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from vault_audit import report  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze the Paper 1 results.")
    parser.add_argument("--raw", type=Path, default=ROOT / "results" / "raw")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "processed")
    args = parser.parse_args()

    results = report.load_results(args.raw)
    rows = report.summarize(results)
    report.write_csv(rows, args.out / "recovery.csv")
    report.write_markdown(rows, args.out / "recovery.md")
    report.plot(rows, ROOT / "results" / "figures" / "recovery.pdf")
    print((args.out / "recovery.md").read_text(encoding="utf-8"))
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
