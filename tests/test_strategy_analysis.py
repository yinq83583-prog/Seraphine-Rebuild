from seraphine.recovered.strategy_analysis import (
    analyze_lane_pair, build_strategy_payload, lane_response_plan,
    summarize_power_timing, summarize_teamfight, validate_patch_dataset,
)


def test_lane_matchup_needs_minimum_sample_and_uses_evidence():
    low = {"name": "A", "games": 2, "winRate": .62, "kda": 4}
    high = {"name": "B", "games": 20, "winRate": .45, "kda": 2}
    result = analyze_lane_pair(low, high)
    assert result["verdict"] == "样本不足"
    assert result["confidence"] == "低"
    assert lane_response_plan(result)["posture"] == "先补足数据"


def test_lane_matchup_normalizes_rates_and_returns_action_plan():
    a = {"name": "A", "games": 20, "winRate": .62, "kda": 4}
    b = {"name": "B", "games": 18, "winRate": .45, "kda": 2}
    result = analyze_lane_pair(a, b)
    assert result["verdict"] == "我方数据占优"
    assert result["evidence"][0]["ally"] == 62.0
    assert "主动" in lane_response_plan(result)["posture"]


def test_power_timing_only_uses_explicit_metadata():
    result = summarize_power_timing([
        {"name": "A", "powerTiming": {"前期": 2, "中期": 1, "后期": 0}},
        {"name": "B"},
    ])
    assert result["peak_phase"] == "前期"
    assert result["known_players"] == 1
    assert summarize_power_timing([{"name": "unknown"}])["peak_phase"] == "数据不足"


def test_teamfight_requires_explicit_tags():
    empty = summarize_teamfight([{"name": "A"}])
    assert empty["style"] == "数据不足"
    tagged = summarize_teamfight([{"name": "A", "teamfightTags": ["engage"]}])
    assert tagged["style"] == "强开团"


def test_item_recommendations_fail_closed_for_missing_or_wrong_patch():
    assert not validate_patch_dataset({"items": {}, "counters": {}})["ready"]
    assert not validate_patch_dataset({
        "patch": "17.1", "updatedAt": "2026-12-20", "source": "x",
        "items": {}, "counters": {},
    }, "17.2")["ready"]


def test_unified_strategy_payload_has_lane_timing_and_item_gate():
    dataset = {
        "patch": "17.2", "updatedAt": "2026-12-20", "source": "verified-fixture",
        "items": {"x": {"name": "Item X", "reason": "documented"}},
        "counters": {"burst": ["x"]},
    }
    result = build_strategy_payload(
        [({"games": 10, "winRate": 60, "kda": 3},
          {"games": 10, "winRate": 45, "kda": 2})],
        [{"name": "A", "powerTiming": {"前期": 1, "中期": 2, "后期": 0},
          "teamfightTags": ["engage"]}],
        live_item_dataset=dataset, expected_patch="17.2", enemy_threat_tags=["burst"],
    )
    assert len(result["lane_plans"]) == 1
    assert result["power_timing"]["peak_phase"] == "中期"
    assert result["teamfight"]["style"] == "强开团"
    assert result["item_recommendations"]["items"][0]["item_name"] == "Item X"
