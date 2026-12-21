from __future__ import annotations

import marshal
import struct
import zlib

from tools.audit_r17_dependencies import build_report, imports_from_code, pyz_toc_entries


def _pyz(entries):
    header = b"PYZ\0" + bytes.fromhex("cb0d0d0a")
    body = bytearray(header + bytes(4))
    toc = {}
    for name, code in entries.items():
        payload = zlib.compress(marshal.dumps(code))
        offset = len(body)
        body.extend(payload)
        toc[name] = (0, offset, len(payload))
    toc_offset = len(body)
    body.extend(marshal.dumps(toc))
    body[8:12] = struct.pack("!I", toc_offset)
    return bytes(body)


def test_import_scanner_finds_nested_imports():
    code = compile("def f():\n import json\n from pathlib import importlib\n", "x.py", "exec")
    names = {item["name"] for item in imports_from_code(code)}
    assert "json" in names
    assert "pathlib" in names


def test_pyz_dependency_report_counts_modules_and_internal_edges():
    archive = _pyz({
        "app.main": compile("import app.core\nimport json\n", "main.py", "exec"),
        "app.core": compile("VALUE = 1\n", "core.py", "exec"),
    })
    report = build_report(archive)
    assert report["module_count"] == 2
    assert report["readable_code_modules"] == 2
    assert {"from": "app.main", "to": "app.core", "resolution": "pyz"} in report["dependency_edges"]
    assert {"from": "app.main", "to": "json", "resolution": "not-in-pyz"} in report["dependency_edges"]


def test_pyz_toc_parser_rejects_invalid_header():
    try:
        pyz_toc_entries(b"bad")
    except ValueError as exc:
        assert "PYZ" in str(exc)
    else:
        raise AssertionError("invalid PYZ should be rejected")



def test_import_scanner_keeps_relative_level_and_fromlist_per_import():
    source = chr(10).join((
        "from . import sibling",
        "from ..package import item",
        "import json",
        "",
    ))
    code = compile(source, "pkg/module.py", "exec")
    imports = {item["name"]: item for item in imports_from_code(code)}
    assert imports[""]["level"] == 1
    assert imports[""]["fromlist_size"] == 1
    assert imports["package"]["level"] == 2
    assert imports["package"]["fromlist_size"] == 1
    assert imports["json"]["level"] == 0



def test_relative_imports_resolve_against_module_package_and_fromlist():
    from tools.audit_r17_dependencies import resolve_import_targets

    assert resolve_import_targets(
        "app.lol.analysis",
        {"name": "", "level": 1, "fromlist": ["sibling"], "fromlist_size": 1},
    ) == ["app.lol", "app.lol.sibling"]
    assert resolve_import_targets(
        "app.lol.analysis",
        {"name": "common.rules", "level": 2, "fromlist": ["Rule"], "fromlist_size": 1},
    ) == ["app.common.rules", "app.common.rules.Rule"]
    assert resolve_import_targets(
        "app.lol.analysis",
        {"name": "json", "level": 0, "fromlist": [], "fromlist_size": 0},
    ) == ["json"]
