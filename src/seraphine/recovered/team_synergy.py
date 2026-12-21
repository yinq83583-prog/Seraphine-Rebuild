"""R58: conservative team composition synergy summaries from explicit tags."""
from __future__ import annotations
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

TAG_GROUPS={
 "engage":{"engage","initiate","hard_engage","开团","强开"},
 "peel":{"peel","protect","保护","反开"},
 "poke":{"poke","siege","远程消耗","消耗"},
 "frontline":{"frontline","tank","前排","坦克"},
 "pick":{"pick","catch","抓单","强抓"},
 "sustain":{"sustain","healing","治疗","续航"},
 "split":{"split_push","duelist","单带","分带"},
 "scaling":{"scaling","late_game","后期","大后期"},
}
def _tags(player: Mapping[str,Any]) -> set[str]:
    raw=player.get("teamfightTags") or player.get("teamfight_tags") or []
    if isinstance(raw,str): raw=[raw]
    normalized=set()
    for tag in raw:
        if not isinstance(tag,str): continue
        for group,aliases in TAG_GROUPS.items():
            if tag.strip().lower() in {x.lower() for x in aliases}:
                normalized.add(group)
    return normalized

def analyze_team_synergy(team: Sequence[Mapping[str,Any]]) -> dict[str,Any]:
    valid=[p for p in team if isinstance(p,Mapping)]
    tagged=[(p,_tags(p)) for p in valid]
    counts=Counter(tag for _,tags in tagged for tag in tags)
    def names(group):
        return [str(p.get("name") or p.get("champion") or "未知") for p,tags in tagged if group in tags]
    known=sum(bool(tags) for _,tags in tagged)
    requirements={
      "开团能力":("engage",1,"缺少明确开团标签，避免无视野强行先手。"),
      "前排承伤":("frontline",1,"未确认前排角色，团战避免正面硬接。"),
      "后排保护":("peel",1,"未确认保护能力，后排站位需要更谨慎。"),
      "远程消耗":("poke",1,"没有明确消耗标签，不建议默认按消耗阵容运营。"),
      "抓单能力":("pick",1,"缺少抓单标签，优先围绕视野和目标资源行动。"),
    }
    checks=[]
    for label,(tag,minimum,warning) in requirements.items():
        present=counts[tag]>=minimum
        checks.append({"capability":label,"present":present,"players":names(tag),
                       "note":"有明确数据支持。" if present else warning})
    strengths=[]; risks=[]
    if counts["engage"] and counts["frontline"]:
        strengths.append("已记录开团与前排标签，可围绕视野组织先手。")
    if counts["poke"] and counts["peel"]:
        strengths.append("已记录消耗与保护标签，可考虑先消耗再接目标团。")
    if counts["split"] and counts["pick"]:
        strengths.append("已记录单带与抓单标签，可通过边线压力创造人数差。")
    if not strengths: strengths.append("当前标签不足以确认稳定的阵容协同组合。")
    if not counts["peel"]: risks.append("后排保护能力尚未被数据确认。")
    if not counts["frontline"]: risks.append("前排承伤能力尚未被数据确认。")
    if not counts["engage"]: risks.append("主动开团手段尚未被数据确认。")
    coverage=round(known/len(valid)*100,1) if valid else 0.0
    return {"team_size":len(valid),"players_with_known_tags":known,"coverage_percent":coverage,
            "tag_counts":dict(counts),"capability_checks":checks,"strengths":strengths,
            "risks":risks,"data_status":"可参考" if known>=3 else "标签样本不足",
            "notice":"只总结输入中明确标注的团队标签，不从英雄名称推测技能或阵容强度。"}

def phase_curve(team: Sequence[Mapping[str,Any]]) -> dict[str,Any]:
    phases=("前期","中期","后期")
    scores={phase:0.0 for phase in phases}
    coverage={phase:0 for phase in phases}
    for player in team:
        if not isinstance(player,Mapping): continue
        raw=player.get("powerTiming") or player.get("power_timing") or {}
        if not isinstance(raw,Mapping): continue
        for phase in phases:
            value=raw.get(phase)
            if isinstance(value,(int,float)) and not isinstance(value,bool):
                scores[phase]+=float(value); coverage[phase]+=1
    known=max(coverage.values(),default=0)
    if not known:
        return {"phases":list(phases),"scores":scores,"coverage":coverage,
                "peak_phase":"数据不足","notice":"缺少逐英雄强势期数据。"}
    peak=max(phases,key=lambda p:scores[p])
    return {"phases":list(phases),"scores":{k:round(v,2) for k,v in scores.items()},
            "coverage":coverage,"peak_phase":peak,
            "notice":"各阶段分数只汇总明确提供的数据；请同时查看每阶段覆盖人数。"}
