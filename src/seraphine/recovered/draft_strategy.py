"""Draft roster assembly from explicit champion-selection records only."""
from __future__ import annotations
from collections.abc import Mapping, Sequence
from typing import Any
from .strategy_analysis import build_strategy_payload

LANES=("TOP","JUNGLE","MIDDLE","BOTTOM","UTILITY")
ALIASES={"TOP":"TOP","上单":"TOP","上路":"TOP","JUNGLE":"JUNGLE","打野":"JUNGLE","MIDDLE":"MIDDLE","MID":"MIDDLE","中单":"MIDDLE","中路":"MIDDLE","BOTTOM":"BOTTOM","BOT":"BOTTOM","ADC":"BOTTOM","下路":"BOTTOM","UTILITY":"UTILITY","SUPPORT":"UTILITY","辅助":"UTILITY"}

def normalize_lane(value: Any) -> str | None:
    if not isinstance(value,str): return None
    return ALIASES.get(value.strip().upper())

def validate_roster(roster: Sequence[Mapping[str,Any]]) -> dict[str,Any]:
    rows=[]; seen=set(); duplicate=[]; unknown=[]
    for player in roster:
        if not isinstance(player,Mapping): continue
        lane=normalize_lane(player.get("position") or player.get("role") or player.get("teamPosition"))
        name=player.get("name") or player.get("champion") or player.get("championName") or "未知"
        if lane is None:
            unknown.append(str(name)); continue
        if lane in seen: duplicate.append(lane)
        seen.add(lane); rows.append({**dict(player),"position":lane,"role":lane,"name":str(name)})
    missing=[lane for lane in LANES if lane not in seen]
    return {"players":rows,"complete":not missing and not duplicate and not unknown,"missing_lanes":missing,"duplicate_lanes":sorted(set(duplicate)),"unknown_positions":unknown,"player_count":len(rows)}

def build_draft_strategy_payload(ally_roster,enemy_roster,*,item_dataset=None,patch=None,enemy_threat_tags=()):
    ally=validate_roster(ally_roster); enemy=validate_roster(enemy_roster)
    ally_by={p["position"]:p for p in ally["players"]}
    enemy_by={p["position"]:p for p in enemy["players"]}
    pairs=[(ally_by[lane],enemy_by[lane]) for lane in LANES if lane in ally_by and lane in enemy_by]
    result=build_strategy_payload(pairs,ally["players"],live_item_dataset=item_dataset,expected_patch=patch,enemy_threat_tags=enemy_threat_tags)
    result["draft_validation"]={"ally":{k:v for k,v in ally.items() if k!="players"},"enemy":{k:v for k,v in enemy.items() if k!="players"}}
    result["draft_complete"]=ally["complete"] and enemy["complete"]
    result["lane_matchups"]=[{**row,"lane":pairs[i][0]["position"]} for i,row in enumerate(result["lane_matchups"])]
    result["notice"]="双方五条分路已完整匹配。" if result["draft_complete"] else "阵容或分路信息不完整；只分析已明确匹配的分路。"
    return result
