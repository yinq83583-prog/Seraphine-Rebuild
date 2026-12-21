"""Evidence-gated supplemental lane and team strategy.

This module is a new presentation helper, not a replacement for R17 scoring.
It only makes comparative claims when explicit stats and sample counts exist.
Champion-specific counters and builds are disabled unless a patch-stamped
item/counter dataset is supplied by a trusted data provider.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from math import isfinite
from typing import Any

PHASES = ("前期", "中期", "后期")


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if isfinite(result) else None


def _first(row: Mapping[str, Any], *keys: str) -> float | None:
    for key in keys:
        value = _number(row.get(key))
        if value is not None:
            return value
    return None


def _rate(value: float | None) -> float | None:
    if value is None:
        return None
    return value * 100.0 if 0.0 <= value <= 1.0 else value


def analyze_lane_pair(
    ally: Mapping[str, Any], enemy: Mapping[str, Any], *, min_games: int = 5
) -> dict[str, Any]:
    """Compare supplied player/champion records; no champion-name guessing."""
    ag = int(_first(ally, "games", "gameCount", "matches") or 0)
    eg = int(_first(enemy, "games", "gameCount", "matches") or 0)
    aw = _rate(_first(ally, "winRate", "win_rate", "wr"))
    ew = _rate(_first(enemy, "winRate", "win_rate", "wr"))
    ak, ek = _first(ally, "kda"), _first(enemy, "kda")
    ad = _first(ally, "goldDiffAt15", "gold_diff_15", "gd15")
    ed = _first(enemy, "goldDiffAt15", "gold_diff_15", "gd15")
    evidence: list[dict[str, Any]] = []
    normalized: list[float] = []
    for metric, left, right, scale in (
        ("win_rate", aw, ew, 10.0),
        ("kda", ak, ek, 1.0),
        ("gold_diff_15", ad, ed, 500.0),
    ):
        if left is not None and right is not None:
            delta = left - right
            evidence.append({"metric": metric, "ally": left, "enemy": right,
                             "difference": round(delta, 3)})
            normalized.append(max(-1.0, min(1.0, delta / scale)))
    enough = ag >= min_games and eg >= min_games
    score = sum(normalized) / len(normalized) if normalized else None
    if not evidence:
        verdict = "数据不足"
    elif not enough:
        verdict = "样本不足"
    elif score is not None and score >= 0.2:
        verdict = "我方数据占优"
    elif score is not None and score <= -0.2:
        verdict = "对方数据占优"
    else:
        verdict = "数据接近"
    return {
        "ally": ally.get("name") or ally.get("champion") or "我方",
        "enemy": enemy.get("name") or enemy.get("champion") or "对手",
        "verdict": verdict,
        "score": round(score, 3) if score is not None else None,
        "confidence": "中" if enough and len(evidence) >= 2 else ("低" if evidence else "无"),
        "sample": {"ally": ag, "enemy": eg, "minimum": min_games},
        "evidence": evidence,
    }


def lane_response_plan(matchup: Mapping[str, Any]) -> dict[str, Any]:
    verdict = matchup.get("verdict", "数据不足")
    plans = {
        "我方数据占优": (
            "主动争取优势",
            ["利用已验证的统计优势争取换血和线权。",
             "有视野且队友可跟进时扩大资源收益。",
             "持续压线前确认敌方打野位置。"],
            ["不要把历史统计优势当作必胜保证。"],
        ),
        "对方数据占优": (
            "稳健控线、等待机会",
            ["优先保证补刀与经验，避免无视野长距离压线。",
             "等待队友视野或人数优势再主动换血。",
             "结合等级、装备和关键技能状态选择交战。"],
            ["避免在对方人数或关键技能优势时强行接战。"],
        ),
        "数据接近": (
            "均势运营",
            ["以补刀、兵线和视野建立小优势。",
             "根据打野位置与技能冷却决定换血。",
             "优先争取可控的河道视野。"],
            ["不要仅凭单项统计认定对线必然占优。"],
        ),
    }
    if verdict not in plans:
        posture, actions, avoid = (
            "先补足数据",
            ["暂不判断双方强弱。", "结合实时等级、装备、兵线和技能状态决策。"],
            ["不要依据缺失或极少样本输出英雄克制结论。"],
        )
    else:
        posture, actions, avoid = plans[verdict]
    return {"posture": posture, "actions": actions, "avoid": avoid,
            "evidence": list(matchup.get("evidence", [])),
            "confidence": matchup.get("confidence", "无"),
            "data_status": verdict}


def summarize_power_timing(team: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    scores = {phase: 0.0 for phase in PHASES}
    known = 0
    details = []
    for player in team:
        raw = player.get("powerTiming") or player.get("power_timing")
        if not isinstance(raw, Mapping):
            continue
        values = {phase: _number(raw.get(phase)) for phase in PHASES}
        if all(value is None for value in values.values()):
            continue
        known += 1
        for phase, value in values.items():
            if value is not None:
                scores[phase] += value
        details.append({"player": player.get("name") or player.get("champion") or "未知",
                        "scores": {k: v for k, v in values.items() if v is not None}})
    if not known:
        return {"peak_phase": "数据不足", "scores": scores, "known_players": 0,
                "team_size": len(team), "details": [],
                "summary": "缺少已验证的英雄强势期数据，暂不判断阵容发力时间。"}
    peak = max(PHASES, key=lambda phase: scores[phase])
    return {"peak_phase": peak, "scores": {k: round(v, 2) for k, v in scores.items()},
            "known_players": known, "team_size": len(team), "details": details,
            "summary": f"已有 {known}/{len(team)} 名队员提供强势期数据，统计峰值为{peak}。"}


def summarize_teamfight(team: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    players = []
    for player in team:
        raw = player.get("teamfightTags") or player.get("teamfight_tags") or []
        if isinstance(raw, str):
            raw = [raw]
        tags = [str(tag) for tag in raw if isinstance(tag, (str, int, float))]
        for tag in tags:
            counts[tag] = counts.get(tag, 0) + 1
        players.append({"name": player.get("name") or player.get("champion") or "未知",
                        "role": player.get("role") or player.get("position") or "未知",
                        "tags": tags})
    styles = [
        (sum(counts.get(x, 0) for x in ("engage", "initiate", "开团")), "强开团"),
        (sum(counts.get(x, 0) for x in ("poke", "远程消耗")), "远程消耗"),
        (sum(counts.get(x, 0) for x in ("split_push", "单带")), "分带牵制"),
    ]
    score, style = max(styles, default=(0, "数据不足"))
    if score == 0:
        style = "数据不足"
    return {"style": style, "tag_counts": counts, "players": players,
            "data_complete": bool(counts),
            "summary": f"根据已提供标签，主要团战风格：{style}。" if counts
                       else "缺少团队作战标签，暂不判断团战风格。"}


def validate_patch_dataset(
    dataset: Mapping[str, Any] | None, expected_patch: str | None = None
) -> dict[str, Any]:
    dataset = dataset or {}
    patch = str(dataset.get("patch") or "").strip()
    updated = str(dataset.get("updatedAt") or dataset.get("updated_at") or "").strip()
    source = str(dataset.get("source") or "").strip()
    valid = (bool(patch) and (expected_patch is None or patch == expected_patch)
             and bool(updated) and bool(source)
             and isinstance(dataset.get("items"), Mapping)
             and isinstance(dataset.get("counters"), Mapping))
    return {"ready": valid, "patch": patch or None, "updated_at": updated or None,
            "source": source or None,
            "message": "版本数据已验证" if valid else "版本数据缺失、过期或不匹配，已禁用装备推荐"}


def build_strategy_payload(
    lane_pairs: Sequence[tuple[Mapping[str, Any], Mapping[str, Any]]] = (),
    team: Sequence[Mapping[str, Any]] = (),
    *,
    live_item_dataset: Mapping[str, Any] | None = None,
    expected_patch: str | None = None,
    enemy_threat_tags: Sequence[str] = (),
) -> dict[str, Any]:
    matchups = [analyze_lane_pair(a, e) for a, e in lane_pairs]
    plans = [lane_response_plan(row) for row in matchups]
    status = validate_patch_dataset(live_item_dataset, expected_patch)
    recommendations = []
    if status["ready"]:
        items = live_item_dataset["items"]
        counters = live_item_dataset["counters"]
        for threat in enemy_threat_tags:
            for item_id in counters.get(str(threat), []):
                item = items.get(str(item_id))
                if isinstance(item, Mapping):
                    recommendations.append({"threat": str(threat), "item_id": str(item_id),
                                             "item_name": item.get("name") or str(item_id),
                                             "reason": item.get("reason") or item.get("counterReason") or ""})
    return {
        "lane_matchups": matchups,
        "lane_plans": plans,
        "power_timing": summarize_power_timing(team),
        "teamfight": summarize_teamfight(team),
        "item_recommendations": {"enabled": status["ready"], "status": status,
                                 "items": recommendations},
        "source": "supplemental evidence-based strategy",
    }
