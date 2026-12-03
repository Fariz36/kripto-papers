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
        help="canary list for old result files (default: data/canary.json)",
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
    result_rows = result.get("rows")
    if isinstance(result_rows, list):
        canary_rows = []
    else:
        payload = json.loads(args.canary.read_text(encoding="utf-8"))
        result_rows = result.get("rows")
    success = int(result.get("success", 0))
    total = int(result.get("total", len(canary_rows)))
    full = success == total == len(canary_rows)
    matched = result.get("matched_usernames")
    matched_set = set(matched) if isinstance(matched, list) else None

    print("Recovery report")
    print(f"Profile : {args.profile}")
    print(f"Scheme  : {result.get('scheme')}")
    print(
        f"Run     : {success} of {total} matched, "
        f"error={result.get('error')}"
    )
    print()

    headers = ("#", "RESULT", "USERNAME", "URL", "PASSWORD")
    widths = (4, 14, 12, 24, 22)
    print("  ".join(h.ljust(w) for h, w in zip(headers, widths)))
    print("  ".join("-" * w for w in widths))

    if isinstance(result_rows, list):
        shown = result_rows if args.all else result_rows[: max(0, args.limit)]
        for index, row in enumerate(shown, start=1):
            status = "RECOVERED" if row.get("matched") else "NOT RECOVERED"
            prefix = row.get("password_prefix", "")
            shown_password = prefix + "*" * max(0, 20 - len(prefix)) if prefix else "(empty)"
            values = (
                str(index),
                status,
                row.get("username", ""),
                host(row.get("origin_url", "")),
                shown_password,
            )
            print("  ".join(v.ljust(w) for v, w in zip(values, widths)))
        source = "All columns come from the recovery result."
    else:
        shown = canary_rows if args.all else canary_rows[: max(0, args.limit)]
        for index, row in enumerate(shown, start=1):
            if matched_set is None:
                status = "RECOVERED" if full else "SEE SUMMARY"
            else:
                status = "RECOVERED" if row.get("username", "") in matched_set else "NOT RECOVERED"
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
        source = "Old result format: rows and passwords come from the canary list."

    print()
    print(source)
    print(
        f"Canary data only. Passwords show the first "
        f"{max(0, args.reveal_prefix)} characters; the rest is masked."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
