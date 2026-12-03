"""Command line entry point for the browser store probe."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import canary, chromium, firefox, guard, report, runner


def _write_json(path: Path | None, payload: dict) -> None:
    text = json.dumps(payload, indent=2) + "\n"
    if path is None:
        print(text, end="")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _inspect(args: argparse.Namespace) -> int:
    try:
        profile = guard.resolve_profile(args.profile)
        if args.browser in {"chrome", "chromium", "edge", "brave"}:
            payload = chromium.inspect(profile).as_dict()
        elif args.browser == "firefox":
            payload = firefox.inspect(profile)
        else:
            raise ValueError(f"unknown browser: {args.browser}")
    except Exception as exc:  # noqa: BLE001 - report a clean JSON error
        payload = {"error": type(exc).__name__, "detail": str(exc)}
        _write_json(args.json_out, payload)
        return 1
    _write_json(args.json_out, payload)
    return 0


def _recover(args: argparse.Namespace) -> int:
    payload = runner.run(args.browser, args.profile, args.canary)
    _write_json(args.out, payload)
    if args.out:
        print(
            f"{payload['browser']}: {payload['success']}/{payload['total']} "
            f"scheme={payload['scheme']} error={payload['error']}"
        )
    return 0 if payload["error"] is None else 2


def _canary(args: argparse.Namespace) -> int:
    rows = canary.generate(args.seed, args.count)
    paths = canary.write_files(args.out, rows, args.seed)
    print(json.dumps({key: str(value) for key, value in paths.items()}, indent=2))
    return 0


def _demo(args: argparse.Namespace) -> int:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    key = bytes(range(32))
    nonce = b"0123456789ab"
    plaintext = b"canary-password"
    blob = b"v10" + nonce + AESGCM(key).encrypt(nonce, plaintext, None)
    recovered = chromium.decrypt_v10_blob(key, blob)
    ok = recovered == plaintext.decode()
    payload = {"ok": ok, "scheme": "v10", "note": "synthetic blob, no DPAPI"}
    _write_json(args.out, payload)
    print(f"demo: {'ok' if ok else 'FAILED'}")
    return 0 if ok else 1


def _pilot(args: argparse.Namespace) -> int:
    try:
        profile = guard.resolve_profile(args.profile)
        if args.browser not in {"chrome", "chromium", "edge", "brave"}:
            raise ValueError("pilot supports Chromium-based browsers only")
        payload = chromium.pilot(profile, own=args.i_own_this_profile)
    except Exception as exc:  # noqa: BLE001 - report a clean JSON error
        payload = {"error": type(exc).__name__, "detail": str(exc)}
        _write_json(args.out, payload)
        return 1
    _write_json(args.out, payload)
    print(
        f"{args.browser}: {payload.get('recovered', 0)} recovered, "
        f"{payload.get('empty', 0)} empty, {payload.get('failed', 0)} failed, "
        f"error={payload.get('error')}"
    )
    return 0 if payload.get("error") is None else 2


def _report(args: argparse.Namespace) -> int:
    results = report.load_results(args.raw)
    rows = report.summarize(results)
    out = args.out
    report.write_csv(rows, out / "recovery.csv")
    report.write_markdown(rows, out / "recovery.md")
    report.plot(rows, out.parent / "figures" / "recovery.pdf")
    print((out / "recovery.md").read_text(encoding="utf-8"))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Defensive browser store probe")
    sub = parser.add_subparsers(dest="command", required=True)

    canary_parser = sub.add_parser("canary", help="generate canary credentials")
    canary_parser.add_argument("--out", type=Path, default=Path("data"))
    canary_parser.add_argument("--seed", type=int, default=20261203)
    canary_parser.add_argument("--count", type=int, default=20)
    canary_parser.set_defaults(func=_canary)

    inspect_parser = sub.add_parser("inspect", help="report the protection scheme")
    inspect_parser.add_argument("--browser", required=True)
    inspect_parser.add_argument("--profile", required=True)
    inspect_parser.add_argument("--json-out", type=Path, default=None)
    inspect_parser.set_defaults(func=_inspect)

    recover_parser = sub.add_parser("recover", help="run one recovery attempt")
    recover_parser.add_argument("--browser", required=True)
    recover_parser.add_argument("--profile", required=True)
    recover_parser.add_argument("--canary", type=Path, required=True)
    recover_parser.add_argument("--out", type=Path, default=None)
    recover_parser.set_defaults(func=_recover)

    pilot_parser = sub.add_parser("pilot", help="count recoverable rows on an owned profile")
    pilot_parser.add_argument("--browser", required=True)
    pilot_parser.add_argument("--profile", required=True)
    pilot_parser.add_argument("--out", type=Path, default=None)
    pilot_parser.add_argument("--i-own-this-profile", action="store_true")
    pilot_parser.set_defaults(func=_pilot)

    demo_parser = sub.add_parser("demo", help="run the synthetic v10 check")
    demo_parser.add_argument("--out", type=Path, default=None)
    demo_parser.set_defaults(func=_demo)

    report_parser = sub.add_parser("report", help="summarize raw results")
    report_parser.add_argument("--raw", type=Path, default=Path("results/raw"))
    report_parser.add_argument("--out", type=Path, default=Path("results/processed"))
    report_parser.set_defaults(func=_report)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
