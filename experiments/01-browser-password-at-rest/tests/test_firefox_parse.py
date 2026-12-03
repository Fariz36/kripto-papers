import json
from pathlib import Path

from vault_audit import firefox


def test_read_logins(tmp_path):
    profile = tmp_path / "firefox"
    profile.mkdir()
    payload = {
        "logins": [
            {
                "hostname": "http://127.0.0.1:8000",
                "encryptedUsername": "AAAA",
                "encryptedPassword": "BBBB",
            },
            {
                "hostname": "http://127.0.0.1:8000",
                "encryptedUsername": "CCCC",
                "encryptedPassword": "DDDD",
            },
        ]
    }
    (profile / "logins.json").write_text(json.dumps(payload), encoding="utf-8")
    rows = firefox.read_logins(profile)
    assert len(rows) == 2
    assert rows[0]["encryptedUsername"] == "AAAA"
