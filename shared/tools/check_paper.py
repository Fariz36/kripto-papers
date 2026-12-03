#!/usr/bin/env python3
"""Check one paper against the format rules in RULES.md.

Checks the LaTeX source and, when a PDF is given, the built PDF.

Usage:
  python3 shared/tools/check_paper.py papers/01-browser-password-at-rest/main.tex
  python3 shared/tools/check_paper.py papers/01-browser-password-at-rest/main.tex --pdf build/p1.pdf
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

FOOTER = "Makalah IF4020 Kriptografi, Semester I Tahun 2026/2027"
PLACEHOLDERS = [
    "Nama Lengkap", "1352XXXX", "alamat.aktif@gmail.com", "Judul Makalah",
    "TODO", "FIXME", "XXX", "PLACEHOLDER", "Lorem ipsum",
]

LIGATURES = {
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl",
    "\ufb03": "ffi", "\ufb04": "ffl",
}


def resolve_inputs(path: Path, seen=None) -> str:
    """Read a .tex file and replace \\input{...} with the target file."""
    if seen is None:
        seen = set()
    path = path.resolve()
    if path in seen or not path.exists():
        return ""
    seen.add(path)
    text = path.read_text(encoding="utf-8", errors="replace")

    def repl(match: re.Match) -> str:
        target = match.group(1).strip()
        if not target.endswith(".tex"):
            target += ".tex"
        candidate = (path.parent / target).resolve()
        return resolve_inputs(candidate, seen)

    return re.sub(r"\\(?:input|include)\s*\{([^{}]+)\}", repl, text)


def strip_tex(text: str) -> str:
    text = re.sub(r"(?<!\\)%.*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"\$[^$]*\$", " ", text)
    text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})?", " ", text)
    text = text.replace("{", " ").replace("}", " ")
    return re.sub(r"\s+", " ", text).strip()


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-]*", text))


def extract_env(text: str, name: str) -> str:
    match = re.search(r"\\begin\{" + re.escape(name) + r"\}(.*?)\\end\{" + re.escape(name) + r"\}", text, re.DOTALL)
    return match.group(1) if match else ""


def run(command: List[str]) -> Tuple[int, str]:
    try:
        proc = subprocess.run(command, capture_output=True, text=True, timeout=60)
        return proc.returncode, proc.stdout + proc.stderr
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return 127, str(exc)


def normalize_pdf_text(text: str) -> str:
    for ligature, replacement in LIGATURES.items():
        text = text.replace(ligature, replacement)
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description="Check one paper for format problems.")
    parser.add_argument("tex", type=Path, help="Path to main.tex")
    parser.add_argument("--pdf", type=Path, default=None, help="Path to the built PDF")
    parser.add_argument("--min-pages", type=int, default=6)
    parser.add_argument("--max-pages", type=int, default=10)
    args = parser.parse_args()

    problems: List[Tuple[str, str]] = []
    if not args.tex.exists():
        print(f"error: {args.tex} does not exist")
        return 1

    paper_dir = args.tex.parent
    source = resolve_inputs(args.tex)
    all_tex = "\n".join(
        path.read_text(encoding="utf-8", errors="replace")
        for path in sorted(paper_dir.rglob("*.tex"))
    )

    abstract = strip_tex(extract_env(source, "abstract"))
    keywords = strip_tex(extract_env(source, "IEEEkeywords"))

    abstract_words = word_count(abstract)
    if not 150 <= abstract_words <= 250:
        problems.append(("error", f"abstract has {abstract_words} words (target 150-250)"))
    if not 4 <= len([k for k in keywords.split(",") if k.strip()]) <= 6:
        problems.append(("error", f"keywords: {keywords!r} (target 4-6, comma separated)"))

    if "@std.stei.itb.ac.id" not in all_tex:
        problems.append(("error", "missing @std.stei.itb.ac.id email"))
    if "@gmail.com" not in all_tex:
        problems.append(("error", "missing @gmail.com email"))

    for placeholder in PLACEHOLDERS:
        if placeholder in all_tex:
            problems.append(("error", f"placeholder left in source: {placeholder!r}"))

    if len(re.findall(r"\\cite\{", source)) < 3:
        problems.append(("warn", "fewer than three citations"))
    if "\\label{" not in source:
        problems.append(("warn", "no labels in the source"))
    if "\\begin{figure" not in source and "\\begin{table" not in source:
        problems.append(("warn", "no figures or tables"))

    sections = re.findall(r"\\section\{([^{}]*)\}", source)
    expected = ["Introduction", "Background", "Design", "Results", "Conclusion"]
    for name in expected:
        if not any(name.lower() in section.lower() for section in sections):
            problems.append(("warn", f"missing expected section: {name}"))

    if args.pdf:
        if not args.pdf.exists():
            problems.append(("error", f"PDF not found: {args.pdf}"))
        else:
            if shutil.which("pdfinfo"):
                code, out = run(["pdfinfo", str(args.pdf)])
                if code == 0:
                    match = re.search(r"Pages:\s+(\d+)", out)
                    if match:
                        pages = int(match.group(1))
                        if not args.min_pages <= pages <= args.max_pages:
                            problems.append(("error", f"PDF has {pages} pages (target {args.min_pages}-{args.max_pages})"))
                else:
                    problems.append(("warn", f"pdfinfo failed: {out[:120]}"))
            if shutil.which("pdftotext"):
                code, out = run(["pdftotext", str(args.pdf), "-"])
                if code == 0:
                    flat = normalize_pdf_text(re.sub(r"\s+", " ", out))
                    if FOOTER not in flat and "Makalah IF4020" not in flat:
                        problems.append(("error", "footer text not found in PDF"))
                    compact = re.sub(r"\s+", "", flat).upper()
                    if "REFERENCES" not in compact:
                        problems.append(("warn", "REFERENCES heading not found in PDF"))
                    if "PERNYATAAN" not in compact:
                        problems.append(("warn", "PERNYATAAN statement not found in PDF"))
                else:
                    problems.append(("warn", f"pdftotext failed: {out[:120]}"))

    errors = [p for p in problems if p[0] == "error"]
    warnings = [p for p in problems if p[0] == "warn"]
    for severity, message in problems:
        print(f"{severity.upper():<5} {message}")
    print(f"\nSummary: {len(errors)} errors, {len(warnings)} warnings")
    print(f"Abstract: {abstract_words} words")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
