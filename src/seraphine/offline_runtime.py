"""Offline analysis boundary. Only the exact user-selected R17 analyzer is accepted."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import marshal
import math
import struct
import types
import zipfile
import zlib
from pathlib import Path
from collections.abc import Mapping
from .recovered.module_loader import load_pyc_module
from .recovered.runtime import R17Runtime
from .recovered.player_presentation import build_match_analysis_view, build_compact_overlay

R17_ZIP_SHA256 = "919a6ab37562f28664c40e3541a2b8f47e870a3570523527c8dfb31377eba57c"
R17_EXE_SHA256 = "d038e9522e41214f6d92740512283bb08eb05197131bb8cba68e6cc893fe07e6"
ANALYZER_SHA256 = "3fc6ebfabf0222d4b7426a3d7c7284dff61d519b3163ef0f5b3a19046960ea6b"
MAX_JSON = 16 * 1024 * 1024
COOKIE = b"MEI\014\013\012\013\016"

def _sha(data):
    return hashlib.sha256(data).hexdigest()

def verified_analyzer_bytes(archive: Path) -> bytes:
    """Read one known pure-analysis module; no disk extraction or execution."""
    if importlib.util.MAGIC_NUMBER != bytes.fromhex("cb0d0d0a"):
        raise RuntimeError("原始计算引擎需要 Python 3.12。")
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != R17_ZIP_SHA256:
            raise ValueError("R17 ZIP SHA-256 不匹配；请选择 R50 验证过的原始包。")
        stream.seek(0)
        with zipfile.ZipFile(stream) as z:
            exe = z.read("Seraphine/Seraphine.exe")
    if _sha(exe) != R17_EXE_SHA256:
        raise ValueError("原始 EXE SHA-256 不匹配。")
    at = exe.rfind(COOKIE)
    fmt = "!8sIIII64s"
    if at < 0 or at + struct.calcsize(fmt) > len(exe):
        raise ValueError("原包 PyInstaller 标记无效。")
    _, total, off, n, version, _ = struct.unpack_from(fmt, exe, at)
    start = at + struct.calcsize(fmt) - total
    if version != 312 or start < 0 or start + off + n > at:
        raise ValueError("原包归档边界无效。")
    toc, pos, pyz = exe[start+off:start+off+n], 0, None
    while pos < len(toc):
        if pos + 18 > len(toc):
            raise ValueError("原包目录截断。")
        step, ofs, packed, size, compressed, kind = struct.unpack_from("!iIIIBc", toc, pos)
        if step < 18 or pos + step > len(toc) or ofs + packed > off:
            raise ValueError("原包目录边界无效。")
        name = toc[pos+18:pos+step].split(b"\0", 1)[0]
        if name == b"PYZ-00.pyz":
            payload = exe[start+ofs:start+ofs+packed]
            pyz = zlib.decompress(payload) if compressed else payload
            if len(pyz) != size:
                raise ValueError("原包 PYZ 长度不一致。")
            break
        pos += step
    if not pyz or pyz[:8] != b"PYZ\0" + importlib.util.MAGIC_NUMBER:
        raise ValueError("原包 PYZ 版本不匹配。")
    toc_at = struct.unpack_from("!I", pyz, 8)[0]
    if not 12 <= toc_at < len(pyz):
        raise ValueError("原包 PYZ 目录边界无效。")
    _, ofs, size = dict(marshal.loads(pyz[toc_at:]))["app.lol.analysis"]
    if not 12 <= ofs <= ofs + size <= toc_at:
        raise ValueError("分析模块边界无效。")
    body = zlib.decompress(pyz[ofs:ofs+size])
    pyc = pyz[4:8] + bytes(12) + body
    if _sha(pyc) != ANALYZER_SHA256 or not isinstance(marshal.loads(body), types.CodeType):
        raise ValueError("原始分析模块 SHA-256 或格式不匹配。")
    return pyc

def _reject_constant(value):
    raise ValueError("JSON 不允许非有限数值：" + value)

def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON 存在重复字段：" + key)
        result[key] = value
    return result

def read_json(path: Path):
    with path.open("rb") as stream:
        data = stream.read(MAX_JSON + 1)
    if len(data) > MAX_JSON:
        raise ValueError("JSON 超过 16 MiB。")
    result = json.loads(data.decode("utf-8-sig"), parse_constant=_reject_constant, object_pairs_hook=_unique_keys)
    if not isinstance(result, dict):
        raise ValueError("JSON 根节点必须为对象。")
    return result

def validate_roster(data):
    if not isinstance(data, Mapping):
        raise ValueError("对局必须为 JSON 对象。")
    all_ids = set()
    teams = []
    for side in ("ally", "enemy"):
        team = data.get(side)
        if not isinstance(team, list) or len(team) != 5:
            raise ValueError(f"{side} 必须为 5 名玩家。")
        for player in team:
            if not isinstance(player, dict):
                raise ValueError("玩家必须是对象。")
            uid = player.get("puuid")
            if not isinstance(uid, str) or not uid.strip() or uid in all_ids:
                raise ValueError("每名玩家必须包含唯一、非空的 puuid。")
            all_ids.add(uid)
            if not isinstance(player.get("gamesInfo"), list) or not all(isinstance(g, dict) for g in player["gamesInfo"]):
                raise ValueError("gamesInfo 必须是历史对局对象列表（允许为空）。")
            if not isinstance(player.get("rankInfo"), dict):
                raise ValueError("rankInfo 必须是段位对象（允许为空）。")
        teams.append(team)
    return teams

def _ordered_rows(analysis):
    """Keep explicit side grouping; do not infer side from a display label."""
    rows = {}
    for side, keys in (("ally", ("sortedAlly", "ally")), ("enemy", ("sortedEnemy", "enemy"))):
        players = next((analysis.get(k) for k in keys if isinstance(analysis.get(k), list)), None)
        if players is None or len(players) != 5 or not all(isinstance(p, Mapping) for p in players):
            raise ValueError(f"分析结果 {side} 缺少完整的五人数据。")
        rows[side] = build_match_analysis_view({"sortedAlly": players}, max_players=5)["players"]
    return rows

def result_document(analysis, *, origin, provenance=None):
    if not isinstance(analysis, Mapping):
        raise ValueError("原始分析没有返回有效结果，可能是对局数据不全。")
    teams = _ordered_rows(analysis)
    full = build_match_analysis_view({
        **analysis,
        "sortedAlly": analysis.get("sortedAlly") if isinstance(analysis.get("sortedAlly"), list) else analysis["ally"],
        "sortedEnemy": analysis.get("sortedEnemy") if isinstance(analysis.get("sortedEnemy"), list) else analysis["enemy"],
    })
    return {
        "format": "seraphine-offline-analysis-v1",
        "origin": origin,
        "provenance": provenance or {},
        "analysis": dict(analysis),
        "teams": teams,
        "presentation": {"full": full, "overlay": build_compact_overlay(full)},
        "availability": {
            "live_connection": False,
            "patch_recommendations": False,
            "native_coaching": False,
            "note": "离线数据；未连接游戏客户端；当前版本装备、克制和原版教练建议未启用。",
        },
    }

def import_analysis(data):
    analysis = data.get("analysis", data)
    return result_document(analysis, origin="用户导入分析结果（未验证数据来源）")

def analyze_roster(data, archive: Path, *, loader=None):
    ally, enemy = validate_roster(data)
    pyc = verified_analyzer_bytes(archive)
    if loader is None:
        loader = lambda b: load_pyc_module("app.lol.analysis", b, filename="verified R17 analysis")
    module = loader(pyc)
    runtime = R17Runtime(module)
    outcome = runtime.analyze_match(ally, enemy)
    return result_document(outcome["analysis"], origin="R17 原始分析模块（离线）",
                           provenance={"analyzer_sha256": ANALYZER_SHA256, "archive_sha256": R17_ZIP_SHA256})

def export_json(document, path: Path):
    # Validate serialization completely before touching the user's chosen output.
    payload = json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False)
    # Do not silently overwrite an existing export.
    with path.open("x", encoding="utf-8") as stream:
        stream.write(payload + "\n")
