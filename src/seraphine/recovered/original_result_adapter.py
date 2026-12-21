"""Small, conservative adapter for the original Seraphine analysis result.

Recovered from the R17 frozen executable's module metadata and return-key
constants. This is a new compatibility layer, not a decompilation of the
original module.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

TIER_ORDER = {"上等马": 0, "中等马": 1, "下等马": 2}
PLAYER_LIST_KEYS = ("sortedAlly", "sortedEnemy", "players", "team", "summoners")


def _finite_number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return number


def player_kda(player: Mapping[str, Any]) -> float | None:
    """Read aggregate KDA; derive it from game rows if available."""
    direct = _finite_number(player.get("kda"))
    if direct is not None:
        return direct
    games = player.get("games")
    if not isinstance(games, Sequence) or isinstance(games, (str, bytes)):
        return None
    totals = [0.0, 0.0, 0.0]
    valid = 0
    for game in games:
        if not isinstance(game, Mapping):
            continue
        values = [_finite_number(game.get(key)) for key in ("kills", "deaths", "assists")]
        if any(value is None for value in values):
            continue
        for index, value in enumerate(values):
            totals[index] += value
        valid += 1
    if not valid:
        return None
    return (totals[0] + totals[2]) / max(totals[1], 1.0)


def player_tier(player: Mapping[str, Any]) -> str | None:
    for key in ("label", "horse", "tier"):
        value = player.get(key)
        if value in TIER_ORDER:
            return value
    return None


def sort_horse_players(players: Sequence[Any]) -> list[Any]:
    """Sort tier first, then KDA descending; missing KDA stays last per tier."""
    indexed = list(enumerate(players))

    def sort_key(pair: tuple[int, Any]) -> tuple[int, int, float, int]:
        original_index, player = pair
        if not isinstance(player, Mapping):
            return (3, 1, 0.0, original_index)
        tier = player_tier(player)
        if tier is None:
            return (3, 1, 0.0, original_index)
        kda = player_kda(player)
        return (TIER_ORDER[tier], 1 if kda is None else 0,
                0.0 if kda is None else -kda, original_index)

    return [player for _, player in sorted(indexed, key=sort_key)]


def sort_original_analysis_result(result: Any) -> Any:
    """Sort only known player-list fields and preserve all other result values."""
    if isinstance(result, list):
        return sort_horse_players(result)
    if not isinstance(result, Mapping):
        return result

    updated = dict(result)
    for key in PLAYER_LIST_KEYS:
        value = updated.get(key)
        if isinstance(value, (list, tuple)):
            sorted_value = sort_horse_players(value)
            updated[key] = tuple(sorted_value) if isinstance(value, tuple) else sorted_value
    # In R17, ally/enemy may be summary dictionaries. Sort only if they are lists.
    for key in ("ally", "enemy"):
        value = updated.get(key)
        if isinstance(value, (list, tuple)):
            sorted_value = sort_horse_players(value)
            updated[key] = tuple(sorted_value) if isinstance(value, tuple) else sorted_value
    return updated


def install_on_analysis_module(module: Any) -> dict[str, bool]:
    """Wrap existing analyze/analyzeTeam functions without changing signatures."""
    status: dict[str, bool] = {}
    for name in ("analyze", "analyzeTeam"):
        original = getattr(module, name, None)
        if not callable(original):
            status[name] = False
            continue
        if getattr(original, "__seraphine_kda_ordering__", False):
            status[name] = True
            continue

        def make_wrapper(function: Any):
            def wrapped(*args: Any, **kwargs: Any) -> Any:
                return sort_original_analysis_result(function(*args, **kwargs))
            wrapped.__name__ = getattr(function, "__name__", "wrapped")
            wrapped.__doc__ = getattr(function, "__doc__", None)
            wrapped.__wrapped__ = function
            wrapped.__seraphine_kda_ordering__ = True
            return wrapped

        setattr(module, name, make_wrapper(original))
        status[name] = True
    return status
