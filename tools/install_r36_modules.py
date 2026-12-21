#!/usr/bin/env python3
"""Install verified original R36 pyc modules into recovery-input.

The recovery kit is kept separate from source control until the user-approved
original binary bundle is supplied to the build workspace. Every copied file
is checked against module_manifest.json before it is installed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

INSTALL_MODULES = (
    "app.lol.match_report",
    "app.lol.champions",
    "app.lol.champion_info",
    "app.view.game_info_interface",
)


def install_recovery_modules(kit: Path, destination: Path) -> list[Path]:
    manifest_path = kit / "module_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"R36 module manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    installed: list[Path] = []
    for module_name in INSTALL_MODULES:
        record = manifest.get("modules", {}).get(module_name)
        if not isinstance(record, dict):
            raise ValueError(f"Module missing from R36 manifest: {module_name}")
        relative = Path(record["file"])
        candidates = (kit / relative, kit / "recovery-input" / relative.name,
                      kit / "recovered_pyc" / relative.name)
        source = next((candidate for candidate in candidates if candidate.is_file()), None)
        if source is None:
            searched = ", ".join(str(candidate) for candidate in candidates)
            raise FileNotFoundError(
                f"R36 module file missing for {module_name}; searched: {searched}"
            )
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if len(data) != int(record["pyc_bytes"]):
            raise ValueError(f"Size mismatch for {module_name}: {len(data)}")
        if digest != record["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {module_name}")
        target = destination / Path(record["file"]).name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        installed.append(target)
    return installed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("recovery_kit", type=Path,
                        help="Extracted Seraphine_R36_OriginalMatchReport_RecoveryKit folder")
    parser.add_argument("--destination", type=Path, default=Path("recovery-input"))
    args = parser.parse_args()
    for path in install_recovery_modules(args.recovery_kit, args.destination):
        print(f"verified and installed: {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
