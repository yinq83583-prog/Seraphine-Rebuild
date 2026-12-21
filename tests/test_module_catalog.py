import importlib.util

import pytest

from seraphine.recovered.module_catalog import (
    available_original_modules,
    inspect_original_module,
    original_module_pyc_bytes,
)


@pytest.mark.skipif(
    importlib.util.MAGIC_NUMBER != bytes.fromhex("cb0d0d0a"),
    reason="R17 frozen modules require Python 3.12",
)
def test_all_embedded_r17_modules_have_valid_code_objects():
    expected = {
        "app.lol.analysis",
        "app.lol.analysis_service",
        "app.lol.prediction",
        "app.lol.champions",
        "app.lol.champion_info",
        "app.components.analysis_bar",
        "app.components.analysis_overlay",
    }
    assert set(available_original_modules()) == expected
    for module_name in expected:
        info = inspect_original_module(module_name)
        assert info["bytecode_magic"] == "cb0d0d0a"
        assert info["bytecode_size"] > 16
        assert info["code_name"] == "<module>"
        assert info["code_object"].co_names


def test_unknown_module_is_rejected():
    with pytest.raises(KeyError, match="No embedded R17 module"):
        original_module_pyc_bytes("app.lol.not_a_real_module")
