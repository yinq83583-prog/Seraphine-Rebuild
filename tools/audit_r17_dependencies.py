#!/usr/bin/env python3
"""Audit every module in a PyInstaller PYZ archive and report imports.

Run with the Python version matching the frozen application (R17 uses 3.12):
    py -3.12 tools/audit_r17_dependencies.py Seraphine.exe --out build-audit
"""
from __future__ import annotations

import argparse
import dis
import json
import marshal
import pathlib
import struct
import zlib
from typing import Any

COOKIE = b"MEI\014\013\012\013\016"
COOKIE_FORMAT = "!8sIIII64s"
TOC_FORMAT = "!iIIIBc"
PYZ_MAGIC = b"PYZ\0"


def extract_pyz_from_exe(exe: bytes) -> bytes:
    cookie_at = exe.rfind(COOKIE)
    if cookie_at < 0:
        raise ValueError("PyInstaller CArchive cookie not found")
    if cookie_at + 88 > len(exe):
        raise ValueError("Truncated PyInstaller CArchive cookie")
    _, package_length, toc_offset, toc_length, _py_version, _lib = struct.unpack(
        COOKIE_FORMAT, exe[cookie_at:cookie_at + 88]
    )
    archive_start = len(exe) - package_length
    if archive_start < 0:
        raise ValueError("Invalid CArchive package length")
    toc_start = archive_start + toc_offset
    toc = exe[toc_start:toc_start + toc_length]
    entries: dict[str, tuple[int, int, int]] = {}
    pos = 0
    header_size = struct.calcsize(TOC_FORMAT)
    while pos < len(toc):
        if pos + header_size > len(toc):
            raise ValueError("Truncated CArchive TOC entry")
        size, offset, compressed, uncompressed, _flag, _kind = struct.unpack(
            TOC_FORMAT, toc[pos:pos + header_size]
        )
        if size < header_size or pos + size > len(toc):
            raise ValueError("Invalid CArchive TOC entry size")
        name = toc[pos + header_size:pos + size].split(b"\0", 1)[0].decode("utf-8")
        entries[name] = (archive_start + offset, compressed, uncompressed)
        pos += size
    if "PYZ-00.pyz" not in entries:
        raise ValueError("PYZ-00.pyz not found in CArchive")
    offset, compressed, _ = entries["PYZ-00.pyz"]
    pyz = exe[offset:offset + compressed]
    if not pyz.startswith(PYZ_MAGIC):
        raise ValueError("Invalid PYZ archive header")
    return pyz


def pyz_toc_entries(pyz: bytes) -> dict[str, tuple[int, int, int]]:
    if len(pyz) < 12 or not pyz.startswith(PYZ_MAGIC):
        raise ValueError("Invalid or truncated PYZ archive")
    toc_offset = struct.unpack("!I", pyz[8:12])[0]
    if toc_offset >= len(pyz):
        raise ValueError("PYZ TOC offset is outside archive")
    raw = marshal.loads(pyz[toc_offset:])
    if not isinstance(raw, (dict, list, tuple)):
        raise ValueError("Unsupported PYZ TOC structure")
    result: dict[str, tuple[int, int, int]] = {}
    for name, record in dict(raw).items():
        if not isinstance(record, (tuple, list)) or len(record) != 3:
            continue
        kind, offset, length = record
        result[str(name)] = (int(kind), int(offset), int(length))
    return result


def _walk_code(code: Any):
    if not hasattr(code, "co_code"):
        return
    yield code
    for value in code.co_consts:
        if hasattr(value, "co_code"):
            yield from _walk_code(value)


def imports_from_code(code: Any) -> list[dict[str, Any]]:
    """Read each IMPORT_NAME and its adjacent level/fromlist operands."""
    imports: set[tuple[str, int, tuple[str, ...]]] = set()
    for scope in _walk_code(code):
        instructions = list(dis.get_instructions(scope))
        for index, instruction in enumerate(instructions):
            if instruction.opname != "IMPORT_NAME":
                continue
            level = 0
            fromlist: tuple[str, ...] = ()
            if index >= 2:
                level_arg, fromlist_arg = instructions[index - 2:index]
                if level_arg.opname == "LOAD_CONST" and isinstance(level_arg.argval, int):
                    level = level_arg.argval
                if fromlist_arg.opname == "LOAD_CONST" and isinstance(fromlist_arg.argval, tuple):
                    fromlist = tuple(str(value) for value in fromlist_arg.argval if isinstance(value, str))
            imports.add((str(instruction.argval), level, fromlist))
    return [
        {"name": name, "level": level, "fromlist": list(fromlist),
         "fromlist_size": len(fromlist)}
        for name, level, fromlist in sorted(imports)
    ]


def resolve_import_targets(module_name: str, item: dict[str, Any]) -> list[str]:
    """Resolve absolute and package-relative import targets against a PYZ module name."""
    imported = item["name"]
    level = int(item.get("level", 0))
    if level == 0:
        base = imported
    else:
        package = module_name.rpartition(".")[0]
        parts = package.split(".") if package else []
        ascend = level - 1
        if ascend > len(parts):
            return []
        base_parts = parts[:len(parts) - ascend] if ascend else parts
        if imported:
            base_parts.extend(imported.split("."))
        base = ".".join(base_parts)
    targets = [base] if base else []
    for child in item.get("fromlist", []):
        if child != "*" and base:
            targets.append(f"{base}.{child}")
    return list(dict.fromkeys(targets))

def build_report(pyz: bytes) -> dict[str, Any]:
    entries = pyz_toc_entries(pyz)
    names = set(entries)
    modules = []
    edges = []
    for name, (kind, offset, length) in sorted(entries.items()):
        payload = zlib.decompress(pyz[offset:offset + length])
        try:
            obj = marshal.loads(payload)
        except Exception as exc:
            modules.append({"name": name, "kind": kind, "status": "unreadable",
                            "error": type(exc).__name__})
            continue
        if not hasattr(obj, "co_code"):
            modules.append({"name": name, "kind": kind, "status": "non-code-object"})
            continue
        imports = imports_from_code(obj)
        modules.append({"name": name, "kind": kind, "status": "ok",
                        "bytecode_payload_bytes": len(payload), "imports": imports})
        for item in imports:
            targets = resolve_import_targets(name, item)
            if not targets:
                edges.append({"from": name, "to": item["name"], "resolution": "unresolved-relative"})
                continue
            for target in targets:
                root = target.split(".", 1)[0]
                if target in names:
                    resolution = "pyz"
                elif root in {"PyQt5", "PySide6", "qfluentwidgets", "qasync"}:
                    resolution = "external-runtime"
                else:
                    resolution = "not-in-pyz"
                edges.append({"from": name, "to": target, "resolution": resolution})
    return {
        "format": "seraphine-r17-pyz-dependency-audit-v1",
        "pyz_magic": pyz[4:8].hex(),
        "module_count": len(entries),
        "readable_code_modules": sum(m["status"] == "ok" for m in modules),
        "modules": modules,
        "dependency_edges": edges,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("exe", type=pathlib.Path)
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("build-audit"))
    args = parser.parse_args()
    report = build_report(extract_pyz_from_exe(args.exe.read_bytes()))
    args.out.mkdir(parents=True, exist_ok=True)
    output = args.out / "r17_module_dependency_audit.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"modules={report['module_count']} readable={report['readable_code_modules']}")
    print(output)


if __name__ == "__main__":
    main()
