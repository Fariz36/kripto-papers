"""Generate reproducible canary credentials for the test profile."""

from __future__ import annotations

import csv
import json
import random
import string
from dataclasses import asdict, dataclass
from pathlib import Path

DEFAULT_URL = "http://127.0.0.1:8000/"
ALPHABET = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"


@dataclass(frozen=True)
class Canary:
    username: str
    password: str
    url: str = DEFAULT_URL


def generate(seed: int, count: int = 20) -> list[Canary]:
    """Return ``count`` canary credentials. The same seed gives the same list."""
    rng = random.Random(seed)
    rows: list[Canary] = []
    for index in range(1, count + 1):
        password = "".join(rng.choice(ALPHABET) for _ in range(20))
        rows.append(Canary(username=f"canary{index:02d}", password=password))
    return rows


def write_files(out_dir: Path, canaries: list[Canary], seed: int) -> dict[str, Path]:
    """Write the Chrome CSV, the Firefox CSV, and the verification JSON."""
    out_dir.mkdir(parents=True, exist_ok=True)
    chrome_csv = out_dir / "canary-chrome.csv"
    firefox_csv = out_dir / "canary-firefox.csv"
    canary_json = out_dir / "canary.json"

    with chrome_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["name", "url", "username", "password"])
        for row in canaries:
            writer.writerow([row.username, row.url, row.username, row.password])

    with firefox_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["url", "username", "password"])
        for row in canaries:
            writer.writerow([row.url, row.username, row.password])

    payload = {
        "seed": seed,
        "url": DEFAULT_URL,
        "count": len(canaries),
        "credentials": [asdict(row) for row in canaries],
    }
    canary_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {
        "chrome_csv": chrome_csv,
        "firefox_csv": firefox_csv,
        "canary_json": canary_json,
    }


def load(path: Path) -> dict[str, str]:
    """Load the verification list as ``username -> password``."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload.get("credentials", [])
    return {row["username"]: row["password"] for row in rows}
