from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import pytest

from vault_audit.chromium import ChromiumError, decrypt_v10_blob


def _blob(key: bytes, nonce: bytes, plaintext: bytes) -> bytes:
    return b"v10" + nonce + AESGCM(key).encrypt(nonce, plaintext, None)


def test_v10_roundtrip():
    key = bytes(range(32))
    nonce = b"0123456789ab"
    blob = _blob(key, nonce, b"canary-password")
    assert decrypt_v10_blob(key, blob) == "canary-password"


def test_v10_wrong_key():
    key = bytes(range(32))
    other = bytes(range(1, 33))
    blob = _blob(key, b"0123456789ab", b"canary-password")
    with pytest.raises(ChromiumError):
        decrypt_v10_blob(other, blob)


def test_v10_rejects_v20():
    with pytest.raises(ChromiumError):
        decrypt_v10_blob(bytes(32), b"v20" + bytes(40))


def test_v10_rejects_short_blob():
    with pytest.raises(ChromiumError):
        decrypt_v10_blob(bytes(32), b"v10" + bytes(4))
