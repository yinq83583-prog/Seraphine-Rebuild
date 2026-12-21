import unittest
from seraphine.recovered.strategy_analysis import (
    analyze_lane_pair, lane_response_plan, summarize_power_timing,
    summarize_teamfight, validate_patch_dataset, build_strategy_payload,
)

class StrategyAnalysisTests(unittest.TestCase):
    def test_lane_advantage_requires_minimum_samples(self):
        a={"name":"Ally","games":12,"winRate":0.56,"kda":4.2,"goldDiffAt15":350}
        e={"name":"Enemy","games":11,"winRate":0.48,"kda":3.1,"goldDiffAt15":-100}
        result=analyze_lane_pair(a,e)
        self.assertEqual(result["verdict"],"我方数据占优")
        self.assertEqual(result["confidence"],"中")
        self.assertGreater(result["score"],0)
    def test_low_samples_never_claim_advantage(self):
        result=analyze_lane_pair({"games":2,"winRate":0.9},{"games":2,"winRate":0.1})
        self.assertEqual(result["verdict"],"样本不足")
        self.assertEqual(lane_response_plan(result)["posture"],"先补足数据")
    def test_missing_stats_do_not_become_zero_or_guess(self):
        result=analyze_lane_pair({"games":0},{"games":0})
        self.assertEqual(result["verdict"],"数据不足")
        self.assertIsNone(result["score"])
    def test_phase_peak_only_from_explicit_phase_scores(self):
        result=summarize_power_timing([
            {"name":"A","powerTiming":{"前期":2,"中期":1,"后期":0}},
            {"name":"B","powerTiming":{"前期":0,"中期":2,"后期":4}},
        ])
        self.assertEqual(result["peak_phase"],"后期")
        self.assertEqual(result["known_players"],2)
        self.assertEqual(summarize_power_timing([{"name":"unknown"}])["peak_phase"],"数据不足")
    def test_teamfight_style_only_from_explicit_tags(self):
        self.assertEqual(summarize_teamfight([{"name":"A"}])["style"],"数据不足")
        result=summarize_teamfight([{"name":"A","teamfightTags":["engage","initiate"]}])
        self.assertEqual(result["style"],"强开团")
    def test_item_recommendations_require_patch_stamped_dataset(self):
        self.assertFalse(validate_patch_dataset(None)["ready"])
        dataset={"patch":"16.24.1","updatedAt":"2026-12-21","source":"official test",
                 "items":{"3006":{"name":"Item"}}, "counters":{"physical":["3006"]}}
        self.assertTrue(validate_patch_dataset(dataset,"16.24.1")["ready"])
        self.assertFalse(validate_patch_dataset(dataset,"16.23.1")["ready"])
        self.assertEqual(build_strategy_payload(
            live_item_dataset=dataset,expected_patch="16.23.1",
            enemy_threat_tags=["physical"])["item_recommendations"]["items"],[])
    def test_payload_keeps_unknown_builds_disabled(self):
        result=build_strategy_payload(team=[{"name":"A"}])
        self.assertEqual(result["power_timing"]["peak_phase"],"数据不足")
        self.assertFalse(result["item_recommendations"]["enabled"])
        self.assertEqual(result["item_recommendations"]["items"],[])

if __name__=="__main__": unittest.main()
