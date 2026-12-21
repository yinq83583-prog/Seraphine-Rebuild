#!/usr/bin/env python3
"""Extract selected Python 3.12 modules from a PyInstaller one-folder EXE."""
from __future__ import annotations
import argparse
import marshal
import pathlib
import struct
import zlib

COOKIE = b"MEI\014\013\012\013\016"
COOKIE_FORMAT = "!8sIIII64s"
TOC_FORMAT = "!iIIIBc"
MODULES = (
    "app.lol.analysis", "app.lol.analysis_service", "app.lol.match_report",
    "app.lol.prediction", "app.lol.champions", "app.lol.champion_info",
    "app.components.analysis_bar", "app.components.analysis_overlay",
    "app.view.game_info_interface",
)


def extract_modules(exe_path: pathlib.Path, out_dir: pathlib.Path,
                    modules: tuple[str, ...] = MODULES) -> list[pathlib.Path]:
    exe = exe_path.read_bytes()
    cookie_at = exe.rfind(COOKIE)
    if cookie_at < 0:
        raise ValueError("PyInstaller CArchive cookie not found")
    fields = struct.unpack(COOKIE_FORMAT, exe[cookie_at:cookie_at + 88])
    _, package_length, toc_offset, toc_length, _py_version, _lib = fields
    archive_start = len(exe) - package_length
    toc = exe[archive_start + toc_offset:archive_start + toc_offset + toc_length]
    entries = {}
    pos, header_size = 0, struct.calcsize(TOC_FORMAT)
    while pos < len(toc):
        size, offset, compressed, _uncompressed, _flag, _kind = struct.unpack(
            TOC_FORMAT, toc[pos:pos + header_size])
        name = toc[pos + header_size:pos + size].split(b"\0", 1)[0].decode("utf-8")
        entries[name] = (archive_start + offset, compressed)
        pos += size
    pyz_start, pyz_size = entries["PYZ-00.pyz"]
    pyz = exe[pyz_start:pyz_start + pyz_size]
    if pyz[:4] != b"PYZ\0":
        raise ValueError("Invalid PYZ header")
    py_magic = pyz[4:8]
    pyz_toc = dict(marshal.loads(pyz[struct.unpack("!I", pyz[8:12])[0]:]))
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = []
    for module in modules:
        _kind, offset, length = pyz_toc[module]
        marshalled = zlib.decompress(pyz[offset:offset + length])
        code = marshal.loads(marshalled)
        if not hasattr(code, "co_code"):
            raise ValueError(f"Module is not a Python code object: {module}")
        output = out_dir / (module.replace(".", "_") + ".pyc")
        output.write_bytes(py_magic + b"\0" * 12 + marshalled)
        outputs.append(output)
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("exe", type=pathlib.Path)
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("recovered_pyc"))
    args = parser.parse_args()
    for path in extract_modules(args.exe, args.out):
        print(f"{path.name}: {path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
