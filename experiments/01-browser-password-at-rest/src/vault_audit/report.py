"""Turn raw run files into the table and figure used by the paper."""

from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path


def load_results(raw_dir: Path) -> list[dict]:
    rows = []
    for path in sorted(raw_dir.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        payload.setdefault("cell", path.stem.rsplit("-", 1)[0])
        rows.append(payload)
    return rows


def _median(values: list[float]) -> float | None:
    return round(statistics.median(values), 6) if values else None


def summarize(results: list[dict]) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for result in results:
        groups.setdefault(result.get("cell", "unknown"), []).append(result)

    rows = []
    for cell, group in sorted(groups.items()):
        first = [r["first_s"] for r in group if r.get("first_s") is not None]
        all_time = [r["all_s"] for r in group if r.get("all_s") is not None]
        successes = sum(int(r.get("success", 0)) for r in group)
        totals = sum(int(r.get("total", 0)) for r in group)
        errors = sorted({r.get("error") for r in group if r.get("error")})
        rows.append(
            {
                "cell": cell,
                "runs": len(group),
                "success": successes,
                "total": totals,
                "success_rate": round(successes / totals, 4) if totals else 0.0,
                "first_s_median": _median(first),
                "all_s_median": _median(all_time),
                "errors": ";".join(errors),
            }
        )
    return rows


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "| Cell | Runs | Success | Total | Rate | First (s) | All (s) | Errors |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            "| {cell} | {runs} | {success} | {total} | {rate:.1%} | {first} | {last} | {errors} |".format(
                cell=row["cell"],
                runs=row["runs"],
                success=row["success"],
                total=row["total"],
                rate=row["success_rate"],
                first="-" if row["first_s_median"] is None else row["first_s_median"],
                last="-" if row["all_s_median"] is None else row["all_s_median"],
                errors=row["errors"],
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def plot(rows: list[dict], path: Path) -> bool:
    """Write a small bar chart. Return False if matplotlib is unavailable."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False

    if not rows:
        return False

    labels = [row["cell"] for row in rows]
    rates = [row["success_rate"] * 100 for row in rows]
    fig, ax = plt.subplots(figsize=(6.0, 2.6))
    colors = ["#0072B2" if rate > 0 else "#D55E00" for rate in rates]
    ax.bar(labels, rates, color=colors, width=0.6)
    ax.set_ylabel("Recovered credentials (%)")
    ax.set_ylim(0, 105)
    ax.tick_params(axis="x", rotation=20)
    for index, rate in enumerate(rates):
        ax.text(index, rate + 2, f"{rate:.0f}%", ha="center", fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return True
