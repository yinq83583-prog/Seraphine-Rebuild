from seraphine.recovered.player_presentation import (
    build_compact_overlay,
    build_match_analysis_view,
    build_player_card,
)


def test_player_card_omits_missing_facts_and_formats_kda():
    card = build_player_card({
        "summonerId": 123,
        "name": "Player",
        "positionName": "上路",
        "label": "上等马",
        "kda": 4.567,
        "strengths": ["对线压制", "团战输出"],
    })
    assert card["summoner_id"] == "123"
    assert card["tier"] == "上等马"
    assert card["kda_text"] == "4.57"
    assert card["strengths"] == "对线压制、团战输出"
    assert "weaknesses" not in card
    assert "response_plan" not in card


def test_match_view_keeps_both_sides_and_lane_details():
    result = {
        "sortedAlly": [
            {"name": "Ally B", "label": "上等马", "kda": 3.7},
            {"name": "Ally A", "label": "上等马", "kda": 5.1},
        ],
        "sortedEnemy": [
            {"name": "Enemy", "label": "中等马", "kda": 2.8},
        ],
        "lanes": [{"positionName": "上路", "verdict": "优势",
                   "allyName": "Ally A", "enemyName": "Enemy"}],
        "mvp": {"name": "Ally A"},
    }
    view = build_match_analysis_view(result)
    assert [p["name"] for p in view["players"]] == ["Ally A", "Ally B", "Enemy"]
    assert view["lanes"][0]["verdict"] == "优势"
    assert view["summary"]["mvp"]["name"] == "Ally A"


def test_overlay_is_compact_and_does_not_mutate_full_view():
    players = [{"name": str(i)} for i in range(10)]
    lanes = [{"position": str(i)} for i in range(5)]
    view = {"players": players, "lanes": lanes, "summary": {"winrate": 55}}
    compact = build_compact_overlay(view, max_players=3)
    assert len(compact["players"]) == 3
    assert len(compact["lanes"]) == 5
    assert len(view["players"]) == 10
