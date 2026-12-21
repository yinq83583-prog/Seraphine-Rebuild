"""Single presentation entry point joining R17 analysis and native coaching APIs."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .match_report_bridge import build_match_report_extension
from .player_presentation import build_compact_overlay, build_match_analysis_view


def build_unified_match_payload(
    analysis: Mapping[str, Any],
    champion_repository: Any,
    match_report_module: Any,
    *,
    max_overlay_players: int = 5,
    no_lanes: bool = False,
) -> dict[str, Any]:
    """Create the detailed and compact views from one original analysis result."""
    full = build_match_analysis_view(analysis)
    extension = build_match_report_extension(
        analysis, champion_repository, match_report_module, no_lanes=no_lanes
    )
    full["coaching"] = extension["player_coaching"]
    full["lane_plans"] = extension["lane_plans"]
    full["team_play_plans"] = extension["team_play_plans"]
    full["team_timing"] = extension["team_timing"]
    full["detailed_messages"] = extension["detailed_messages"]

    overlay = build_compact_overlay(full, max_players=max_overlay_players)
    overlay["coaching"] = extension["player_coaching"][:max_overlay_players]
    overlay["team_timing"] = extension["team_timing"]
    overlay["team_play_plans"] = extension["team_play_plans"]

    return {
        "full": full,
        "overlay": overlay,
        "source": "R17 analysis + R17 match_report",
    }
