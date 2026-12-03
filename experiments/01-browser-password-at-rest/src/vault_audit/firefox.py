"""Firefox password store: inspect the NSS key database and decrypt rows.

The harness uses Firefox's own NSS library. It does not reimplement the NSS
cryptography. A Primary Password makes the key database unavailable, and the
harness records ``blocked_by_primary_password``.
"""

from __future__ import annotations

import base64
import ctypes
import json
import os
import sys
import time
from pathlib import Path

from . import dpapi


class FirefoxError(Exception):
    """Raised when the Firefox store cannot be read or decrypted."""


class _SecItem(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint),
        ("data", ctypes.POINTER(ctypes.c_ubyte)),
        ("len", ctypes.c_uint),
    ]


def find_nss_dir() -> Path:
    """Locate the Firefox installation that contains ``nss3.dll``."""
    override = os.environ.get("FIREFOX_DIR")
    if override:
        path = Path(override)
        if (path / "nss3.dll").exists():
            return path
    candidates = [
        Path(r"C:\Program Files\Mozilla Firefox"),
        Path(r"C:\Program Files (x86)\Mozilla Firefox"),
    ]
    for path in candidates:
        if (path / "nss3.dll").exists():
            return path
    raise FirefoxError("nss3.dll not found; set FIREFOX_DIR")


class NSS:
    """Small wrapper around the NSS functions that the harness needs."""

    def __init__(self, nss_dir: Path | None = None):
        if sys.platform != "win32":
            raise FirefoxError("the NSS loader is only implemented for Windows")
        self.directory = nss_dir or find_nss_dir()
        self._dll_directory = os.add_dll_directory(str(self.directory))
        self.lib = ctypes.WinDLL(str(self.directory / "nss3.dll"))
        self._configure()
        self._initialized = False

    def _configure(self) -> None:
        lib = self.lib
        lib.NSS_Init.argtypes = [ctypes.c_char_p]
        lib.NSS_Init.restype = ctypes.c_int
        lib.NSS_Shutdown.argtypes = []
        lib.NSS_Shutdown.restype = ctypes.c_int
        lib.PK11_GetInternalKeySlot.argtypes = []
        lib.PK11_GetInternalKeySlot.restype = ctypes.c_void_p
        lib.PK11_CheckUserPassword.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lib.PK11_CheckUserPassword.restype = ctypes.c_int
        lib.PK11_Authenticate.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
        lib.PK11_Authenticate.restype = ctypes.c_int
        lib.PK11SDR_Decrypt.argtypes = [
            ctypes.POINTER(_SecItem),
            ctypes.POINTER(_SecItem),
            ctypes.c_void_p,
        ]
        lib.PK11SDR_Decrypt.restype = ctypes.c_int
        lib.SECITEM_FreeItem.argtypes = [ctypes.POINTER(_SecItem), ctypes.c_int]
        lib.SECITEM_FreeItem.restype = None

    def init(self, profile: Path) -> None:
        if self.lib.NSS_Init(str(profile).encode("utf-8")) != 0:
            raise FirefoxError("NSS_Init failed")
        self._initialized = True

    def close(self) -> None:
        if self._initialized:
            self.lib.NSS_Shutdown()
            self._initialized = False

    def _slot(self):
        slot = self.lib.PK11_GetInternalKeySlot()
        if not slot:
            raise FirefoxError("PK11_GetInternalKeySlot failed")
        return slot

    def has_primary_password(self) -> bool:
        return self.lib.PK11_CheckUserPassword(self._slot(), b"") != 0

    def authenticate(self) -> None:
        if self.lib.PK11_Authenticate(self._slot(), 1, None) != 0:
            raise FirefoxError("PK11_Authenticate failed")

    def decrypt(self, data: bytes) -> str:
        buffer = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
        item = _SecItem(0, ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte)), len(data))
        output = _SecItem()
        if self.lib.PK11SDR_Decrypt(ctypes.byref(item), ctypes.byref(output), None) != 0:
            raise FirefoxError("PK11SDR_Decrypt failed")
        try:
            raw = ctypes.string_at(output.data, output.len)
        finally:
            self.lib.SECITEM_FreeItem(ctypes.byref(output), 0)
        return raw.decode("utf-8", errors="replace")


def read_logins(profile: Path) -> list[dict]:
    path = profile / "logins.json"
    if not path.exists():
        raise FirefoxError(f"logins.json not found: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    return list(payload.get("logins", []))


def _files(profile: Path) -> list[Path]:
    return [profile / "logins.json", profile / "key4.db"]


def inspect(profile: Path) -> dict:
    logins = read_logins(profile)
    nss = NSS()
    try:
        nss.init(profile)
        primary = nss.has_primary_password()
    finally:
        nss.close()
    files = _files(profile)
    return {
        "scheme": "nss+pp" if primary else "nss",
        "rows": len(logins),
        "primary_password": primary,
        "files_read": [str(path) for path in files],
        "bytes_read": sum(path.stat().st_size for path in files if path.exists()),
    }


def recover(profile: Path, canary: dict[str, str]) -> dict:
    """Try the file-copy path with NSS. Return counts and timings, no plaintext."""
    started = time.perf_counter()
    logins = read_logins(profile)
    files = _files(profile)
    result = {
        "scheme": "nss",
        "success": 0,
        "total": len(canary),
        "first_s": None,
        "all_s": None,
        "files_read": [str(path) for path in files],
        "bytes_read": sum(path.stat().st_size for path in files if path.exists()),
        "error": None,
        "rows": len(logins),
    }

    nss = NSS()
    try:
        nss.init(profile)
        if nss.has_primary_password():
            result["scheme"] = "nss+pp"
            result["error"] = "blocked_by_primary_password"
            result["all_s"] = round(time.perf_counter() - started, 6)
            return result
        nss.authenticate()
        recovered: dict[str, str] = {}
        for login in logins:
            try:
                username = nss.decrypt(base64.b64decode(login["encryptedUsername"]))
                password = nss.decrypt(base64.b64decode(login["encryptedPassword"]))
            except (KeyError, ValueError, FirefoxError, dpapi.DpapiError):
                continue
            recovered[username] = password
            if result["first_s"] is None and canary.get(username) == password:
                result["first_s"] = round(time.perf_counter() - started, 6)
        result["success"] = sum(
            1 for user, password in recovered.items() if canary.get(user) == password
        )
    finally:
        nss.close()

    result["all_s"] = round(time.perf_counter() - started, 6)
    return result
