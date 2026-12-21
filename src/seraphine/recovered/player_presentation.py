"""Presentation model for the recovered match analysis.

This layer formats facts already supplied by the original analyzer or live game
data. It deliberately does not invent champion matchups, patch builds, or KDA.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .original_result_adapter import player_kda, player_tier, sort_horse_players

_FIELD_ALIASES = {
    "puuid": ("puuid", "playerId", "player_id"),
    "summoner_id": ("summonerId", "summoner_id"),
    "name": ("name", "summonerName", "gameName"),
    "tag": ("tagLine", "tag", "riotTag"),
    "champion_id": ("championId", "champion_id"),
    "champion": ("championName", "champion", "characterName"),
    "position": ("positionName", "position", "selectedPosition"),
    "rank": ("rankText", "rank", "tierText"),
    "tier": ("label", "horse", "tier"),
    "score": ("rankScoreFinal", "score"),
    "rank_score": ("rankScore", "rank_score"),
    "form_score": ("formScore", "form_score"),
    "momentum_score": ("momentumScore", "momentum_score"),
    "champion_score": ("championScore", "champion_score"),
    "percentile": ("percentile",),
    "lobby_rank": ("lobbyRank", "lobby_rank"),
    "win_rate": ("winRate", "win_rate"),
    "raw_win_rate": ("rawWinRate", "raw_win_rate"),
    "champion_win_rate": ("championWinRate", "champion_win_rate"),
    "games": ("games", "gameCount", "game_count"),
    "confidence": ("confidence",),
    "is_ally": ("isAlly", "is_ally"),
    "kills": ("kills",),
    "deaths": ("deaths",),
    "assists": ("assists",),
    "strengths": ("strengths", "advantages", "pros"),
    "weaknesses": ("weaknesses", "disadvantages", "cons"),
    "lane_advantage": ("laneAdvantage", "lane_advantage", "verdict"),
    "response_plan": ("responsePlan", "response_plan", "counterPlan"),
    "power_spike": ("powerSpike", "power_spike", "timing"),
    "items": ("recommendedItems", "items", "build"),
}


def _first_present(source: Mapping[str, Any], keys: Sequence[str]) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, "", [], {}):
            return value
    return None


def _text(value: Any) -> str | None:
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        values = [str(x).strip() for x in value if x not in (None, "")]
        return "、".join(values) if values else None
    return None


def _number_text(value: Any) -> str | None:
    number = player_kda({"kda": value})
    return f"{number:.2f}" if number is not None else None


def build_player_card(player: Mapping[str, Any]) -> dict[str, Any]:
    """Create one compact, display-safe player card, omitting unknown fields."""
    card: dict[str, Any] = {}
    for output, aliases in _FIELD_ALIASES.items():
        value = _first_present(player, aliases)
        if output == "tier":
            value = player_tier(player) or value
        if output == "strengths" or output == "weaknesses":
            value = _text(value)
        elif output in ("lane_advantage", "response_plan", "power_spike"):
            value = _text(value)
        elif output == "items":
            value = _text(value)
        elif output in ("summoner_id", "puuid"):
            value = str(value) if value is not None else None
        if value is not None:
            card[output] = value

    kda = player_kda(player)
    if kda is not None:
        card["kda"] = round(kda, 2)
        card["kda_text"] = _number_text(kda)
    return card


def build_match_analysis_view(result: Any, *, max_players: int = 10) -> dict[str, Any]:
    """Build the detailed opening-game payload without fabricating missing facts."""
    if not isinstance(result, Mapping):
        return {"players": [], "lanes": [], "summary": {}}

    players: list[Mapping[str, Any]] = []
    for key in ("sortedAlly", "sortedEnemy"):
        value = result.get(key)
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
            players.extend(x for x in value if isinstance(x, Mapping))
    if not players:
        value = result.get("players")
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
            players = [x for x in value if isinstance(x, Mapping)]

    # Preserve side grouping while applying the agreed tier/KDA ordering.
    ordered: list[Mapping[str, Any]] = []
    for key in ("sortedAlly", "sortedEnemy"):
        value = result.get(key)
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
            ordered.extend(x for x in sort_horse_players(value) if isinstance(x, Mapping))
    if not ordered:
        ordered = [x for x in sort_horse_players(players) if isinstance(x, Mapping)]

    lanes = result.get("lanes")
    lane_cards: list[dict[str, Any]] = []
    if isinstance(lanes, Sequence) and not isinstance(lanes, (str, bytes)):
        for lane in lanes:
            if not isinstance(lane, Mapping):
                continue
            item = {}
            for key in ("positionName", "position", "verdict", "allyName",
                        "enemyName", "allyScore", "enemyScore", "diff"):
                if lane.get(key) is not None:
                    item[key] = lane[key]
            if item:
                lane_cards.append(item)

    summary = {}
    for key in ("allySummary", "enemySummary", "mvp", "weakest"):
        if result.get(key) is not None:
            summary[key] = result[key]

    return {
        "players": [build_player_card(p) for p in ordered[:max(0, max_players)]],
        "lanes": lane_cards,
        "summary": summary,
    }


def build_compact_overlay(view: Mapping[str, Any], *, max_players: int = 5) -> dict[str, Any]:
    """Small overlay payload: matchup headline plus a short player list."""
    players = view.get("players", [])
    lanes = view.get("lanes", [])
    return {
        "players": list(players[:max(0, max_players)]) if isinstance(players, list) else [],
        "lanes": list(lanes[:5]) if isinstance(lanes, list) else [],
        "summary": view.get("summary", {}),
    }
