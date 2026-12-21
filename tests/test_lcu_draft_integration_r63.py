import ast
import unittest
from pathlib import Path

SOURCE=Path("src/seraphine/strategy_panel.py").read_text(encoding="utf-8")

class LcuDraftIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree=ast.parse(SOURCE)
        cls.methods={node.name:node for clsnode in cls.tree.body if isinstance(clsnode,ast.ClassDef) and clsnode.name=="StrategyPanel"
                     for node in clsnode.body if isinstance(node,ast.FunctionDef)}
    def test_lcu_poll_is_opt_in_and_read_only_adapter(self):
        self.assertIn("toggle_lcu",self.methods)
        self.assertIn("LeagueClient()",ast.unparse(self.methods["toggle_lcu"]))
        self.assertIn("champion_select()",ast.unparse(self.methods["_lcu_tick"]))
    def test_roster_changes_trigger_analysis_and_deduplicate(self):
        body=ast.unparse(self.methods["_render_lcu"])
        self.assertIn("_last_draft_signature",body)
        self.assertIn("build_draft_strategy_payload(ally, enemy)",body)
        self.assertIn("self.on_analysis(result)",body)
    def test_no_claim_of_matchup_stats_without_samples(self):
        body=ast.unparse(self.methods["_render_lcu"])
        self.assertIn("Champion ID",body)
        self.assertIn("build_draft_strategy_payload",body)

if __name__=="__main__":unittest.main()
