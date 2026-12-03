"""Chromium password store: inspect the protection and recover v10 rows.

The v20 path is deliberately not implemented. When the store is protected by
App-Bound Encryption, the harness stops and records ``blocked_by_abe``.
"""

from __future__ import annotations

import base64
import json
import sqlite3
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from . import dpapi


class ChromiumError(Exception):
    """Raised when the store cannot be read or decrypted."""


@dataclass
class Protection:
    scheme: str
    abe_key_present: bool
    dpapi_key_present: bool
    v10_rows: int
    v20_rows: int
    other_rows: int
    prefix_counts: dict[str, int]
    local_state: str
    login_db: str

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class LoginRow:
    origin: str
    username: str
    blob: bytes
    prefix: str


def _paths(profile: Path) -> tuple[Path, Path]:
    """Find ``Local State`` and ``Login Data`` for two common layouts.

    A dedicated profile created with ``--user-data-dir`` keeps ``Local State``
    at its root. An installed browser keeps ``Local State`` in ``User Data``
    and the database in ``User Data/Default``. Accept either path.
    """
    roots = [profile]
    if not (profile / "Local State").exists() and (profile.parent / "Local State").exists():
        roots.insert(0, profile.parent)

    for root in roots:
        local_state = root / "Local State"
        candidates = [root / "Default" / "Login Data"]
        candidates.extend(sorted(root.glob("*/Login Data")))
        login_db = next((path for path in candidates if path.exists()), candidates[0])
        if local_state.exists() or login_db.exists():
            return local_state, login_db

    return profile / "Local State", profile / "Default" / "Login Data"


def _read_state(profile: Path) -> tuple[dict, Path, Path]:
    local_state, login_db = _paths(profile)
    if not local_state.exists():
        raise ChromiumError(f"Local State not found in {profile}")
    state = json.loads(local_state.read_text(encoding="utf-8"))
    return state, local_state, login_db


def _sqlite_uri(path: Path) -> str:
    return path.resolve().as_uri() + "?mode=ro"


def read_logins(path: Path) -> list[LoginRow]:
    """Read rows from a copy of ``Login Data`` so the browser lock does not matter."""
    if not path.exists():
        raise ChromiumError(f"Login Data not found: {path}")

    with tempfile.TemporaryDirectory(prefix="vault-audit-") as tmp:
        copy = Path(tmp) / "Login Data"
        source = sqlite3.connect(_sqlite_uri(path), uri=True)
        target = sqlite3.connect(copy)
        try:
            source.backup(target)
        finally:
            source.close()
            target.close()

        connection = sqlite3.connect(_sqlite_uri(copy), uri=True)
        try:
            rows: list[LoginRow] = []
            query = "SELECT origin_url, username_value, password_value FROM logins"
            for origin, username, blob in connection.execute(query):
                value = bytes(blob or b"")
                prefix = value[:3].decode("ascii", "replace") if len(value) >= 3 else ""
                rows.append(LoginRow(origin or "", username or "", value, prefix))
            return rows
        finally:
            connection.close()


def inspect(profile: Path) -> Protection:
    """Report the scheme that the stored rows use."""
    state, local_state, login_db = _read_state(profile)
    os_crypt = state.get("os_crypt", {})
    rows = read_logins(login_db)
    v10 = sum(1 for row in rows if row.prefix == "v10")
    v20 = sum(1 for row in rows if row.prefix == "v20")
    other = len(rows) - v10 - v20
    prefix_counts: dict[str, int] = {}
    for row in rows:
        key = row.prefix or "empty"
        prefix_counts[key] = prefix_counts.get(key, 0) + 1

    if v10 and v20:
        scheme = "mixed"
    elif v20:
        scheme = "abe"
    elif v10:
        scheme = "dpapi"
    else:
        scheme = "empty"

    return Protection(
        scheme=scheme,
        abe_key_present=bool(os_crypt.get("app_bound_encrypted_key")),
        dpapi_key_present=bool(os_crypt.get("encrypted_key")),
        v10_rows=v10,
        v20_rows=v20,
        other_rows=other,
        prefix_counts=prefix_counts,
        local_state=str(local_state),
        login_db=str(login_db),
    )


def load_dpapi_key(profile: Path) -> bytes:
    """Unwrap the AES key that Chrome stored under ``os_crypt.encrypted_key``."""
    state, _, _ = _read_state(profile)
    encoded = state.get("os_crypt", {}).get("encrypted_key")
    if not encoded:
        raise ChromiumError("os_crypt.encrypted_key is missing")
    try:
        blob = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        raise ChromiumError("invalid base64 in encrypted_key") from exc
    if not blob.startswith(b"DPAPI"):
        raise ChromiumError("unexpected DPAPI key prefix")
    return dpapi.unprotect(blob[5:])


def decrypt_v10_blob(key: bytes, blob: bytes) -> str:
    """Decrypt a ``v10`` blob: 3-byte prefix, 12-byte nonce, ciphertext, tag."""
    if not blob.startswith(b"v10"):
        raise ChromiumError("not a v10 blob")
    payload = blob[3:]
    if len(payload) < 12 + 16:
        raise ChromiumError("v10 blob is too short")
    nonce, ciphertext = payload[:12], payload[12:]
    try:
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, None)
    except Exception as exc:  # noqa: BLE001 - report a single error type
        raise ChromiumError("AES-GCM decryption failed") from exc
    return plaintext.decode("utf-8", errors="replace")


def decrypt_v11_blob(blob: bytes) -> str:
    """Decrypt a legacy ``v11`` blob, which DPAPI protects directly."""
    if not blob.startswith(b"v11"):
        raise ChromiumError("not a v11 blob")
    return dpapi.unprotect(blob[3:]).decode("utf-8", errors="replace")


def recover(profile: Path, canary: dict[str, str]) -> dict:
    """Try the file-copy path. Return counts and timings, never plaintext."""
    started = time.perf_counter()
    protection = inspect(profile)
    files = [Path(protection.local_state), Path(protection.login_db)]
    result = {
        "scheme": protection.scheme,
        "success": 0,
        "total": len(canary),
        "first_s": None,
        "all_s": None,
        "files_read": [str(path) for path in files],
        "bytes_read": sum(path.stat().st_size for path in files if path.exists()),
        "error": None,
        "v10_rows": protection.v10_rows,
        "v20_rows": protection.v20_rows,
        "prefix_counts": protection.prefix_counts,
        "matched_usernames": [],
        "rows": [],
    }

    if protection.scheme == "abe":
        result["error"] = "blocked_by_abe"
        result["all_s"] = round(time.perf_counter() - started, 6)
        return result
    if protection.scheme == "mixed":
        result["error"] = "blocked_by_abe"
        result["all_s"] = round(time.perf_counter() - started, 6)
        return result
    if protection.scheme != "dpapi":
        result["error"] = f"unsupported_scheme:{protection.scheme}"
        result["all_s"] = round(time.perf_counter() - started, 6)
        return result

    try:
        rows = read_logins(Path(protection.login_db))
    except ChromiumError as exc:
        result["error"] = "read_failed"
        result["detail"] = str(exc)
        result["all_s"] = round(time.perf_counter() - started, 6)
        return result

    present = {row.username for row in rows if row.username}
    missing = set(canary) - present
    extra = present - set(canary)
    if missing or extra:
        result["error"] = "profile_not_canary"
        result["missing_canaries"] = len(missing)
        result["extra_rows"] = len(extra)
        result["all_s"] = round(time.perf_counter() - started, 6)
        return result

    try:
        key = load_dpapi_key(profile)
    except (ChromiumError, dpapi.DpapiError) as exc:
        result["error"] = "key_unwrap_failed" if isinstance(exc, dpapi.DpapiError) else "read_failed"
        result["detail"] = str(exc)
        result["all_s"] = round(time.perf_counter() - started, 6)
        return result

    display_rows: list[dict] = []
    for row in rows:
        try:
            if row.prefix == "v10":
                password = decrypt_v10_blob(key, row.blob)
            elif row.prefix == "v11":
                password = decrypt_v11_blob(row.blob)
            else:
                continue
        except (ChromiumError, dpapi.DpapiError):
            continue
        matched = canary.get(row.username) == password
        display_rows.append(
            {
                "username": row.username,
                "origin_url": row.origin,
                "password_prefix": password[:4],
                "matched": matched,
            }
        )
        if result["first_s"] is None and matched:
            result["first_s"] = round(time.perf_counter() - started, 6)

    display_rows.sort(key=lambda item: item["username"])
    result["rows"] = display_rows
    result["success"] = sum(1 for item in display_rows if item["matched"])
    result["matched_usernames"] = sorted(
        item["username"] for item in display_rows if item["matched"]
    )
    result["all_s"] = round(time.perf_counter() - started, 6)
    return result


def pilot(profile: Path, own: bool = False) -> dict:
    """Count recoverable rows on an owned profile. Never return plaintext."""
    result = {
        "scheme": "unknown",
        "total": 0,
        "recovered": 0,
        "empty": 0,
        "failed": 0,
        "unsupported": 0,
        "error": None,
    }
    if not own:
        result["error"] = "ownership_not_confirmed"
        return result

    protection = inspect(profile)
    result.update(
        {
            "scheme": protection.scheme,
            "total": protection.v10_rows + protection.v20_rows + protection.other_rows,
            "v10_rows": protection.v10_rows,
            "v20_rows": protection.v20_rows,
        }
    )
    if protection.scheme in {"abe", "mixed"}:
        result["error"] = "blocked_by_abe"
        return result
    if protection.scheme != "dpapi":
        result["error"] = f"unsupported_scheme:{protection.scheme}"
        return result

    try:
        rows = read_logins(Path(protection.login_db))
        key = load_dpapi_key(profile)
    except (ChromiumError, dpapi.DpapiError) as exc:
        result["error"] = "key_unwrap_failed" if isinstance(exc, dpapi.DpapiError) else "read_failed"
        result["detail"] = str(exc)
        return result

    for row in rows:
        if row.prefix == "v10":
            try:
                decrypt_v10_blob(key, row.blob)
                result["recovered"] += 1
            except ChromiumError:
                result["failed"] += 1
        elif row.prefix == "v11":
            try:
                decrypt_v11_blob(row.blob)
                result["recovered"] += 1
            except (ChromiumError, dpapi.DpapiError):
                result["failed"] += 1
        elif row.prefix == "":
            result["empty"] += 1
        else:
            result["unsupported"] += 1
    return result
