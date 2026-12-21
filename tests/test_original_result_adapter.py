from types import SimpleNamespace

from seraphine.recovered.original_result_adapter import (
    install_on_analysis_module,
    sort_original_analysis_result,
    sort_horse_players,
)


def test_tier_then_kda_descending():
    rows = [
        {"name": "low", "label": "下等马", "kda": 9},
        {"name": "top-2", "label": "上等马", "kda": 2.1},
        {"name": "top-1", "label": "上等马", "kda": 5.2},
        {"name": "mid", "label": "中等马", "kda": 3.0},
    ]
    assert [p["name"] for p in sort_horse_players(rows)] == [
        "top-1", "top-2", "mid", "low"
    ]


def test_missing_kda_last_within_tier():
    rows = [
        {"name": "missing", "label": "上等马"},
        {"name": "known", "label": "上等马", "kda": 1.5},
    ]
    assert [p["name"] for p in sort_horse_players(rows)] == ["known", "missing"]


def test_original_result_shape_preserved():
    source = {
        "players": [{"name": "b", "label": "上等马", "kda": 1},
                    {"name": "a", "label": "上等马", "kda": 4}],
        "sortedAlly": [{"name": "x", "label": "中等马", "kda": 1},
                       {"name": "y", "label": "中等马", "kda": 3}],
        "ally": {"count": 5, "score": 50},
        "lanes": [{"position": "上路", "verdict": "均势"}],
        "mvp": {"name": "A"},
    }
    result = sort_original_analysis_result(source)
    assert [p["name"] for p in result["players"]] == ["a", "b"]
    assert [p["name"] for p in result["sortedAlly"]] == ["y", "x"]
    assert result["ally"] == source["ally"]
    assert result["lanes"] == source["lanes"]
    assert result["mvp"] == source["mvp"]
    assert source["players"][0]["name"] == "b"


def test_wraps_original_functions_and_is_idempotent():
    module = SimpleNamespace(
        analyze=lambda ally, enemy: {"players": [
            {"name": "b", "label": "上等马", "kda": 1},
            {"name": "a", "label": "上等马", "kda": 3},
        ]},
        analyzeTeam=lambda team: list(team),
    )
    assert all(install_on_analysis_module(module).values())
    assert module.analyze([], {})["players"][0]["name"] == "a"
    assert module.analyzeTeam([
        {"name": "b", "label": "上等马", "kda": 1},
        {"name": "a", "label": "上等马", "kda": 3},
    ])[0]["name"] == "a"
    assert all(install_on_analysis_module(module).values())
