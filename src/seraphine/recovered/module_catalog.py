"""Catalog and validation helpers for exact R17 frozen modules."""
from __future__ import annotations

import importlib.util
import marshal
import types
from pathlib import Path
from typing import Any

from .module_loader import decode_embedded_pyc, load_pyc_module

_MODULE_FILES = {
    "app.lol.analysis": "app_lol_analysis.pyc.gz.b64",
    "app.lol.analysis_service": "app_lol_analysis_service.pyc.gz.b64",
    "app.lol.prediction": "app_lol_prediction.pyc.gz.b64",
    "app.components.analysis_bar": "app_components_analysis_bar.pyc.gz.b64",
    "app.components.analysis_overlay": "app_components_analysis_overlay.pyc.gz.b64",
}

_EXTERNAL_MODULE_FILES = {
    "app.lol.match_report": "app_lol_match_report.pyc",
    "app.lol.champions": "app_lol_champions.pyc",
    "app.lol.champion_info": "app_lol_champion_info.pyc",
    "app.view.game_info_interface": "app_view_game_info_interface.pyc",
}


def available_original_modules() -> tuple[str, ...]:
    """Return the original R17 modules preserved in recovery-input."""
    return tuple(_MODULE_FILES)


def original_module_pyc_bytes(
    module_name: str,
    recovery_dir: str | Path | None = None,
) -> bytes:
    """Decode one exact original pyc archive member from its gzip/base64 envelope."""
    filename = _MODULE_FILES.get(module_name) or _EXTERNAL_MODULE_FILES.get(module_name)
    if filename is None:
        raise KeyError(f"No embedded R17 module (or external recovery file) registered: {module_name}")
    if recovery_dir is None:
        repo_root = Path(__file__).resolve().parents[3]
        recovery_dir = repo_root / "recovery-input"
    path = Path(recovery_dir) / filename
    if path.suffix == ".pyc":
        if not path.is_file():
            raise FileNotFoundError(
                f"Original module {module_name} is not yet installed: {path}. "
                "Extract it from the R36 recovery kit first."
            )
        return path.read_bytes()
    return decode_embedded_pyc(path)


def inspect_original_module(
    module_name: str,
    recovery_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Validate and inspect a recovered module without importing Qt/game dependencies."""
    pyc = original_module_pyc_bytes(module_name, recovery_dir)
    if len(pyc) < 16:
        raise ImportError(f"Truncated original module: {module_name}")
    if pyc[:4] != importlib.util.MAGIC_NUMBER:
        raise ImportError(
            f"Python magic mismatch for {module_name}: "
            f"{pyc[:4].hex()} != {importlib.util.MAGIC_NUMBER.hex()}"
        )
    code = marshal.loads(pyc[16:])
    if not isinstance(code, types.CodeType):
        raise ImportError(f"Original module payload is not a code object: {module_name}")
    return {
        "module_name": module_name,
        "bytecode_magic": pyc[:4].hex(),
        "bytecode_size": len(pyc),
        "code_name": code.co_name,
        "filename": code.co_filename,
        "top_level_names": tuple(code.co_names),
        "code_object": code,
    }


def load_original_module(
    module_name: str,
    recovery_dir: str | Path | None = None,
) -> types.ModuleType:
    """Execute an exact original module under its original import name.

    This is intended for the matching original application runtime where the
    original PyQt and app dependencies are installed. Use inspect_original_module
    in recovery tooling that must not import those runtime dependencies.
    """
    pyc = original_module_pyc_bytes(module_name, recovery_dir)
    return load_pyc_module(
        module_name,
        pyc,
        filename=f"{module_name.replace('.', '/')}.py [recovered R17 pyc]",
    )
