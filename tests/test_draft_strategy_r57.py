import unittest
from seraphine.recovered.draft_strategy import validate_roster, build_draft_strategy_payload

def roster(prefix):
    return [{"name":prefix+lane,"position":lane,"games":10,"winRate":0.5,"kda":3.0,"goldDiffAt15":0} for lane in ("TOP","JUNGLE","MIDDLE","BOTTOM","UTILITY")]

class DraftStrategyTests(unittest.TestCase):
    def test_complete_rosters_match_five_lanes(self):
        result=build_draft_strategy_payload(roster("A"),roster("E"))
        self.assertTrue(result["draft_complete"])
        self.assertEqual([x["lane"] for x in result["lane_matchups"]],["TOP","JUNGLE","MIDDLE","BOTTOM","UTILITY"])
        self.assertEqual(result["draft_validation"]["ally"]["missing_lanes"],[])
    def test_incomplete_roster_does_not_fabricate_missing_lane(self):
        result=build_draft_strategy_payload(roster("A")[:-1],roster("E"))
        self.assertFalse(result["draft_complete"])
        self.assertIn("UTILITY",result["draft_validation"]["ally"]["missing_lanes"])
        self.assertEqual(len(result["lane_matchups"]),4)
    def test_duplicate_and_unknown_positions_are_reported(self):
        rows=[{"name":"a","position":"TOP"},{"name":"b","position":"上单"},{"name":"c","position":"not-a-lane"}]
        result=validate_roster(rows)
        self.assertIn("TOP",result["duplicate_lanes"])
        self.assertEqual(result["unknown_positions"],["c"])
        self.assertFalse(result["complete"])
    def test_aliases_are_normalized(self):
        rows=[{"name":"a","position":x} for x in ("上路","打野","中路","ADC","辅助")]
        self.assertTrue(validate_roster(rows)["complete"])

if __name__=="__main__":unittest.main()
