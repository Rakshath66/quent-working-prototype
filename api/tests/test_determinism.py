import os
import pytest

from engine.hashutil import canonical_json_bytes, sha256_hex


@pytest.mark.skip(reason="Golden determinism requires real uploaded files and environment; run scripts/golden_pack_check.py instead.")
def test_golden_determinism():
    assert True

