"""Load the original R17 analysis code object under its matching Python runtime.

This preserves the original compiled logic instead of pretending a partial
decompiler output is a complete source reconstruction.
"""
from __future__ import annotations

import base64
import gzip
import importlib.util
import marshal
import sys
import types
from pathlib import Path
from typing import Any


def decode_embedded_pyc(encoded_path: str | Path) -> bytes:
    encoded = Path(encoded_path).read_text(encoding="ascii").strip()
    return gzip.decompress(base64.b64decode(encoded, validate=True))


def load_pyc_module(
    module_name: str,
    pyc_bytes: bytes,
    *,
    filename: str = "<recovered-pyc>",
) -> types.ModuleType:
    """Execute a validated pyc code object in a fresh module namespace."""
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError(
            "R17 bytecode requires Python 3.12; "
            f"current runtime is {sys.version.split()[0]}"
        )
    if len(pyc_bytes) < 16:
        raise ImportError("Truncated pyc file")
    if pyc_bytes[:4] != importlib.util.MAGIC_NUMBER:
        raise ImportError(
            "Python bytecode magic mismatch: "
            f"file={pyc_bytes[:4].hex()} runtime={importlib.util.MAGIC_NUMBER.hex()}"
        )

    code = marshal.loads(pyc_bytes[16:])
    if not isinstance(code, types.CodeType):
        raise ImportError("PYC payload did not contain a code object")

    module = types.ModuleType(module_name)
    module.__file__ = filename
    module.__package__ = module_name.rpartition(".")[0]
    module.__loader__ = None
    exec(code, module.__dict__)
    return module


def load_original_analysis(
    encoded_path: str | Path | None = None,
    *,
    patch_ordering: bool = True,
) -> types.ModuleType:
    """Load R17 app.lol.analysis and optionally add the KDA ordering adapter."""
    if encoded_path is None:
        repo_root = Path(__file__).resolve().parents[3]
        encoded_path = repo_root / "recovery-input" / "app_lol_analysis.pyc.gz.b64"
    pyc_bytes = decode_embedded_pyc(encoded_path)
    module = load_pyc_module(
        "app.lol.analysis",
        pyc_bytes,
        filename="app/lol/analysis.py [recovered from R17 pyc]",
    )
    if patch_ordering:
        from .original_result_adapter import install_on_analysis_module
        module.__seraphine_adapter_status__ = install_on_analysis_module(module)
    return module


def load_original_analysis_from_pyc(
    pyc_path: str | Path,
    *,
    patch_ordering: bool = True,
) -> types.ModuleType:
    """Load an already-decoded .pyc file (useful for build and recovery tools)."""
    module = load_pyc_module(
        "app.lol.analysis",
        Path(pyc_path).read_bytes(),
        filename=str(pyc_path),
    )
    if patch_ordering:
        from .original_result_adapter import install_on_analysis_module
        module.__seraphine_adapter_status__ = install_on_analysis_module(module)
    return module


def load_original_module_from_pyc(
    module_name: str,
    pyc_path: str | Path,
) -> types.ModuleType:
    """Load an extracted original R17 module from a standalone .pyc file.

    The file must be from the original Python 3.12 build. Dependencies imported
    by the module must already be available under their original package names.
    """
    return load_pyc_module(
        module_name,
        Path(pyc_path).read_bytes(),
        filename=f"{module_name.replace('.', '/')}.py [recovered from standalone pyc]",
    )


def load_original_match_report(pyc_path: str | Path) -> types.ModuleType:
    """Load the original app.lol.match_report module from the R36 recovery kit."""
    return load_original_module_from_pyc("app.lol.match_report", pyc_path)
