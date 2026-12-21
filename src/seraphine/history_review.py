"""Post-match history review for imported Riot Match-V5 JSON.

Offline only. Joins participants by exact PUUID and filters history to the
anchor match's same major.minor patch and queue. Never joins by display name.
"""
from __future__ import annotations
import math
from collections import defaultdict
from typing import Any

MAX_MATCHES = 500
MAX_PLAYERS_PER_MATCH = 10
POSITIONS = {"TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY", "INVALID", ""}
 
class HistoryFormatError(ValueError):
    pass

def _finite_number(value, *, integer=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        if not math.isfinite(value) or value < 0:
            return None
    except OverflowError:
        return None
    if integer and int(value) != value:
        return None
    return int(value) if integer else float(value)

def _nonempty(value, limit=160):
    if not isinstance(value, str) or not value.strip():
        return None
    return value.strip()[:limit]

def _match_doc(value: Any) -> dict:
    if not isinstance(value, dict):
        raise HistoryFormatError("每场比赛必须是 JSON 对象。")
    # Accept either a raw Match-V5 response or a wrapper with a match field.
    if isinstance(value.get("match"), dict):
        value = value["match"]
    if not isinstance(value.get("info"), dict):
        raise HistoryFormatError("缺少 Match-V5 info 对象。")
    info = value["info"]
    version = _nonempty(info.get("gameVersion"), 40)
    if not version or not version.split(".")[0].isdigit() or len(version.split(".")) < 2:
        raise HistoryFormatError("比赛缺少有效 gameVersion。")
    patch = ".".join(version.split(".")[:2])
    queue_id = _finite_number(info.get("queueId"), integer=True)
    if queue_id is None:
        raise HistoryFormatError("比赛缺少有效 queueId。")
    participants = info.get("participants")
    if not isinstance(participants, list) or not 1 <= len(participants) <= MAX_PLAYERS_PER_MATCH:
        raise HistoryFormatError("participants 数量无效。")
    metadata = value.get("metadata")
    match_id = _nonempty(metadata.get("matchId"), 100) if isinstance(metadata, dict) else None
    if not match_id:
        match_id = _nonempty(info.get("gameId"), 100)
    if not match_id:
        raise HistoryFormatError("比赛缺少 matchId/gameId，无法可靠去重。")
    rows, seen = [], set()
    for p in participants:
        if not isinstance(p, dict):
            raise HistoryFormatError("participant 必须为对象。")
        puuid = _nonempty(p.get("puuid"), 256)
        if not puuid or puuid in seen:
            raise HistoryFormatError("每场比赛必须包含唯一且非空的 participant PUUID。")
        seen.add(puuid)
        position = _nonempty(p.get("teamPosition"), 24) or _nonempty(p.get("individualPosition"), 24) or ""
        if position not in POSITIONS:
            position = ""
        stats = {}
        for key in ("kills", "deaths", "assists", "totalMinionsKilled", "neutralMinionsKilled", "goldEarned", "totalDamageDealtToChampions"):
            stats[key] = _finite_number(p.get(key), integer=True)
        win = p.get("win") if isinstance(p.get("win"), bool) else None
        items = []
        for i in range(7):
            item = _finite_number(p.get(f"item{i}"), integer=True)
            if item is not None:
                items.append(item)
        rows.append({
            "puuid": puuid,
            "riot_id": _nonempty(p.get("riotIdGameName"), 80),
            "tag_line": _nonempty(p.get("riotIdTagline"), 32),
            "champion": _nonempty(p.get("championName"), 80),
            "position": position,
            "team_id": _finite_number(p.get("teamId"), integer=True),
            "win": win,
            "stats": stats,
            "items": items,
        })
    duration = _finite_number(info.get("gameDuration"))
    if duration is None or duration <= 0:
        raise HistoryFormatError("比赛时长无效。")
    return {
        "match_id": match_id,
        "patch": patch,
        "game_version": version,
        "queue_id": queue_id,
        "game_mode": _nonempty(info.get("gameMode"), 40),
        "duration": duration,
        "game_creation": _finite_number(info.get("gameCreation"), integer=True),
        "participants": rows,
    }

def load_match_documents(value: Any) -> list[dict]:
    """Normalize one match, a list, or {'matches': [...]} without guessing."""
    if isinstance(value, dict) and isinstance(value.get("matches"), list):
        values = value["matches"]
    elif isinstance(value, list):
        values = value
    else:
        values = [value]
    if not 1 <= len(values) <= MAX_MATCHES:
        raise HistoryFormatError(f"比赛数量必须在 1 到 {MAX_MATCHES} 场之间。")
    normalized = [_match_doc(v) for v in values]
    ids = [m["match_id"] for m in normalized]
    if len(ids) != len(set(ids)):
        raise HistoryFormatError("导入数据包含重复 matchId。")
    return normalized

def _ratio(kills, deaths, assists):
    if kills is None or deaths is None or assists is None:
        return None
    return round((kills + assists) / max(deaths, 1), 2)

def _performance_profile(sample_count, kda_average, win_rate, cs_per_min_average):
    """Conservative descriptive heuristics; never claim causal matchup advantage."""
    if sample_count < 5:
        return {
            "confidence": "low_sample",
            "strengths": [],
            "weaknesses": [],
            "response_plan": ["至少积累 5 场同版本、同队列历史数据后再判断个人稳定优势。"],
            "notice": f"仅 {sample_count} 场有效样本，暂不生成个人强弱结论。",
        }
    strengths, weaknesses, plan = [], [], []
    if kda_average is not None:
        if kda_average >= 4.0:
            strengths.append("历史 KDA 表现较好")
        elif kda_average < 2.0:
            weaknesses.append("历史 KDA 偏低")
            plan.append("优先降低无收益阵亡，避免单人先手和无视野接团。")
    if win_rate is not None:
        if win_rate >= 55.0:
            strengths.append("同版本同队列历史胜率较高")
        elif win_rate < 45.0:
            weaknesses.append("同版本同队列历史胜率偏低")
            plan.append("复盘失败对局的阵容选择、目标交换和中期决策。")
    if cs_per_min_average is not None:
        if cs_per_min_average >= 7.0:
            strengths.append("历史补刀效率较高")
        elif cs_per_min_average < 5.0:
            weaknesses.append("历史补刀效率有提升空间")
            plan.append("优先练习安全补刀与回线节奏，避免为无把握换血损失兵线。")
    if not strengths and not weaknesses:
        plan.append("当前指标未达到明显强弱阈值，结合具体对局录像和分路样本判断。")
    elif strengths and not weaknesses:
        plan.append("保持当前有效习惯，继续观察不同对手和阵容下的表现，避免仅凭总体数据过度自信。")
    elif weaknesses and not strengths:
        plan.append("优先针对已出现的弱项制定一项可执行训练目标，再用后续同版本对局验证变化。")
    return {
        "confidence": "sample_based",
        "strengths": strengths,
        "weaknesses": weaknesses,
        "response_plan": plan,
        "notice": "仅为历史统计描述，不代表英雄克制或单局结果预测。",
    }

def _recent_trend(samples):
    """Compare last five games with the prior five; requires ten dated samples."""
    dated = [(m.get("game_creation"), p, m) for p, m in samples if m.get("game_creation") is not None]
    dated.sort(key=lambda row: row[0])
    if len(dated) < 10:
        return {"confidence": "low_sample", "sample_count": len(dated), "notice": "至少需要 10 场带时间戳的同版本、同队列比赛。", "metrics": {}}
    def summarize(rows):
        kdas = [_ratio(p["stats"]["kills"], p["stats"]["deaths"], p["stats"]["assists"]) for _, p, _ in rows]
        kdas = [v for v in kdas if v is not None]
        wins = [p["win"] for _, p, _ in rows if p["win"] is not None]
        cs = []
        for _, p, m in rows:
            a, b = p["stats"]["totalMinionsKilled"], p["stats"]["neutralMinionsKilled"]
            if a is not None and b is not None and m["duration"] > 0:
                cs.append((a + b) / (m["duration"] / 60))
        return {"kda": round(sum(kdas) / len(kdas), 2) if kdas else None,
                "win_rate": round(sum(wins) / len(wins) * 100, 1) if wins else None,
                "cs_per_min": round(sum(cs) / len(cs), 2) if cs else None}
    previous, recent = summarize(dated[-10:-5]), summarize(dated[-5:])
    changes = {}
    for key in ("kda", "win_rate", "cs_per_min"):
        before, after = previous[key], recent[key]
        changes[key] = round(after - before, 2) if before is not None and after is not None else None
    series = []
    for _, player, match in dated[-10:]:
        cs, jungle = player["stats"]["totalMinionsKilled"], player["stats"]["neutralMinionsKilled"]
        series.append({
            "date": _,
            "kda": _ratio(player["stats"]["kills"], player["stats"]["deaths"], player["stats"]["assists"]),
            "win": player["win"],
            "cs_per_min": round((cs + jungle) / (match["duration"] / 60), 2) if cs is not None and jungle is not None else None,
        })
    return {"confidence": "comparative", "sample_count": len(dated),
            "previous_five": previous, "recent_five": recent, "change": changes,
            "recent_series": series,
            "notice": "最近 5 场与此前 5 场比较；仅描述变化，不代表因果关系。"}


def review_match(anchor_value: Any, history_value: Any) -> dict:
    """Review all ten anchor participants against same-patch/same-queue history."""
    anchor = _match_doc(anchor_value)
    history = load_match_documents(history_value)
    eligible = [
        m for m in history
        if m["match_id"] != anchor["match_id"]
        and m["patch"] == anchor["patch"]
        and m["queue_id"] == anchor["queue_id"]
    ]
    players = []
    for current in anchor["participants"]:
        samples = []
        for match in eligible:
            found = next((p for p in match["participants"] if p["puuid"] == current["puuid"]), None)
            if found is not None:
                samples.append(found)
        kdas = [_ratio(p["stats"]["kills"], p["stats"]["deaths"], p["stats"]["assists"]) for p in samples]
        valid_kdas = [v for v in kdas if v is not None]
        wins = [p["win"] for p in samples if p["win"] is not None]
        cs_rates = []
        for p, match in zip(samples, [m for m in eligible if any(x["puuid"] == current["puuid"] for x in m["participants"])]):
            cs = p["stats"]["totalMinionsKilled"]
            jungle = p["stats"]["neutralMinionsKilled"]
            if cs is not None and jungle is not None:
                cs_rates.append(round((cs + jungle) / (match["duration"] / 60), 2))
        champion_counts = defaultdict(int)
        champion_stats = defaultdict(lambda: {"games": 0, "wins": 0, "losses": 0, "kda_total": 0.0, "kda_count": 0})
        matchup_counts = defaultdict(lambda: {"games": 0, "wins": 0, "losses": 0})
        item_counts = defaultdict(int)
        for match in eligible:
            own = next((p for p in match["participants"] if p["puuid"] == current["puuid"]), None)
            if own is None:
                continue
            if own["champion"] == current["champion"]:
                for item in own["items"]:
                    if item:
                        item_counts[item] += 1
            # Compare only opposing players in the same recorded lane.
            if own["position"] and own["team_id"] is not None:
                enemies = [p for p in match["participants"]
                           if p["team_id"] is not None and p["team_id"] != own["team_id"]
                           and p["position"] == own["position"] and p["champion"]]
                if len(enemies) == 1:
                    enemy = enemies[0]
                    bucket = matchup_counts[enemy["champion"]]
                    bucket["games"] += 1
                    if own["win"] is True:
                        bucket["wins"] += 1
                    elif own["win"] is False:
                        bucket["losses"] += 1
        for p in samples:
            if p["champion"]:
                champion_counts[p["champion"]] += 1
                bucket = champion_stats[p["champion"]]
                bucket["games"] += 1
                if p["win"] is True: bucket["wins"] += 1
                elif p["win"] is False: bucket["losses"] += 1
                value = _ratio(p["stats"]["kills"], p["stats"]["deaths"], p["stats"]["assists"])
                if value is not None:
                    bucket["kda_total"] += value
                    bucket["kda_count"] += 1
        champion_proficiency = [
            {"champion": champ, "games": stats["games"],
             "win_rate": round(stats["wins"] / (stats["wins"] + stats["losses"]) * 100, 1) if stats["wins"] + stats["losses"] else None,
             "average_kda": round(stats["kda_total"] / stats["kda_count"], 2) if stats["kda_count"] else None,
             "confidence": "sample_based" if stats["games"] >= 5 else "low_sample"}
            for champ, stats in sorted(champion_stats.items(), key=lambda kv: (-kv[1]["games"], kv[0]))[:8]
        ]
        matchup_samples = [
            {"enemy_champion": champ, **stats,
             "win_rate": round(stats["wins"] / (stats["wins"] + stats["losses"]) * 100, 1)
                         if stats["wins"] + stats["losses"] else None,
             "reliability": "usable" if stats["games"] >= 5 else "low_sample"}
            for champ, stats in sorted(matchup_counts.items(), key=lambda kv: (-kv[1]["games"], kv[0]))
        ]
        players.append({
            "puuid": current["puuid"],
            "riot_id": current["riot_id"],
            "tag_line": current["tag_line"],
            "champion": current["champion"],
            "position": current["position"],
            "team_id": current["team_id"],
            "current": {
                "kda": _ratio(current["stats"]["kills"], current["stats"]["deaths"], current["stats"]["assists"]),
                "kills": current["stats"]["kills"], "deaths": current["stats"]["deaths"],
                "assists": current["stats"]["assists"], "win": current["win"],
                "items": current["items"],
            },
            "history": {
                "sample_count": len(samples),
                "kda_average": round(sum(valid_kdas) / len(valid_kdas), 2) if valid_kdas else None,
                "win_rate": round(sum(wins) / len(wins) * 100, 1) if wins else None,
                "cs_per_min_average": round(sum(cs_rates) / len(cs_rates), 2) if cs_rates else None,
                "champion_samples": dict(sorted(champion_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:5]),
                "champion_proficiency": champion_proficiency,
                "same_lane_matchups": matchup_samples[:8],
                "performance_profile": _performance_profile(len(samples), round(sum(valid_kdas) / len(valid_kdas), 2) if valid_kdas else None, round(sum(wins) / len(wins) * 100, 1) if wins else None, round(sum(cs_rates) / len(cs_rates), 2) if cs_rates else None),
                "recent_trend": _recent_trend([(p, m) for m in eligible for p in m["participants"] if p["puuid"] == current["puuid"]]),
                "same_champion_item_samples": [
                    {"item_id": item, "appearances": count}
                    for item, count in sorted(item_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:6]
                ],
            },
        })
    # Relative ranks compare only the ten participants in this imported match.
    # Missing history metrics are excluded, never coerced to zero.
    for metric in ("kda_average", "win_rate", "cs_per_min_average"):
        available = [(p["history"][metric], p) for p in players if p["history"][metric] is not None]
        available.sort(key=lambda item: item[0], reverse=True)
        previous_value = None
        previous_rank = 0
        for index, (value, player) in enumerate(available, start=1):
            rank = previous_rank if value == previous_value else index
            player["history"].setdefault("relative_ranks", {})[metric] = {"rank": rank, "out_of": len(available)}
            previous_value, previous_rank = value, rank
        for player in players:
            player["history"].setdefault("relative_ranks", {}).setdefault(metric, None)

    # Compare each recorded lane independently; missing data is never treated as zero.
    lane_comparison = []
    for lane in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"):
        sides = {}
        for team_id, side_name in ((100, "blue"), (200, "red")):
            row = next((p for p in players if p["position"] == lane and p["team_id"] == team_id), None)
            sides[side_name] = ({
                "player": row["riot_id"] or row["puuid"][:12],
                "sample_count": row["history"]["sample_count"],
                "kda": row["history"]["kda_average"],
                "win_rate": row["history"]["win_rate"],
                "cs_per_min": row["history"]["cs_per_min_average"],
                "champion": row["champion"],
            } if row else None)
        blue, red = sides["blue"], sides["red"]
        comparable = bool(blue and red and blue["sample_count"] >= 5 and red["sample_count"] >= 5)
        evidence = []
        if comparable:
            for metric in ("kda", "win_rate", "cs_per_min"):
                left, right = blue[metric], red[metric]
                if left is not None and right is not None:
                    evidence.append({"metric": metric, "blue": left, "red": right, "difference": round(left-right, 2)})
        lane_comparison.append({
            "lane": lane, "blue": blue, "red": red,
            "confidence": "sample_based" if comparable and evidence else "low_sample",
            "verdict": "数据可比较" if comparable and evidence else "样本不足",
            "evidence": evidence,
            "response_plan": ["按该分路可验证的历史差异调整风险预算；仍需结合当前等级、兵线、装备与打野位置。"] if comparable and evidence else ["该分路历史样本不足，不判断强弱；先稳健补刀、保持视野，并根据实时兵线和人数差决策。"],
        })
    return {
        "format": "seraphine-post-match-review-r53",
        "source": "imported Riot Match-V5 JSON; offline analysis",
        "anchor": {"match_id": anchor["match_id"], "patch": anchor["patch"],
                   "game_version": anchor["game_version"], "queue_id": anchor["queue_id"],
                   "game_mode": anchor["game_mode"], "duration": anchor["duration"]},
        "filter": {"same_patch": anchor["patch"], "same_queue_id": anchor["queue_id"],
                   "exact_puuid": True, "excluded_anchor_match": True},
        "eligible_history_match_count": len(eligible),
        "players": players,
        "lane_comparison": lane_comparison,
        "availability": {"live_data": False, "historical_data": True,
                         "patch_mixing": False, "queue_mixing": False,
                         "name_based_identity": False},
    }
