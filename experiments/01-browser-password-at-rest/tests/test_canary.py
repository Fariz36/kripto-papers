import json

from vault_audit import canary


def test_same_seed_same_list():
    first = canary.generate(1234, 5)
    second = canary.generate(1234, 5)
    assert first == second


def test_count_and_unique():
    rows = canary.generate(7, 20)
    assert len(rows) == 20
    assert len({row.username for row in rows}) == 20
    assert all(len(row.password) == 20 for row in rows)


def test_write_and_load(tmp_path):
    rows = canary.generate(99, 3)
    paths = canary.write_files(tmp_path, rows, 99)
    loaded = canary.load(paths["canary_json"])
    assert loaded == {row.username: row.password for row in rows}
    assert paths["chrome_csv"].read_text().startswith("name,url,username,password")
    assert paths["firefox_csv"].read_text().startswith("url,username,password")
    payload = json.loads(paths["canary_json"].read_text())
    assert payload["seed"] == 99
    assert payload["count"] == 3
