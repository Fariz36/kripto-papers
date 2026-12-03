"""Path guard for the browser store probe.

Every profile path must resolve inside ``VAULT_PROBE_ROOT``. This keeps the
harness on the defensive side: it cannot read a real user's browser profile by
accident.
"""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_ROOT = Path.cwd() / "profiles"


class GuardError(Exception):
    """Raised when a path is outside the test profile root."""


def profile_root() -> Path:
    return Path(os.environ.get("VAULT_PROBE_ROOT", DEFAULT_ROOT)).resolve()


def resolve_profile(path: str | Path) -> Path:
    """Resolve a profile path and refuse anything outside the root."""
    root = profile_root()
    candidate = Path(path).resolve()
    if candidate == root or root not in candidate.parents:
        raise GuardError(f"profile is outside {root}: {candidate}")
    if not candidate.exists():
        raise GuardError(f"profile does not exist: {candidate}")
    if not candidate.is_dir():
        raise GuardError(f"profile is not a directory: {candidate}")
    return candidate
