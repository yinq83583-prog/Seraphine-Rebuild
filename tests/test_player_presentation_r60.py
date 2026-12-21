import unittest
from seraphine.recovered.player_presentation import build_player_card, build_match_analysis_view, build_compact_overlay

class PlayerPresentationTests(unittest.TestCase):
    def test_player_card_preserves_supplied_strengths_weaknesses_and_plan(self):
        card=build_player_card({"name":"Player#NA1","championName":"Ahri","positionName":"MIDDLE",
            "strengths":["线权","游走"],"weaknesses":["缺少位移时怕突进"],
            "responsePlan":"保留魅惑反打","recommendedItems":["Item A"]})
        self.assertEqual(card["name"],"Player#NA1")
        self.assertEqual(card["strengths"],"线权、游走")
        self.assertEqual(card["weaknesses"],"缺少位移时怕突进")
        self.assertEqual(card["response_plan"],"保留魅惑反打")
        self.assertEqual(card["items"],"Item A")
    def test_missing_player_facts_are_omitted(self):
        card=build_player_card({"name":"Player"})
        self.assertNotIn("strengths",card)
        self.assertNotIn("weaknesses",card)
        self.assertNotIn("items",card)
    def test_compact_overlay_limits_player_count(self):
        view={"players":[{"name":str(i)} for i in range(10)],"lanes":[{"lane":str(i)} for i in range(8)],"summary":{}}
        result=build_compact_overlay(view,max_players=5)
        self.assertEqual(len(result["players"]),5)
        self.assertEqual(len(result["lanes"]),5)
    def test_match_view_keeps_side_order_and_lane_details(self):
        result=build_match_analysis_view({"sortedAlly":[{"name":"A","tier":"S","kda":3}],
            "sortedEnemy":[{"name":"E","tier":"A","kda":2}],
            "lanes":[{"positionName":"上单","allyName":"A","enemyName":"E","verdict":"数据不足"}]})
        self.assertEqual([p["name"] for p in result["players"]],["A","E"])
        self.assertEqual(result["lanes"][0]["positionName"],"上单")

if __name__=="__main__":unittest.main()
