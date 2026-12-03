from pathlib import Path

import pytest

from vault_audit.guard import GuardError, resolve_profile


def test_profile_inside_root(tmp_path, monkeypatch):
    root = tmp_path / "profiles"
    profile = root / "chrome-abe-on"
    profile.mkdir(parents=True)
    monkeypatch.setenv("VAULT_PROBE_ROOT", str(root))
    assert resolve_profile(profile) == profile.resolve()


def test_profile_outside_root(tmp_path, monkeypatch):
    root = tmp_path / "profiles"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.setenv("VAULT_PROBE_ROOT", str(root))
    with pytest.raises(GuardError):
        resolve_profile(outside)


def test_profile_parent_traversal(tmp_path, monkeypatch):
    root = tmp_path / "profiles"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.setenv("VAULT_PROBE_ROOT", str(root))
    with pytest.raises(GuardError):
        resolve_profile(root / ".." / "outside")


def test_profile_must_exist(tmp_path, monkeypatch):
    root = tmp_path / "profiles"
    root.mkdir()
    monkeypatch.setenv("VAULT_PROBE_ROOT", str(root))
    with pytest.raises(GuardError):
        resolve_profile(root / "missing")
