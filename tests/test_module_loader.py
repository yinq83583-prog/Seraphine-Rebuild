import importlib.util
from pathlib import Path

import pytest

from seraphine.recovered.module_loader import (
    decode_embedded_pyc,
    load_original_analysis,
    load_pyc_module,
)


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(
    importlib.util.MAGIC_NUMBER != bytes.fromhex("cb0d0d0a"),
    reason="R17 frozen bytecode is Python 3.12 only",
)
def test_original_analysis_code_object_loads_and_exposes_real_api():
    encoded = ROOT.parent.parent / "recovery-input" / "app_lol_analysis.pyc.gz.b64"
    module = load_original_analysis(encoded, patch_ordering=False)
    assert callable(module.analyze)
    assert callable(module.analyzeTeam)
    assert callable(module.evaluateSummoner)
    assert callable(module.labelByKda)
    assert module.labelByKda(3.6) == module.LABEL_TOP
    assert module.labelByKda(2.5) == module.LABEL_MID
    assert module.labelByKda(1.9) == module.LABEL_LOW


@pytest.mark.skipif(
    importlib.util.MAGIC_NUMBER != bytes.fromhex("cb0d0d0a"),
    reason="R17 frozen bytecode is Python 3.12 only",
)
def test_loader_can_apply_sorting_adapter_without_replacing_original_logic():
    encoded = ROOT.parent.parent / "recovery-input" / "app_lol_analysis.pyc.gz.b64"
    module = load_original_analysis(encoded, patch_ordering=True)
    assert module.__seraphine_adapter_status__ == {
        "analyze": True,
        "analyzeTeam": True,
    }
    assert callable(module.analyze.__wrapped__)
    assert module.labelByKda(3.6) == module.LABEL_TOP


def test_rejects_non_312_runtime_before_marshal_load():
    if importlib.util.MAGIC_NUMBER == bytes.fromhex("cb0d0d0a"):
        pytest.skip("This guard is intended for non-3.12 runtimes")
    with pytest.raises(RuntimeError, match="requires Python 3.12"):
        load_pyc_module("app.lol.analysis", b"\0" * 32)


def test_embedded_payload_decodes_to_python312_pyc():
    encoded = ROOT.parent.parent / "recovery-input" / "app_lol_analysis.pyc.gz.b64"
    pyc = decode_embedded_pyc(encoded)
    assert pyc[:4] == bytes.fromhex("cb0d0d0a")
    assert len(pyc) > 20_000
