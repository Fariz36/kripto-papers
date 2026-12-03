import json
import sqlite3
from pathlib import Path

from vault_audit import chromium


def _make_profile(root: Path, rows: list[bytes]) -> Path:
    profile = root / "profile"
    (profile / "Default").mkdir(parents=True)
    state = {
        "os_crypt": {
            "encrypted_key": "DPAPI" + "AAAA",
            "app_bound_encrypted_key": "APPB" + "AAAA",
        }
    }
    (profile / "Local State").write_text(json.dumps(state), encoding="utf-8")
    db = profile / "Default" / "Login Data"
    connection = sqlite3.connect(db)
    try:
        connection.execute(
            "CREATE TABLE logins (origin_url TEXT, username_value TEXT, password_value BLOB)"
        )
        for index, blob in enumerate(rows):
            connection.execute(
                "INSERT INTO logins VALUES (?, ?, ?)",
                ("http://127.0.0.1:8000/", f"canary{index:02d}", blob),
            )
        connection.commit()
    finally:
        connection.close()
    return profile


def test_inspect_abe(tmp_path):
    profile = _make_profile(tmp_path, [b"v20" + bytes(40), b"v20" + bytes(40)])
    result = chromium.inspect(profile)
    assert result.scheme == "abe"
    assert result.v20_rows == 2
    assert result.abe_key_present is True
    assert result.prefix_counts["v20"] == 2


def test_inspect_dpapi(tmp_path):
    profile = _make_profile(tmp_path, [b"v10" + bytes(40), b"v10" + bytes(40)])
    result = chromium.inspect(profile)
    assert result.scheme == "dpapi"
    assert result.v10_rows == 2


def test_inspect_mixed(tmp_path):
    profile = _make_profile(tmp_path, [b"v10" + bytes(40), b"v20" + bytes(40)])
    result = chromium.inspect(profile)
    assert result.scheme == "mixed"


def test_read_logins_prefix(tmp_path):
    profile = _make_profile(tmp_path, [b"v20" + bytes(40)])
    rows = chromium.read_logins(profile / "Default" / "Login Data")
    assert len(rows) == 1
    assert rows[0].prefix == "v20"
    assert rows[0].username == "canary00"


def test_paths_accept_default_subdir(tmp_path):
    user_data = tmp_path / "User Data"
    default = user_data / "Default"
    default.mkdir(parents=True)
    (user_data / "Local State").write_text("{}", encoding="utf-8")
    (default / "Login Data").write_bytes(b"")
    local_state, login_db = chromium._paths(default)
    assert local_state == user_data / "Local State"
    assert login_db == default / "Login Data"


def test_recover_refuses_non_canary_profile(tmp_path):
    profile = _make_profile(tmp_path, [b"v10" + bytes(40)])
    result = chromium.recover(profile, {"canary01": "expected"})
    assert result["error"] == "profile_not_canary"
    assert result["missing_canaries"] == 1
    assert result["extra_rows"] == 1


def test_pilot_requires_ownership(tmp_path):
    profile = _make_profile(tmp_path, [b"v20" + bytes(40)])
    result = chromium.pilot(profile, own=False)
    assert result["error"] == "ownership_not_confirmed"


def test_pilot_blocks_abe(tmp_path):
    profile = _make_profile(tmp_path, [b"v20" + bytes(40)])
    result = chromium.pilot(profile, own=True)
    assert result["error"] == "blocked_by_abe"
