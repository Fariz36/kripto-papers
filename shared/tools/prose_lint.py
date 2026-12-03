#!/usr/bin/env python3
"""Prose linter for the IF4020 papers.

Checks the house rules in RULES.md:
  R3.2  sentence length
  R3.3  passive voice (warning)
  R3.13 paragraph length
  R3.14 "should"
  R4.1  banned words from shared/style/word-list.tsv
  R4.2  banned phrases from shared/style/banned-phrases.txt
  R4.8  em dash
  R5    readability report

No third-party packages. Python 3.8 or later.

Usage:
  python3 shared/tools/prose_lint.py papers/01-browser-password-at-rest
  python3 shared/tools/prose_lint.py --all
  python3 shared/tools/prose_lint.py --unslop shared/tools/unslop --all
  python3 shared/tools/prose_lint.py --json --all
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
PAPER_ROOT = HERE.parent.parent
STYLE_DIR = PAPER_ROOT / "shared" / "style"

MAX_SENTENCE = 25
HARD_SENTENCE = 30
MAX_CAPTION = 20
MAX_PARAGRAPH_SENTENCES = 6

SKIP_ENVS = {
    "equation", "equation*", "align", "align*", "eqnarray", "eqnarray*",
    "gather", "gather*", "multline", "multline*", "split", "cases",
    "algorithm", "algorithmic", "algorithm2e", "verbatim", "lstlisting",
    "tikzpicture", "tabular", "tabular*", "tabularx", "longtable", "array", "matrix",
    "bmatrix", "pmatrix", "vmatrix", "Vmatrix", "smallmatrix",
    "figure", "figure*", "table", "table*",
}

KEEP_COMMANDS = {
    "textbf", "textit", "textsl", "textsc", "texttt", "emph", "underline",
    "textrm", "textsf", "textnormal", "mbox", "hbox", "text",
}

DROP_COMMANDS = {
    "cite", "citep", "citet", "ref", "eqref", "autoref", "cref", "Cref",
    "label", "index", "footnote", "thanks", "url", "href", "includegraphics",
    "bibliography", "bibliographystyle", "input", "include", "vspace",
    "hspace", "smallskip", "medskip", "bigskip", "newline", "linebreak",
    "pagebreak", "noindent", "indent", "centering", "caption", "captionof",
    "begin", "end", "item", "documentclass", "usepackage", "newcommand",
    "renewcommand", "def", "let", "setlength", "addtolength", "phantom",
    "vphantom", "hphantom", "multicolumn", "multirow", "cline", "hline",
    "toprule", "midrule", "bottomrule", "cmidrule", "si", "num", "qty",
}

# Passive forms that are acceptable in academic prose.
PASSIVE_WHITELIST = [
    r"is based on", r"is defined as", r"is called", r"is shown in",
    r"is given by", r"is used to", r"is composed of", r"is denoted by",
    r"is described in", r"is listed in", r"is summarized in",
    r"is presented in", r"is compared with", r"is set to", r"is equal to",
    r"is expected to", r"is required to", r"is limited to", r"is applied to",
    r"is related to", r"is subject to", r"is known as", r"is written as",
    r"is expressed as", r"is measured in", r"is divided into",
]

PASSIVE_RE = re.compile(
    r"\b(?:am|is|are|was|were|be|been|being)\s+"
    r"(?:[a-z]+ed|done|made|shown|given|taken|written|built|held|found|"
    r"known|seen|used|sent|kept|left|run|set)\b",
    re.IGNORECASE,
)

NOMINALIZATION_RE = re.compile(
    r"\b(?:perform|performs|performed|conduct|conducts|conducted|"
    r"carry out|carries out|carried out|make|makes|made)\s+"
    r"(?:a|an|the)?\s*(?:[a-z]+(?:tion|ment|ance|ence|ency))\b",
    re.IGNORECASE,
)

ABBREVIATIONS = [
    "e.g.", "i.e.", "et al.", "Fig.", "Figs.", "Eq.", "Eqs.", "Sec.",
    "Secs.", "vs.", "cf.", "No.", "Nos.", "approx.", "resp.", "al.",
]

CAPTION_RE = re.compile(r"\\caption(?:of)?\s*\{", re.DOTALL)
TEX_COMMENT_RE = re.compile(r"(?<!\\)%.*$", re.MULTILINE)


@dataclass
class Finding:
    path: str
    line: int
    severity: str  # error or warn
    rule: str
    message: str

    def as_dict(self) -> dict:
        return {
            "path": self.path,
            "line": self.line,
            "severity": self.severity,
            "rule": self.rule,
            "message": self.message,
        }


@dataclass
class FileReport:
    path: str
    findings: List[Finding] = field(default_factory=list)
    sentences: int = 0
    words: int = 0
    long_sentences: int = 0
    paragraphs: int = 0
    flesch: float = 0.0


def load_word_list() -> List[Tuple[str, str, str, str]]:
    entries = []
    path = STYLE_DIR / "word-list.tsv"
    if not path.exists():
        return entries
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = raw.split("\t")
        if len(parts) < 4:
            continue
        avoid, use, severity, note = parts[0].strip(), parts[1].strip(), parts[2].strip(), parts[3].strip()
        if avoid:
            entries.append((avoid, use, severity, note))
    return entries


def load_phrase_list() -> List[Tuple[str, str, str]]:
    entries = []
    path = STYLE_DIR / "banned-phrases.txt"
    if not path.exists():
        return entries
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = raw.split("\t")
        if len(parts) < 3:
            continue
        severity, pattern, note = parts[0].strip(), parts[1].strip(), parts[2].strip()
        if pattern:
            entries.append((severity, pattern, note))
    return entries


def preserve_newlines(replacement: str, original: str) -> str:
    return replacement + ("\n" * original.count("\n"))


def mask_environments(text: str) -> str:
    """Replace math, algorithm, and table bodies with blank lines."""
    pattern = re.compile(
        r"\\begin\{(?P<env>[a-zA-Z*]+)\}(?P<body>.*?)\\end\{(?P=env)\}",
        re.DOTALL,
    )

    def repl(match: re.Match) -> str:
        env = match.group("env")
        if env in SKIP_ENVS:
            return preserve_newlines(" ", match.group(0))
        return match.group(0)

    previous = None
    while previous != text:
        previous = text
        text = pattern.sub(repl, text)
    return text


def extract_captions(text: str) -> List[Tuple[int, str]]:
    captions = []
    for match in CAPTION_RE.finditer(text):
        start = match.end()
        depth = 1
        i = start
        while i < len(text) and depth > 0:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        body = text[start:i - 1]
        line = text.count("\n", 0, match.start()) + 1
        captions.append((line, body))
    return captions


def strip_latex(text: str) -> str:
    """Return readable prose with the same number of lines as the input."""
    text = mask_environments(text)
    text = TEX_COMMENT_RE.sub("", text)
    # Remove author instructions. They are not paper prose.
    text = re.sub(r"\\todo\{[^{}]*\}", lambda m: preserve_newlines(" ", m.group(0)), text)
    text = text.replace("~", " ")
    text = text.replace("\\%", "%")
    text = text.replace("\\&", "&")
    text = text.replace("\\_", "_")

    # Keep the argument of formatting commands.
    def keep_repl(match: re.Match) -> str:
        return match.group(1)

    for cmd in KEEP_COMMANDS:
        text = re.sub(
            r"\\" + cmd + r"\*?\s*\{([^{}]*)\}",
            keep_repl,
            text,
        )

    # Remove commands that carry no prose.
    def drop_repl(match: re.Match) -> str:
        return preserve_newlines(" ", match.group(0))

    for cmd in DROP_COMMANDS:
        text = re.sub(
            r"\\" + cmd + r"\*?(?:\s*\[[^\]]*\])?(?:\s*\{[^{}]*\})?",
            drop_repl,
            text,
        )

    # Section headings are not sentences. Keep them on their own line.
    text = re.sub(
        r"\\(?:sub)*section\*?\s*\{([^{}]*)\}",
        lambda m: "\n" + m.group(1) + "\n",
        text,
    )
    text = re.sub(r"\\paragraph\*?\s*\{([^{}]*)\}", lambda m: "\n" + m.group(1) + ".\n", text)
    text = re.sub(r"\\item\b", "\n- ", text)

    # Remove any remaining command but keep its braced argument.
    text = re.sub(r"\\[a-zA-Z]+\*?(?:\s*\[[^\]]*\])?", " ", text)
    text = text.replace("{", " ").replace("}", " ")
    text = text.replace("---", " - ").replace("--", " - ")
    text = text.replace("``", '"').replace("''", '"')
    return text


def strip_markdown(text: str) -> str:
    text = re.sub(r"```.*?```", lambda m: preserve_newlines(" ", m.group(0)), text, flags=re.DOTALL)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text, flags=re.MULTILINE)
    return text


def protect_abbreviations(text: str) -> str:
    for abbr in ABBREVIATIONS:
        text = text.replace(abbr, abbr.replace(".", "\u2024"))
    # Protect decimals, versions, and DOIs.
    text = re.sub(r"(\d)\.(\d)", lambda m: m.group(1) + "\u2024" + m.group(2), text)
    text = re.sub(
        r"\b(v|version)\s*(\d)\.(\d)",
        lambda m: m.group(1) + " " + m.group(2) + "\u2024" + m.group(3),
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\b(doi|arXiv):\s*([^\s]+)", lambda m: m.group(1) + ": " + m.group(2).replace(".", "\u2024"), text, flags=re.IGNORECASE)
    return text


def restore_abbreviations(text: str) -> str:
    return text.replace("\u2024", ".")


def split_sentences(paragraph: str) -> List[str]:
    protected = protect_abbreviations(paragraph)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"(\[])", protected)
    return [restore_abbreviations(p).strip() for p in parts if p.strip()]


def word_count(sentence: str) -> int:
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-]*", sentence))


def syllable_count(word: str) -> int:
    word = word.lower()
    word = re.sub(r"[^a-z]", "", word)
    if not word:
        return 0
    groups = re.findall(r"[aeiouy]+", word)
    count = len(groups)
    if word.endswith("e") and not word.endswith(("le", "ee", "ye")) and count > 1:
        count -= 1
    return max(1, count)


def flesch_reading_ease(sentences: int, words: int, syllables: int) -> float:
    if sentences == 0 or words == 0:
        return 0.0
    return 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)


def sentence_exception(sentence: str, term: str) -> bool:
    """Allow a flagged term when the sentence supplies the required evidence."""
    low = sentence.lower()
    if term == "significant":
        return bool(re.search(r"(p\s*[<=]\s*0?\.\d+|95%\s*(ci|confidence)|statistically significant)", low))
    if term in {"optimal", "optimize", "optimizes"}:
        return bool(re.search(r"(proof|bound|minimum|maximum|minimax|optimum)", low))
    if term == "novel":
        return bool(re.search(r"(novelty|new\s+attack|new\s+measurement)", low))
    if term == "may":
        return bool(re.search(r"(may\s+be\s+(required|necessary)|may\s+not)", low))
    return False


def check_text(path: Path, raw: str, words: List[Tuple[str, str, str, str]],
               phrases: List[Tuple[str, str, str]]) -> FileReport:
    report = FileReport(path=str(path))
    is_tex = path.suffix.lower() == ".tex"
    text = strip_latex(raw) if is_tex else strip_markdown(raw)

    captions = extract_captions(raw) if is_tex else []
    caption_lines = {line for line, _ in captions}
    for line, body in captions:
        clean = strip_latex(body) if is_tex else body
        clean = " ".join(clean.split())
        count = word_count(clean)
        if count > MAX_CAPTION:
            report.findings.append(Finding(
                str(path), line, "warn", "R3.2",
                f"Caption has {count} words (max {MAX_CAPTION}): {clean[:90]}"
            ))

    lines = text.splitlines()
    paragraphs: List[Tuple[int, str]] = []
    current: List[str] = []
    current_start = 0
    for number, line in enumerate(lines, start=1):
        if line.strip():
            if not current:
                current_start = number
            current.append(line.strip())
        else:
            if current:
                paragraphs.append((current_start, " ".join(current)))
                current = []
    if current:
        paragraphs.append((current_start, " ".join(current)))

    total_sentences = 0
    total_words = 0
    total_syllables = 0
    long_sentences = 0
    report.paragraphs = len(paragraphs)

    for start_line, paragraph in paragraphs:
        if start_line in caption_lines:
            continue
        if paragraph.startswith("- "):
            continue
        sentences = split_sentences(paragraph)
        if not sentences:
            continue
        if len(sentences) > MAX_PARAGRAPH_SENTENCES:
            report.findings.append(Finding(
                str(path), start_line, "warn", "R3.13",
                f"Paragraph has {len(sentences)} sentences (max {MAX_PARAGRAPH_SENTENCES})"
            ))

        for sentence in sentences:
            count = word_count(sentence)
            if count == 0:
                continue
            total_sentences += 1
            total_words += count
            total_syllables += sum(syllable_count(w) for w in re.findall(r"[A-Za-z]+", sentence))
            if count > MAX_SENTENCE:
                long_sentences += 1
            if count > HARD_SENTENCE:
                report.findings.append(Finding(
                    str(path), start_line, "error", "R3.2",
                    f"Sentence has {count} words (max {HARD_SENTENCE}): {sentence[:110]}"
                ))
            elif count > MAX_SENTENCE:
                report.findings.append(Finding(
                    str(path), start_line, "warn", "R3.2",
                    f"Sentence has {count} words (max {MAX_SENTENCE}): {sentence[:110]}"
                ))

            low = sentence.lower()
            for avoid, use, severity, note in words:
                if not avoid:
                    continue
                pattern = r"(?<![A-Za-z])" + re.escape(avoid) + r"(?![A-Za-z])"
                if re.search(pattern, sentence, flags=re.IGNORECASE):
                    if sentence_exception(sentence, avoid.lower()):
                        continue
                    replacement = f" -> {use}" if use else ""
                    report.findings.append(Finding(
                        str(path), start_line, severity, "R4.1",
                        f"\"{avoid}\"{replacement} ({note})"
                    ))

            for severity, pattern, note in phrases:
                try:
                    if re.search(pattern, sentence, flags=re.IGNORECASE):
                        report.findings.append(Finding(
                            str(path), start_line, severity, "R4.2",
                            f"Banned phrase /{pattern}/ ({note})"
                        ))
                except re.error:
                    continue

            if PASSIVE_RE.search(sentence) and not any(
                re.search(p, sentence, flags=re.IGNORECASE) for p in PASSIVE_WHITELIST
            ):
                report.findings.append(Finding(
                    str(path), start_line, "warn", "R3.3",
                    f"Possible passive voice: {sentence[:110]}"
                ))

            if NOMINALIZATION_RE.search(sentence):
                report.findings.append(Finding(
                    str(path), start_line, "warn", "R4.9",
                    f"Nominalization after a light verb: {sentence[:110]}"
                ))

            if re.search(r"\bshould\b", sentence, flags=re.IGNORECASE):
                report.findings.append(Finding(
                    str(path), start_line, "error", "R3.14",
                    f"\"should\" hides a decision: {sentence[:110]}"
                ))

            if "\u2014" in sentence or "---" in sentence:
                report.findings.append(Finding(
                    str(path), start_line, "error", "R4.8",
                    f"Em dash found: {sentence[:110]}"
                ))

            if "&" in sentence and is_tex:
                report.findings.append(Finding(
                    str(path), start_line, "error", "R3.15",
                    "\"&\" in body text"
                ))

    report.sentences = total_sentences
    report.words = total_words
    report.long_sentences = long_sentences
    report.flesch = round(flesch_reading_ease(total_sentences, total_words, total_syllables), 1)
    return report


def run_unslop(unslop_dir: Path, text: str) -> dict:
    result = {"banned_phrase": None, "structure": None, "error": None}
    scanners = {
        "banned_phrase": unslop_dir / "scripts" / "banned_phrase_scan.py",
        "structure": unslop_dir / "scripts" / "structure_scan.py",
    }
    for name, script in scanners.items():
        if not script.exists():
            result["error"] = f"missing scanner: {script}"
            continue
        try:
            proc = subprocess.run(
                [sys.executable, str(script)],
                input=text,
                text=True,
                capture_output=True,
                timeout=60,
            )
            payload = proc.stdout.strip()
            result[name] = json.loads(payload) if payload else None
        except (subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
            result[name] = {"error": str(exc)}
    return result


def iter_targets(roots: Iterable[Path]) -> Iterable[Path]:
    for root in roots:
        if root.is_file():
            if root.suffix.lower() in {".tex", ".md"} and root.name not in {"RULES.md"}:
                yield root
            continue
        for path in sorted(root.rglob("*")):
            if path.suffix.lower() not in {".tex", ".md"}:
                continue
            if "build" in path.parts or "node_modules" in path.parts:
                continue
            if path.name in {"RULES.md", "ste100.md", "README.md", "PLAN.md", "metadata.tex", "main.tex"}:
                continue
            if "figures" in path.parts:
                continue
            if path.suffix.lower() == ".md" and "papers" in path.parts:
                continue
            yield path


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint the paper prose against the house rules.")
    parser.add_argument("paths", nargs="*", help="Files or directories to check.")
    parser.add_argument("--all", action="store_true", help="Check every paper and shared text.")
    parser.add_argument("--unslop", type=Path, default=None, help="Path to the unslop repository.")
    parser.add_argument("--json", action="store_true", help="Print JSON.")
    args = parser.parse_args()

    roots = [Path(p) for p in args.paths]
    if args.all or not roots:
        roots = [PAPER_ROOT / "papers"]

    words = load_word_list()
    phrases = load_phrase_list()
    reports: List[FileReport] = []

    for path in iter_targets(roots):
        try:
            raw = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if "% style-exception" in raw:
            raw = "\n".join(
                line if "% style-exception" not in line else ""
                for line in raw.splitlines()
            )
        reports.append(check_text(path, raw, words, phrases))

    all_findings = [f for r in reports for f in r.findings]
    errors = [f for f in all_findings if f.severity == "error"]
    warnings = [f for f in all_findings if f.severity == "warn"]

    unslop_result = None
    if args.unslop:
        combined = "\n\n".join(
            strip_latex(p.read_text(encoding="utf-8")) if p.suffix.lower() == ".tex" else p.read_text(encoding="utf-8")
            for p in iter_targets(roots)
        )
        unslop_result = run_unslop(args.unslop, combined)

    if args.json:
        payload = {
            "files": [
                {
                    "path": r.path,
                    "sentences": r.sentences,
                    "words": r.words,
                    "paragraphs": r.paragraphs,
                    "long_sentences": r.long_sentences,
                    "flesch": r.flesch,
                    "findings": [f.as_dict() for f in r.findings],
                }
                for r in reports
            ],
            "summary": {
                "files": len(reports),
                "errors": len(errors),
                "warnings": len(warnings),
            },
            "unslop": unslop_result,
        }
        print(json.dumps(payload, indent=2))
    else:
        for report in reports:
            if not report.findings:
                continue
            print(f"\n{report.path}")
            for finding in sorted(report.findings, key=lambda f: (f.line, f.severity)):
                print(f"  L{finding.line:<4} {finding.severity.upper():<5} {finding.rule:<6} {finding.message}")
        print("\nSummary")
        print(f"  files:    {len(reports)}")
        print(f"  errors:   {len(errors)}")
        print(f"  warnings: {len(warnings)}")
        total_sentences = sum(r.sentences for r in reports)
        total_words = sum(r.words for r in reports)
        if total_sentences:
            print(f"  sentences:{total_sentences:>6}")
            print(f"  words:    {total_words:>6}")
            print(f"  avg len:  {total_words / total_sentences:.1f} words")
            print(f"  Flesch:   {sum(r.flesch for r in reports) / len(reports):.1f}")
            print(f"  long:     {sum(r.long_sentences for r in reports)} sentences over {MAX_SENTENCE} words")
        if unslop_result:
            print("\nUnslop")
            for name, payload in unslop_result.items():
                if not payload:
                    continue
                if name == "error":
                    print(f"  {payload}")
                    continue
                print(f"  {name}: {json.dumps(payload)[:300]}")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
