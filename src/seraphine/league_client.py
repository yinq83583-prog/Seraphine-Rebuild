"""Read-only League Client champion-select adapter over localhost LCU."""
from __future__ import annotations
import base64
import json
import os
import ssl
import urllib.request
from pathlib import Path
from typing import Any

class LCUError(RuntimeError): pass

def parse_lockfile(text: str) -> dict[str, Any]:
    parts=text.strip().split(":")
    if len(parts)!=5: raise LCUError("League Client lockfile 格式无效。")
    name,pid,port,password,protocol=parts
    if not port.isdigit() or not password or protocol not in ("http","https"):
        raise LCUError("League Client lockfile 字段无效。")
    return {"name":name,"pid":pid,"port":int(port),"password":password,"protocol":protocol}

def candidate_lockfiles() -> list[Path]:
    paths=[]
    local=os.environ.get("LOCALAPPDATA")
    if local:
        paths.append(Path(local)/"Riot Games"/"Riot Client"/"Config"/"lockfile")
    program=os.environ.get("PROGRAMFILES")
    if program:
        paths.append(Path(program)/"Riot Games"/"League of Legends"/"lockfile")
    paths.extend([
        Path("C:/Riot Games/League of Legends/lockfile"),
        Path("D:/Riot Games/League of Legends/lockfile"),
    ])
    return paths

def find_lockfile() -> Path:
    for path in candidate_lockfiles():
        if path.is_file(): return path
    raise LCUError("未找到 League Client lockfile。请先启动 Riot 客户端和英雄联盟客户端。")

class LeagueClient:
    def __init__(self,lockfile_path: str | Path | None=None,timeout: float=2.5):
        self.lockfile_path=Path(lockfile_path) if lockfile_path else None
        self.timeout=timeout

    def _credentials(self):
        path=self.lockfile_path or find_lockfile()
        try: info=parse_lockfile(path.read_text(encoding="utf-8"))
        except OSError as exc: raise LCUError(f"无法读取本机 lockfile：{exc}") from exc
        return info

    def get(self,path: str) -> Any:
        if not path.startswith("/lol-champ-select/v1/session") and not path.startswith("/lol-gameflow/v1/gameflow-phase"):
            raise LCUError("只允许读取选人会话和游戏阶段接口。")
        info=self._credentials()
        token=base64.b64encode(("riot:"+info["password"]).encode("utf-8")).decode("ascii")
        request=urllib.request.Request(
            f"https://127.0.0.1:{info['port']}{path}",
            headers={"Authorization":"Basic "+token,"Accept":"application/json"})
        context=ssl._create_unverified_context()
        try:
            with urllib.request.urlopen(request,timeout=self.timeout,context=context) as response:
                raw=response.read(2*1024*1024+1)
        except Exception as exc: raise LCUError(f"本机 League Client API 不可用：{exc}") from exc
        if len(raw)>2*1024*1024: raise LCUError("League Client 返回数据超过安全限制。")
        try:return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError,json.JSONDecodeError) as exc: raise LCUError("League Client 返回了无效 JSON。") from exc

    def champion_select(self) -> dict[str,Any]:
        phase=self.get("/lol-gameflow/v1/gameflow-phase")
        phase=phase if isinstance(phase,str) else str(phase)
        if phase!="ChampSelect":
            return {"phase":phase,"active":False,"ally_roster":[],"enemy_roster":[]}
        session=self.get("/lol-champ-select/v1/session")
        if not isinstance(session,dict): raise LCUError("选人会话结构无效。")
        my_team=session.get("myTeam") or []
        their_team=session.get("theirTeam") or []
        def roster(rows):
            result=[]
            for row in rows:
                if not isinstance(row,dict): continue
                champion_id=row.get("championId") or 0
                pick_intent=row.get("championPickIntent") or 0
                position=row.get("assignedPosition") or row.get("position") or ""
                result.append({
                    "summonerId":row.get("summonerId"),
                    "cellId":row.get("cellId"),
                    "championId":int(champion_id or 0),
                    "championPickIntent":int(pick_intent or 0),
                    "pickLocked":bool(row.get("isLocked", False)) or int(champion_id or 0)>0,
                    "position":str(position).upper(),
                    "isLocalPlayer":bool(row.get("isLocalPlayer",False)),
                    "team": "ally" if rows is my_team else "enemy",
                })
            return result
        return {"phase":phase,"active":True,"ally_roster":roster(my_team),
                "enemy_roster":roster(their_team),
                "localPlayerCellId":session.get("localPlayerCellId"),
                "timer":session.get("timer",{})}
