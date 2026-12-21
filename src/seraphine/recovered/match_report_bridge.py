"""Bridge the confirmed R17 match_report API into shared presentation payloads.

This adapter reuses the original R17 coaching and timing functions. It does
not invent champion counters, item builds, or patch-specific recommendations.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def _call(function: Any, *args: Any, **kwargs: Any) -> Any:
    if not callable(function):
        return None
    try:
        return function(*args, **kwargs)
    except (TypeError, ValueError, KeyError, AttributeError):
        return None


def _sequence(value: Any) -> Sequence[Any]:
    return value if isinstance(value, Sequence) and not isinstance(value, (str, bytes)) else ()


def build_match_report_extension(
    analysis: Mapping[str, Any],
    champion_repository: Any,
    match_report_module: Any,
    *,
    include_win_rate: bool = True,
    include_lanes: bool = True,
    include_composition: bool = True,
    include_advice: bool = True,
    include_prediction: bool = True,
    no_lanes: bool = False,
) -> dict[str, Any]:
    """Reuse original R17 report/coaching/timing APIs and return safe payload."""
    detailed = _call(
        getattr(match_report_module, "buildDetailedMessages", None),
        analysis,
        champion_repository,
        includeWinRate=include_win_rate,
        includeLanes=include_lanes,
        includeComposition=include_composition,
        includeAdvice=include_advice,
        includePrediction=include_prediction,
    )
    detailed_lines = [
        str(line) for line in _sequence(detailed) if line not in (None, "")
    ]

    ally = _sequence(analysis.get("ally", []))
    enemy = _sequence(analysis.get("enemy", []))
    lanes = _sequence(analysis.get("lanes", []))

    lane_plans = []
    lane_advice = getattr(match_report_module, "laneAdvice", None)
    for lane in lanes:
        if not isinstance(lane, Mapping):
            continue
        position = lane.get("position") or lane.get("positionName")
        verdict = lane.get("verdict", "待定")
        own = lane.get("ally") or {}
        opposing = lane.get("enemy") or {}
        advice = _call(lane_advice, position, verdict, own, opposing, champion_repository)
        if advice:
            lane_plans.append({
                "position": position,
                "verdict": verdict,
                "advice": str(advice),
            })

    team_plans = _call(
        getattr(match_report_module, "teamPlayPlans", None),
        ally, enemy, champion_repository, no_lanes,
    )
    timing = _call(
        getattr(match_report_module, "teamTiming", None),
        ally, enemy, champion_repository, no_lanes,
        _sequence(analysis.get("allyChampions", [])),
        _sequence(analysis.get("enemyChampions", [])),
    )

    # The original _laneContext(analysis) builds the exact context shape
    # expected by playerCoaching; use it rather than inventing a new structure.
    context = _call(getattr(match_report_module, "_laneContext", None), analysis)
    player_coaching = getattr(match_report_module, "playerCoaching", None)
    coached_players = []
    for side, players in (("ally", ally), ("enemy", enemy)):
        for player in players:
            if not isinstance(player, Mapping):
                continue
            advice = _call(
                player_coaching, player, champion_repository, side == "ally",
                context, no_lanes,
            )
            if advice:
                coached_players.append({
                    "side": side,
                    "summoner_id": player.get("puuid") or player.get("summonerId"),
                    "name": player.get("name") or player.get("summonerName"),
                    "advice": str(advice),
                })

    return {
        "detailed_messages": detailed_lines,
        "lane_plans": lane_plans,
        "team_play_plans": team_plans if isinstance(team_plans, (str, list, tuple, dict)) else None,
        "team_timing": timing if isinstance(timing, (str, list, tuple, dict)) else None,
        "player_coaching": coached_players,
        "source": "R17 app.lol.match_report",
    }
