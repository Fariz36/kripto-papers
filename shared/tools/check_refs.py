#!/usr/bin/env python3
"""Check BibTeX entries for the IF4020 papers.

Checks:
  - required fields: author, title, year, and venue or publisher
  - a DOI or URL for every entry
  - an access date for every URL
  - the URL returns HTTP 200 (unless --offline)
  - the DOI resolves (unless --offline)

No third-party packages.

Usage:
  python3 shared/tools/check_refs.py --all
  python3 shared/tools/check_refs.py papers/01-browser-password-at-rest/refs.bib
  python3 shared/tools/check_refs.py --all --offline
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
PAPER_ROOT = HERE.parent.parent

REQUIRED = ["author", "title", "year"]
VENUE_FIELDS = ["journal", "booktitle", "publisher", "howpublished", "school", "institution", "organization"]

USER_AGENT = "Mozilla/5.0 (compatible; IF4020-ref-check/1.0; +https://github.com/)"


@dataclass
class Entry:
    key: str
    kind: str
    fields: Dict[str, str] = field(default_factory=dict)
    path: str = ""
    line: int = 0


def find_matching_brace(text: str, start: int) -> int:
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    return -1


def split_fields(body: str) -> List[str]:
    parts = []
    current = []
    depth = 0
    in_quote = False
    for char in body:
        if char == '"' and depth == 0:
            in_quote = not in_quote
        elif char == "{" and not in_quote:
            depth += 1
        elif char == "}" and not in_quote:
            depth -= 1
        if char == "," and depth == 0 and not in_quote:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    if current:
        parts.append("".join(current))
    return parts


def clean_value(value: str) -> str:
    value = value.strip().rstrip(",").strip()
    if value.startswith("{") and value.endswith("}"):
        value = value[1:-1]
    if value.startswith('"') and value.endswith('"'):
        value = value[1:-1]
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def parse_bib(path: Path) -> List[Entry]:
    text = path.read_text(encoding="utf-8", errors="replace")
    entries = []
    index = 0
    while True:
        match = re.search(r"@([a-zA-Z]+)\s*\{", text[index:])
        if not match:
            break
        kind = match.group(1).lower()
        start = index + match.start()
        brace_start = index + match.end() - 1
        end = find_matching_brace(text, brace_start)
        if end == -1:
            break
        body = text[brace_start + 1:end]
        line = text.count("\n", 0, start) + 1
        if kind not in {"comment", "string", "preamble"}:
            comma = body.find(",")
            if comma == -1:
                key = clean_value(body)
                fields_body = ""
            else:
                key = clean_value(body[:comma])
                fields_body = body[comma + 1:]
            fields = {}
            for chunk in split_fields(fields_body):
                if "=" not in chunk:
                    continue
                name, value = chunk.split("=", 1)
                name = name.strip().lower()
                if name:
                    fields[name] = clean_value(value)
            entries.append(Entry(key=key, kind=kind, fields=fields, path=str(path), line=line))
        index = end + 1
    return entries


def http_status(url: str, timeout: int) -> Tuple[Optional[int], str]:
    headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    last = (None, "unreachable")
    for method in ("HEAD", "GET"):
        try:
            request = urllib.request.Request(url, method=method, headers=headers)
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.status, response.geturl()
        except urllib.error.HTTPError as exc:
            last = (exc.code, "")
            # Some servers reject HEAD. Retry with GET before failing.
            if method == "HEAD":
                continue
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            last = (None, str(exc))
            if method == "HEAD":
                continue
    return last


def doi_status(doi: str, timeout: int) -> Tuple[str, str]:
    """Return (state, detail). State is ok, blocked, or fail."""
    doi = doi.strip()
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi)
    url = "https://doi.org/" + urllib.parse.quote(doi, safe="/")
    try:
        request = urllib.request.Request(url, method="GET", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status in {200, 301, 302}:
                return "ok", "resolves"
            return "fail", f"HTTP {response.status}"
    except urllib.error.HTTPError as exc:
        if exc.code in {403, 429}:
            return "blocked", f"HTTP {exc.code} from doi.org (manual check)"
        return "fail", f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001 - report any network failure
        return "fail", str(exc)


def check_entry(entry: Entry, offline: bool, timeout: int) -> List[Tuple[str, str]]:
    problems: List[Tuple[str, str]] = []
    for name in REQUIRED:
        if not entry.fields.get(name):
            problems.append(("error", f"missing field: {name}"))
    if not any(entry.fields.get(name) for name in VENUE_FIELDS):
        problems.append(("error", "missing venue or publisher"))

    url = entry.fields.get("url") or entry.fields.get("howpublished", "")
    if url.startswith("\\url{"):
        url = url[5:-1]
    doi = entry.fields.get("doi", "")
    if not doi and not url:
        problems.append(("error", "missing DOI and URL"))

    if url and not re.match(r"https?://", url):
        problems.append(("error", f"URL is not absolute: {url}"))
    if url and not entry.fields.get("urldate") and "accessed" not in entry.fields.get("note", "").lower():
        problems.append(("warn", "URL has no urldate or accessed note"))

    if not offline:
        if url:
            status, final = http_status(url, timeout)
            if status != 200:
                problems.append(("error", f"URL returned {status}: {url}"))
        if doi:
            state, detail = doi_status(doi, timeout)
            if state == "fail":
                problems.append(("error", f"DOI did not resolve: {doi} ({detail})"))
            elif state == "blocked":
                problems.append(("warn", f"DOI not checked: {doi} ({detail})"))
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="Check BibTeX entries for the papers.")
    parser.add_argument("bibs", nargs="*", help="BibTeX files to check.")
    parser.add_argument("--all", action="store_true", help="Check every refs.bib and shared/bib.")
    parser.add_argument("--offline", action="store_true", help="Skip URL and DOI checks.")
    parser.add_argument("--timeout", type=int, default=20, help="Network timeout in seconds.")
    parser.add_argument("--json", action="store_true", help="Print JSON.")
    args = parser.parse_args()

    paths: List[Path] = [Path(p) for p in args.bibs]
    if args.all or not paths:
        paths = sorted(PAPER_ROOT.glob("papers/*/refs.bib")) + sorted((PAPER_ROOT / "shared" / "bib").glob("*.bib"))

    entries: List[Entry] = []
    for path in paths:
        if path.exists():
            entries.extend(parse_bib(path))

    errors = 0
    warnings = 0
    rows = []
    for entry in entries:
        problems = check_entry(entry, args.offline, args.timeout)
        rows.append({
            "key": entry.key,
            "path": entry.path,
            "line": entry.line,
            "problems": [{"severity": s, "message": m} for s, m in problems],
        })
        errors += sum(1 for s, _ in problems if s == "error")
        warnings += sum(1 for s, _ in problems if s == "warn")

    if args.json:
        print(json.dumps({"entries": rows, "summary": {"entries": len(entries), "errors": errors, "warnings": warnings}}, indent=2))
    else:
        for row in rows:
            if not row["problems"]:
                continue
            print(f"\n{row['path']}:{row['line']}  @{row['key']}")
            for problem in row["problems"]:
                print(f"  {problem['severity'].upper():<5} {problem['message']}")
        print("\nSummary")
        print(f"  entries:  {len(entries)}")
        print(f"  errors:   {errors}")
        print(f"  warnings: {warnings}")
        if not entries:
            print("  note:     no entries found")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
