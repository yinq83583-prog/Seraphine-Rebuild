"""Application-facing facade for the recovered R17 analysis runtime.

The facade keeps original analysis results authoritative and produces one shared
presentation payload for the detailed view and compact overlay.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from types import SimpleNamespace
from typing import Any

from pathlib import Path

from .module_loader import load_original_analysis, load_original_match_report
from .unified_match_payload import build_unified_match_payload
from .strategy_analysis import build_strategy_payload


class R17Runtime:
    """Thin orchestration layer around the original R17 analysis module."""

    def __init__(
        self,
        analysis_module: Any,
        *,
        match_report_module: Any = None,
        champion_repository: Any = None,
        max_overlay_players: int = 5,
    ) -> None:
        analyze = getattr(analysis_module, "analyze", None)
        analyze_team = getattr(analysis_module, "analyzeTeam", None)
        if not callable(analyze) or not callable(analyze_team):
            raise TypeError("R17 analysis module must expose analyze and analyzeTeam")
        self.analysis_module = analysis_module
        self.match_report_module = (
            match_report_module if match_report_module is not None else SimpleNamespace()
        )
        self.champion_repository = champion_repository
        self.max_overlay_players = max(0, int(max_overlay_players))

    @classmethod
    def from_embedded(
        cls,
        encoded_path: str | None = None,
        *,
        match_report_module: Any = None,
        champion_repository: Any = None,
        max_overlay_players: int = 5,
        match_report_pyc_path: str | None = None,
    ) -> "R17Runtime":
        """Load the frozen original analyzer and construct the app facade."""
        if match_report_module is None:
            if match_report_pyc_path is None:
                repo_root = Path(__file__).resolve().parents[3]
                candidate = repo_root / "recovery-input" / "app_lol_match_report.pyc"
                if candidate.is_file():
                    match_report_pyc_path = str(candidate)
            if match_report_pyc_path is not None:
                match_report_module = load_original_match_report(match_report_pyc_path)
        return cls(
            load_original_analysis(encoded_path),
            match_report_module=match_report_module,
            champion_repository=champion_repository,
            max_overlay_players=max_overlay_players,
        )

    def analyze_match(
        self,
        ally: Sequence[Mapping[str, Any]],
        enemy: Sequence[Mapping[str, Any]],
        *,
        no_lanes: bool = False,
        strategy_context: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run original ten-player analysis and build both UI payloads."""
        if len(ally) != 5 or len(enemy) != 5:
            raise ValueError("A match analysis requires exactly five ally and five enemy players")

        # Do not rewrite or recompute the original algorithm's result.
        analysis = self.analysis_module.analyze(ally, enemy)
        if not isinstance(analysis, Mapping):
            raise TypeError("Original R17 analyze() returned a non-mapping result")

        presentation = build_unified_match_payload(
            analysis,
            self.champion_repository,
            self.match_report_module,
            max_overlay_players=self.max_overlay_players,
            no_lanes=no_lanes,
        )
        result = {
            "analysis": analysis,
            "presentation": presentation,
            "source": "R17 original analysis",
        }
        if strategy_context is not None:
            context = dict(strategy_context)
            result["strategy"] = build_strategy_payload(
                lane_pairs=context.get("lane_pairs", ()),
                team=context.get("team", ally),
                live_item_dataset=context.get("live_item_dataset"),
                expected_patch=context.get("expected_patch"),
                enemy_threat_tags=context.get("enemy_threat_tags", ()),
            )
        return result

    def analyze_team(self, players: Sequence[Mapping[str, Any]]) -> Any:
        """Expose the original team-only evaluator without changing its output."""
        if len(players) != 5:
            raise ValueError("Team analysis requires exactly five players")
        return self.analysis_module.analyzeTeam(players)
