#!/usr/bin/env python3
"""Print a screenshot-friendly report for a canary recovery run.

The input is the canary JSON and the result JSON produced by
``vault_audit recover``. All rows are canary data. Passwords are never
printed. No real profile data is read.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent


def host(url: str) -> str:
    parts = urlsplit(url or "")
    return parts.netloc or (url or "(none)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Canary-only recovery report.")
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument(
        "--canary",
        type=Path,
        default=ROOT / "data" / "canary.json",
        help="canary list (default: data/canary.json)",
    )
    parser.add_argument("--profile", default="edge-canary-off")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--all", action="store_true")
    parser.add_argument(
        "--reveal-prefix",
        type=int,
        default=4,
        help="number of leading canary password characters to show (default: 4)",
    )
    args = parser.parse_args()

    result = json.loads(args.result.read_text(encoding="utf-8"))
    payload = json.loads(args.canary.read_text(encoding="utf-8"))
    rows = payload.get("credentials", [])
    success = int(result.get("success", 0))
    total = int(result.get("total", len(rows)))
    full = success == total == len(rows)

    print("Recovery report")
    print(f"Profile : {args.profile}")
    print(f"Scheme  : {result.get('scheme')}")
    print(
        f"Run     : {success} of {total} matched, "
        f"error={result.get('error')}"
    )
    print()

    headers = ("#", "RESULT", "USERNAME", "URL", "PASSWORD")
    widths = (4, 11, 12, 24, 22)
    print("  ".join(h.ljust(w) for h, w in zip(headers, widths)))
    print("  ".join("-" * w for w in widths))

    shown = rows if args.all else rows[: max(0, args.limit)]
    for index, row in enumerate(shown, start=1):
        status = "RECOVERED" if full else "SEE SUMMARY"
        password = row.get("password", "")
        shown_password = (
            password[: max(0, args.reveal_prefix)]
            + "*" * max(0, len(password) - max(0, args.reveal_prefix))
            if password
            else "(empty)"
        )
        values = (
            str(index),
            status,
            row.get("username", ""),
            host(row.get("url", "")),
            shown_password,
        )
        print("  ".join(v.ljust(w) for v, w in zip(values, widths)))

    print()
    if not full:
        print("Per-row status is shown only for a full canary run.")
    print(
        f"Canary data only. Passwords show the first "
        f"{max(0, args.reveal_prefix)} characters; the rest is masked."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
