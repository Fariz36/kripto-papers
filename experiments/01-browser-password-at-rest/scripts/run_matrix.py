#!/usr/bin/env python3
"""Run every cell in a matrix file, one subprocess per run."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from vault_audit.guard import resolve_profile  # noqa: E402


def check_closed(browser: str) -> list[str]:
    if sys.platform != "win32":
        return []
    names = {
        "chrome": ["chrome.exe"],
        "chromium": ["chrome.exe"],
        "edge": ["msedge.exe"],
        "brave": ["brave.exe"],
        "firefox": ["firefox.exe"],
    }.get(browser, [])
    found = []
    for name in names:
        proc = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {name}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if name.lower() in proc.stdout.lower():
            found.append(name)
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Paper 1 matrix.")
    parser.add_argument("--matrix", type=Path, default=ROOT / "matrices" / "windows.json")
    parser.add_argument("--root", type=Path, default=ROOT / "profiles")
    parser.add_argument("--canary", type=Path, default=ROOT / "data" / "canary.json")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "raw")
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-closed-check", action="store_true")
    args = parser.parse_args()

    matrix = json.loads(args.matrix.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    os.environ["VAULT_PROBE_ROOT"] = str(args.root.resolve())

    for cell in matrix["cells"]:
        profile = resolve_profile(args.root / cell["profile"])
        if not args.skip_closed_check and not args.dry_run:
            running = check_closed(cell["browser"])
            if running:
                print(f"stop: {cell['name']}: close {', '.join(running)} first")
                return 1
        for run in range(1, int(cell["runs"]) + 1):
            out = args.out / f"{cell['name']}-{run}.json"
            command = [
                args.python,
                "-m",
                "vault_audit",
                "recover",
                "--browser",
                cell["browser"],
                "--profile",
                str(profile),
                "--canary",
                str(args.canary),
                "--out",
                str(out),
            ]
            env = dict(os.environ)
            env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
            if args.dry_run:
                print(" ".join(command))
                continue
            proc = subprocess.run(command, env=env, check=False)
            if proc.returncode not in {0, 2}:
                print(f"fail: {cell['name']} run {run} (exit {proc.returncode})")
                return proc.returncode
            if out.exists():
                payload = json.loads(out.read_text(encoding="utf-8"))
                payload["cell"] = cell["name"]
                out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
