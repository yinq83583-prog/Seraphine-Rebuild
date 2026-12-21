from types import SimpleNamespace

from seraphine.recovered.unified_match_payload import build_unified_match_payload


def test_full_and_overlay_share_same_analysis_and_coaching():
    module = SimpleNamespace(
        buildDetailedMessages=lambda analysis, repo, **kwargs: ["开局建议"],
        laneAdvice=lambda position, verdict, ally, enemy, repo: "控线",
        teamPlayPlans=lambda ally, enemy, repo, no_lanes: ["保护输出"],
        teamTiming=lambda ally, enemy, repo, no_lanes, ac, ec: {"peak_phase": "中期"},
        _laneContext=lambda analysis: {"known": True},
        playerCoaching=lambda player, repo, ally, context, no_lanes: "保持优势",
    )
    analysis = {
        "sortedAlly": [{"name": "A", "label": "上等马", "kda": 4.2, "puuid": "a"}],
        "sortedEnemy": [{"name": "B", "label": "中等马", "kda": 2.7, "puuid": "b"}],
        "ally": [{"name": "A", "label": "上等马", "kda": 4.2, "puuid": "a"}],
        "enemy": [{"name": "B", "label": "中等马", "kda": 2.7, "puuid": "b"}],
        "lanes": [{"position": "TOP", "verdict": "优势",
                   "ally": {"puuid": "a"}, "enemy": {"puuid": "b"}}],
    }
    result = build_unified_match_payload(analysis, object(), module)
    assert result["full"]["players"][0]["name"] == "A"
    assert result["overlay"]["players"][0]["name"] == "A"
    assert result["full"]["team_timing"]["peak_phase"] == "中期"
    assert result["overlay"]["team_play_plans"] == ["保护输出"]
    assert result["source"] == "R17 analysis + R17 match_report"


def test_overlay_player_limit_does_not_change_full_view():
    module = SimpleNamespace()
    players = [{"name": str(i), "label": "中等马", "kda": i + 1} for i in range(10)]
    result = build_unified_match_payload(
        {"players": players, "ally": [], "enemy": [], "lanes": []},
        None, module, max_overlay_players=3,
    )
    assert len(result["full"]["players"]) == 10
    assert len(result["overlay"]["players"]) == 3
