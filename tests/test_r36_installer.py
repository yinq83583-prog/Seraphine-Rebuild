from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tools.install_r36_modules import INSTALL_MODULES, install_recovery_modules


def _write_fixture(kit: Path, layout: str = "recovery-input") -> None:
    module_files = {}
    for index, module in enumerate(INSTALL_MODULES):
        name = module.replace(".", "_") + ".pyc"
        data = (b"R17-module-" + bytes([index])) * 32
        relative = Path("recovered_pyc") / name
        target = kit / layout / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        module_files[module] = {
            "file": str(relative).replace("\\", "/"),
            "pyc_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    (kit / "module_manifest.json").write_text(
        json.dumps({"modules": module_files}), encoding="utf-8"
    )


@pytest.mark.parametrize("layout", ["recovery-input", "recovered_pyc"])
def test_installer_accepts_both_recovery_bundle_layouts(tmp_path: Path, layout: str):
    kit = tmp_path / "kit"
    _write_fixture(kit, layout)
    destination = tmp_path / "installed"
    installed = install_recovery_modules(kit, destination)
    assert len(installed) == len(INSTALL_MODULES)
    assert all(path.is_file() for path in installed)


def test_installer_rejects_modified_module_hash(tmp_path: Path):
    kit = tmp_path / "kit"
    _write_fixture(kit)
    target = kit / "recovery-input" / "app_lol_match_report.pyc"
    target.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="Size mismatch|SHA-256 mismatch"):
        install_recovery_modules(kit, tmp_path / "installed")
