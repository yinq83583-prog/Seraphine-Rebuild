from types import SimpleNamespace

import pytest

from seraphine.recovered.runtime import R17Runtime


def _team(prefix):
    return [
        {"puuid": f"{prefix}-{i}", "name": f"{prefix}-{i}", "kda": 2.0}
        for i in range(5)
    ]


def test_runtime_uses_original_analyzer_and_returns_shared_views():
    expected = {
        "sortedAlly": [
            {"name": "A", "label": "上等马", "kda": 5.0, "puuid": "a"},
        ],
        "sortedEnemy": [
            {"name": "B", "label": "中等马", "kda": 2.5, "puuid": "b"},
        ],
        "ally": [{"name": "A", "label": "上等马", "kda": 5.0, "puuid": "a"}],
        "enemy": [{"name": "B", "label": "中等马", "kda": 2.5, "puuid": "b"}],
        "lanes": [],
    }
    calls = []
    original = SimpleNamespace(
        analyze=lambda ally, enemy: calls.append((ally, enemy)) or expected,
        analyzeTeam=lambda players: {"evaluated": list(players)},
    )
    runtime = R17Runtime(original, max_overlay_players=2)

    result = runtime.analyze_match(_team("ally"), _team("enemy"))

    assert calls == [(_team("ally"), _team("enemy"))]
    assert result["analysis"] is expected
    assert result["presentation"]["full"]["players"][0]["name"] == "A"
    assert result["presentation"]["overlay"]["players"][0]["name"] == "A"
    assert result["source"] == "R17 original analysis"


def test_runtime_rejects_incomplete_team_sizes_before_analysis():
    original = SimpleNamespace(analyze=lambda *_: {}, analyzeTeam=lambda *_: [])
    runtime = R17Runtime(original)
    with pytest.raises(ValueError, match="exactly five"):
        runtime.analyze_match(_team("ally")[:4], _team("enemy"))
    with pytest.raises(ValueError, match="exactly five"):
        runtime.analyze_team(_team("ally")[:4])


def test_runtime_requires_original_analysis_entry_points():
    with pytest.raises(TypeError, match="analyze and analyzeTeam"):
        R17Runtime(SimpleNamespace(analyze=lambda *_: {}))


def test_team_evaluation_is_passed_through_unchanged():
    players = _team("ally")
    expected = {"score": 71.5, "label": "中等马"}
    original = SimpleNamespace(
        analyze=lambda *_: {},
        analyzeTeam=lambda supplied: expected if supplied is players else None,
    )
    runtime = R17Runtime(original)
    assert runtime.analyze_team(players) is expected


def test_runtime_integrates_optional_strategy_without_replacing_original_analysis():
    original_result = {
        "ally": [], "enemy": [], "sortedAlly": [], "sortedEnemy": [],
        "lanes": [], "players": [], "mvp": None, "weakest": None,
    }
    original = SimpleNamespace(
        analyze=lambda ally, enemy: original_result,
        analyzeTeam=lambda players: list(players),
    )
    runtime = R17Runtime(original)
    ally = _team("ally")
    enemy = _team("enemy")
    result = runtime.analyze_match(
        ally, enemy,
        strategy_context={
            "lane_pairs": [
                ({"name": "A", "games": 12, "winRate": 60, "kda": 3},
                 {"name": "B", "games": 11, "winRate": 45, "kda": 2})
            ],
            "team": [
                {"name": "A", "powerTiming": {"前期": 1, "中期": 2, "后期": 0},
                 "teamfightTags": ["engage"]}
            ],
        },
    )
    assert result["analysis"] is original_result
    assert result["strategy"]["lane_plans"][0]["posture"] == "主动争取优势"
    assert result["strategy"]["power_timing"]["peak_phase"] == "中期"
    assert result["strategy"]["teamfight"]["style"] == "强开团"
