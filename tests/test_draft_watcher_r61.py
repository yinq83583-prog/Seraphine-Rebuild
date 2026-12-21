import ast
import unittest
from pathlib import Path

SOURCE=Path("src/seraphine/strategy_panel.py").read_text(encoding="utf-8")

class DraftWatcherSourceTests(unittest.TestCase):
    def test_watch_controls_and_periodic_poll_exist(self):
        tree=ast.parse(SOURCE)
        methods={node.name:node for cls in tree.body if isinstance(cls,ast.ClassDef) and cls.name=="StrategyPanel"
                 for node in cls.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))}
        self.assertIn("toggle_watch",methods)
        self.assertIn("_watch_tick",methods)
        self.assertIn("_load_path",methods)
        watcher=ast.unparse(methods["_watch_tick"])
        self.assertIn("st_mtime_ns",watcher)
        self.assertIn("after(700",watcher)
    def test_file_updates_reuse_same_analysis_loader(self):
        tree=ast.parse(SOURCE)
        methods={node.name:node for cls in tree.body if isinstance(cls,ast.ClassDef) and cls.name=="StrategyPanel"
                 for node in cls.body if isinstance(node,ast.FunctionDef)}
        self.assertIn("self._load_path(self.watch_path)",ast.unparse(methods["_watch_tick"]))
        self.assertIn("read_text(encoding='utf-8-sig')",ast.unparse(methods["_load_path"]))
    def test_close_cancels_watch_timer(self):
        tree=ast.parse(SOURCE)
        close=next(node for cls in tree.body if isinstance(cls,ast.ClassDef) and cls.name=="StrategyPanel"
                   for node in cls.body if isinstance(node,ast.FunctionDef) and node.name=="close")
        self.assertIn("watch_after_id",ast.unparse(close))

if __name__=="__main__":unittest.main()
