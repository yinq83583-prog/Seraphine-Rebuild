"""Riot Data Dragon static champion/item catalog with explicit user refresh.

Only official HTTPS Data Dragon endpoints are used. Catalog data is patch-stamped,
validated, cached locally, and never treated as live win-rate/counter/build data.
"""
from __future__ import annotations
import json
import os
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "https://ddragon.leagueoflegends.com"
LOCALE = "zh_CN"
MAX_BYTES = 32 * 1024 * 1024
TIMEOUT = 15

class CatalogError(ValueError):
    pass

def _get_json(url: str, *, opener=urlopen):
    if not url.startswith(BASE + "/"):
        raise CatalogError("只允许访问 Riot Data Dragon 官方 HTTPS 地址。")
    request = Request(url, headers={"User-Agent": "Seraphine-Rebuild/55", "Accept": "application/json"})
    with opener(request, timeout=TIMEOUT) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise CatalogError("Riot 静态数据超过大小限制。")
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CatalogError("Riot 静态数据格式无效。") from exc

def fetch_catalog(*, opener=urlopen) -> dict:
    versions = _get_json(BASE + "/api/versions.json", opener=opener)
    if not isinstance(versions, list) or not versions or not isinstance(versions[0], str):
        raise CatalogError("无法读取 Data Dragon 最新版本号。")
    version = versions[0]
    if len(version) > 32 or not all(ch.isdigit() or ch == "." for ch in version):
        raise CatalogError("Data Dragon 版本号格式无效。")
    root = f"{BASE}/cdn/{version}/data/{LOCALE}"
    champions = _get_json(root + "/champion.json", opener=opener)
    items = _get_json(root + "/item.json", opener=opener)
    champion_rows = champions.get("data") if isinstance(champions, dict) else None
    item_rows = items.get("data") if isinstance(items, dict) else None
    if not isinstance(champion_rows, dict) or not isinstance(item_rows, dict):
        raise CatalogError("英雄或装备数据缺失。")
    normalized_champions = {}
    for key, row in champion_rows.items():
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not isinstance(row.get("name"), str):
            continue
        normalized_champions[row["id"]] = {
            "id": row["id"], "key": str(row.get("key", "")), "name": row["name"],
            "title": row.get("title", ""), "image": row.get("image", {}).get("full", ""),
        }
    normalized_items = {}
    for key, row in item_rows.items():
        if not isinstance(row, dict) or not isinstance(row.get("name"), str):
            continue
        if row.get("maps", {}).get("11") is False or row.get("inStore") is False:
            continue
        normalized_items[str(key)] = {
            "id": str(key), "name": row["name"], "description": row.get("description", ""),
            "plaintext": row.get("plaintext", ""), "price": row.get("gold", {}).get("total"),
            "image": row.get("image", {}).get("full", ""),
        }
    if not normalized_champions or not normalized_items:
        raise CatalogError("英雄或装备数据为空，拒绝替换本地数据库。")
    return {
        "schema": "seraphine-riot-static-catalog-v1",
        "source": "Riot Games Data Dragon",
        "locale": LOCALE,
        "patch": version,
        "champions": normalized_champions,
        "items": normalized_items,
        "catalog_only": True,
        "not_included": ["胜率", "英雄克制", "推荐出装", "实时对局数据"],
    }

def save_catalog(catalog: dict, path: Path) -> None:
    if catalog.get("schema") != "seraphine-riot-static-catalog-v1" or not catalog.get("patch"):
        raise CatalogError("目录格式无效，未保存。")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(catalog, ensure_ascii=False, indent=2, allow_nan=False)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)

def load_catalog(path: Path) -> dict | None:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CatalogError("本地静态数据库损坏，未覆盖。") from exc
    if not isinstance(data, dict) or data.get("schema") != "seraphine-riot-static-catalog-v1":
        raise CatalogError("本地静态数据库版本不受支持。")
    return data
