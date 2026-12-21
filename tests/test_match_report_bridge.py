from types import SimpleNamespace

from seraphine.recovered.match_report_bridge import build_match_report_extension


def test_bridge_calls_original_r17_apis_and_returns_payload():
    calls = []
    lane_context = {"lane_by_player": {"a1": "优势"}}

    def detailed(analysis, repo, **kwargs):
        calls.append(("detailed", kwargs))
        return ["【对线建议】稳住兵线", "【阵容】中期发力"]

    def lane(position, verdict, ally, enemy, repo):
        calls.append(("lane", position, verdict))
        return "控线并观察打野位置"

    def team(ally, enemy, repo, no_lanes):
        calls.append(("team", len(ally), len(enemy), no_lanes))
        return ["优先保护持续输出"]

    def timing(ally, enemy, repo, no_lanes, ally_champions, enemy_champions):
        calls.append(("timing", list(ally_champions), list(enemy_champions)))
        return {"peak_phase": "中期"}

    def context(analysis):
        return lane_context

    def coaching(player, repo, is_ally, received_context, no_lanes):
        assert received_context is lane_context
        return "优势：近期KDA较高；建议：扩大线权"

    module = SimpleNamespace(
        buildDetailedMessages=detailed,
        laneAdvice=lane,
        teamPlayPlans=team,
        teamTiming=timing,
        _laneContext=context,
        playerCoaching=coaching,
    )
    analysis = {
        "ally": [{"puuid": "a1", "name": "Ally"}],
        "enemy": [{"puuid": "e1", "name": "Enemy"}],
        "lanes": [{
            "position": "TOP", "verdict": "优势",
            "ally": {"puuid": "a1"}, "enemy": {"puuid": "e1"},
        }],
        "allyChampions": [1, 2],
        "enemyChampions": [3, 4],
    }
    result = build_match_report_extension(analysis, object(), module)
    assert result["detailed_messages"][0] == "【对线建议】稳住兵线"
    assert result["lane_plans"][0]["advice"] == "控线并观察打野位置"
    assert result["team_timing"]["peak_phase"] == "中期"
    assert len(result["player_coaching"]) == 2
    assert ("timing", [1, 2], [3, 4]) in calls
    assert calls[0][0] == "detailed"


def test_missing_original_functions_degrade_safely():
    result = build_match_report_extension(
        {"ally": [], "enemy": [], "lanes": []}, None, SimpleNamespace()
    )
    assert result["detailed_messages"] == []
    assert result["lane_plans"] == []
    assert result["player_coaching"] == []
    assert result["source"] == "R17 app.lol.match_report"


def test_invalid_analysis_shape_does_not_crash():
    result = build_match_report_extension(
        {"ally": None, "enemy": "bad", "lanes": None}, None, SimpleNamespace()
    )
    assert result["lane_plans"] == []
    assert result["player_coaching"] == []
