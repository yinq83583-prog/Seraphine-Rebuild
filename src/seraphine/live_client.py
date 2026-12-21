"""Read-only League of Legends Live Client Data API, fixed to local loopback.

No credentials, redirects, proxies, process inspection, private endpoints, or
game-state mutations. Live scoreboard facts remain separate from R17 analysis.
"""
from __future__ import annotations
import http.client
import json
import math
import ssl
import threading
from datetime import datetime, timezone
from pathlib import Path

HOST = "127.0.0.1"
PORT = 2999
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
PATHS = (
    "/liveclientdata/playerlist",
    "/liveclientdata/gamestats",
    "/liveclientdata/activeplayername",
)

class LiveUnavailable(RuntimeError):
    """Client is not ready or local connection failed."""

class LiveProtocolError(RuntimeError):
    """Unexpected response from the documented local API."""

class PollStopped(RuntimeError):
    pass

def _reject_constant(value):
    raise ValueError("Nonfinite JSON value")

def _text(value):
    return value.strip()[:160] if isinstance(value, str) and value.strip() else None

def _number(value, *, integral=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        if not math.isfinite(value) or value < 0:
            return None
    except OverflowError:
        return None
    if integral:
        return int(value) if int(value) == value else None
    return value

def _names(row):
    """Compare actual identifiers; do not match names by partial string."""
    result = set()
    for key in ("riotId", "summonerName"):
        value = _text(row.get(key))
        if value:
            result.add(value.casefold())
    name, tag = _text(row.get("riotIdGameName")), _text(row.get("riotIdTagLine"))
    if name and tag:
        result.add((name + "#" + tag).casefold())
    return result

def normalize_snapshot(players, stats, active_name):
    """Normalize documented scoreboard fields, preserving missing values."""
    if not isinstance(players, list) or not 1 <= len(players) <= 64:
        raise LiveProtocolError("玩家列表缺失或格式异常")
    if not isinstance(stats, dict):
        raise LiveProtocolError("对局状态格式异常")
    game_time = _number(stats.get("gameTime"))
    if game_time is None:
        raise LiveProtocolError("对局时间缺失")
    active = _text(active_name)
    matches = [p for p in players if isinstance(p, dict) and active and active.casefold() in _names(p)]
    active_team = _text(matches[0].get("team")) if len(matches) == 1 else None
    rows = []
    for player in players:
        if not isinstance(player, dict):
            raise LiveProtocolError("玩家记录格式异常")
        team = _text(player.get("team"))
        scores = player.get("scores")
        scores = scores if isinstance(scores, dict) else {}
        row = {
            "name": _text(player.get("riotId")) or _text(player.get("summonerName")) or _text(player.get("riotIdGameName")),
            "champion": _text(player.get("championName")),
            "position": _text(player.get("position")),
            "team": team,
            "side": ("我方" if team == active_team else "其他队伍") if team and active_team else None,
            "level": _number(player.get("level"), integral=True),
            "kills": _number(scores.get("kills"), integral=True),
            "deaths": _number(scores.get("deaths"), integral=True),
            "assists": _number(scores.get("assists"), integral=True),
            "creep_score": _number(scores.get("creepScore"), integral=True),
            "ward_score": _number(scores.get("wardScore")),
            "is_active_player": len(matches) == 1 and player is matches[0],
        }
        rows.append(row)
    rows.sort(key=lambda row: (0 if row["side"] == "我方" else 1, row["team"] or ""))
    return {
        "format": "seraphine-live-scoreboard-v1",
        "source": "Riot Live Client Data API",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "game_time": game_time,
        "game_mode": _text(stats.get("gameMode")),
        "map_name": _text(stats.get("mapName")),
        "active_team": active_team,
        "players": rows,
        "availability": {"historical_rank": False, "historical_kda": False,
                         "patch_recommendations": False, "native_coaching": False},
    }

class LiveClient:
    def __init__(self, *, cafile: Path | None = None, allow_unverified_loopback=False,
                 timeout=2.0, connection_factory=None):
        if cafile is not None and allow_unverified_loopback:
            raise ValueError("Choose a certificate or explicit loopback compatibility, not both.")
        # Verification is the default. The explicit compatibility mode is only
        # usable with the hardcoded localhost endpoint and sends no secrets.
        if allow_unverified_loopback:
            self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            self.context.check_hostname = False
            self.context.verify_mode = ssl.CERT_NONE
        else:
            self.context = ssl.create_default_context(cafile=str(cafile) if cafile else None)
        self.timeout = max(0.2, min(float(timeout), 5.0))
        self.connection_factory = connection_factory or http.client.HTTPSConnection

    def _get(self, path):
        if path not in PATHS:
            raise ValueError("Unapproved API path")
        conn = self.connection_factory(HOST, PORT, timeout=self.timeout, context=self.context)
        try:
            conn.request("GET", path, headers={"Accept": "application/json", "Connection": "close"})
            response = conn.getresponse()
            if response.status != 200:
                raise LiveUnavailable(f"本机接口返回 HTTP {response.status}")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise LiveProtocolError("本机响应超过大小限制")
            try:
                return json.loads(raw.decode("utf-8-sig"), parse_constant=_reject_constant)
            except (UnicodeDecodeError, ValueError, RecursionError) as exc:
                raise LiveProtocolError("本机接口返回无效 JSON") from exc
        except ssl.SSLCertVerificationError as exc:
            raise LiveUnavailable("本机 TLS 证书未受信任；请配置 Riot 根证书或明确选择本机兼容模式") from exc
        except (OSError, http.client.HTTPException) as exc:
            raise LiveUnavailable("未连接到本机比赛接口，可能尚未进入游戏") from exc
        finally:
            conn.close()

    def fetch(self, stopped=lambda: False):
        data = []
        for path in PATHS:
            if stopped():
                raise PollStopped()
            data.append(self._get(path))
        if stopped():
            raise PollStopped()
        return normalize_snapshot(*data)


class LivePoller:
    """A single worker, bounded latest-value slot and explicit cancellation.

    UI uses take_latest() on its own thread. Stop invalidates pending results,
    and a new worker may start only after the old worker has completed.
    """
    def __init__(self, *, interval=3.0, retry_max=12.0):
        self.interval = max(1.0, float(interval))
        self.retry_max = max(self.interval, float(retry_max))
        self._lock = threading.Lock()
        self._thread = None
        self._event = None
        self._latest = None

    def start(self, client):
        with self._lock:
            if self._thread and self._thread.is_alive():
                return False
            stop = self._event = threading.Event()
            self._latest = ("connecting", None)
            self._thread = threading.Thread(target=self._run, args=(client, stop), daemon=True)
            self._thread.start()
            return True

    def _publish(self, stop, item):
        with self._lock:
            if self._event is stop and not stop.is_set():
                self._latest = item

    def _run(self, client, stop):
        failures = 0
        while not stop.is_set():
            try:
                snapshot = client.fetch(stop.is_set)
                self._publish(stop, ("connected", snapshot))
                failures = 0
                delay = self.interval
            except PollStopped:
                return
            except (LiveUnavailable, LiveProtocolError) as exc:
                failures += 1
                delay = min(self.retry_max, self.interval * (2 ** min(failures-1, 5)))
                self._publish(stop, ("waiting", {"message": str(exc), "retry_seconds": delay}))
            except Exception:
                delay = self.retry_max
                self._publish(stop, ("waiting", {"message": "本机接口读取失败", "retry_seconds": delay}))
            stop.wait(delay)

    def stop(self):
        with self._lock:
            if self._event:
                self._event.set()
            self._latest = None

    def running(self):
        with self._lock:
            return bool(self._thread and self._thread.is_alive())

    def take_latest(self):
        with self._lock:
            item = self._latest
            self._latest = None
            return item
