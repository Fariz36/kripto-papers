import sys

import pytest

from vault_audit import dpapi

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="DPAPI is Windows only")


def test_dpapi_roundtrip():
    data = b"vault-audit-canary"
    wrapped = dpapi.protect(data)
    assert wrapped != data
    assert dpapi.unprotect(wrapped) == data


def test_unprotect_rejects_garbage():
    with pytest.raises(dpapi.DpapiError):
        dpapi.unprotect(b"not a dpapi blob")
