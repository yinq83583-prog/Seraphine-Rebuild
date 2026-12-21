import unittest
from seraphine.recovered.team_synergy import analyze_team_synergy, phase_curve

class TeamSynergyTests(unittest.TestCase):
    def test_complementary_tags_surface_strengths(self):
        team=[{"name":"A","teamfightTags":["engage","frontline"]},
              {"name":"B","teamfightTags":["poke","peel"]},
              {"name":"C","teamfightTags":["pick"]}]
        result=analyze_team_synergy(team)
        self.assertEqual(result["data_status"],"可参考")
        self.assertTrue(any("开团与前排" in x for x in result["strengths"]))
        self.assertTrue(any(x["capability"]=="后排保护" and x["present"] for x in result["capability_checks"]))
    def test_no_tags_never_infers_team_strength(self):
        result=analyze_team_synergy([{"name":"A"},{"name":"B"}])
        self.assertEqual(result["data_status"],"标签样本不足")
        self.assertIn("不足",result["strengths"][0])
        self.assertEqual(result["coverage_percent"],0)
    def test_phase_curve_includes_coverage(self):
        result=phase_curve([{"powerTiming":{"前期":2,"中期":1}},
                            {"powerTiming":{"中期":3,"后期":4}}])
        self.assertEqual(result["peak_phase"],"中期")
        self.assertEqual(result["coverage"]["前期"],1)
        self.assertEqual(result["coverage"]["后期"],1)
    def test_empty_phase_data(self):
        self.assertEqual(phase_curve([{}])["peak_phase"],"数据不足")

if __name__=="__main__":unittest.main()
