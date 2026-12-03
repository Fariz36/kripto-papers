"""Run one recovery attempt and return a JSON-ready result."""

from __future__ import annotations

import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import canary as canary_mod
from . import chromium, firefox, guard


def run(browser: str, profile: Path, canary_path: Path) -> dict:
    """Run one attempt against one profile."""
    resolved = guard.resolve_profile(profile)
    canaries = canary_mod.load(canary_path)
    started = time.perf_counter()

    try:
        if browser in {"chrome", "chromium", "edge", "brave"}:
            result = chromium.recover(resolved, canaries)
        elif browser == "firefox":
            result = firefox.recover(resolved, canaries)
        else:
            raise ValueError(f"unknown browser: {browser}")
    except Exception as exc:  # noqa: BLE001 - every run must produce a JSON record
        result = {
            "scheme": "unknown",
            "success": 0,
            "total": len(canaries),
            "first_s": None,
            "all_s": round(time.perf_counter() - started, 6),
            "files_read": [],
            "bytes_read": 0,
            "error": "exception",
            "detail": f"{type(exc).__name__}: {exc}",
        }

    wall = time.perf_counter() - started
    result.update(
        {
            "browser": browser,
            "profile": str(resolved),
            "canary": str(canary_path),
            "wall_s": round(wall, 6),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "python": sys.version.split()[0],
            "platform": platform.platform(),
        }
    )
    return result
