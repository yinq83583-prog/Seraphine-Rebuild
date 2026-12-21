import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from seraphine.offline_runtime import (
    analyze_roster, export_json, import_analysis, read_json,
    validate_roster, verified_analyzer_bytes,
)

def roster():
    def team(side):
        return [{"puuid": f"{side}-{i}", "name": f"{side}-{i}", "gamesInfo": [], "rankInfo": {}}
                for i in range(5)]
    return {"ally": team("a"), "enemy": team("e")}

def result():
    def team(side):
        return [{"puuid": f"{side}-{i}", "name": f"{side}-{i}", "label": "中等马",
                 "score": 42, **({"kda": i+1} if i else {})} for i in range(5)]
    return {"sortedAlly": team("a"), "sortedEnemy": team("e"), "lanes": [{"position":"TOP","verdict":"均势"}]}

class OfflineTest(unittest.TestCase):
    def test_import_groups_and_missing_kda(self):
        doc=import_analysis(result())
        self.assertEqual([p["name"] for p in doc["teams"]["ally"]],["a-4","a-3","a-2","a-1","a-0"])
        self.assertNotIn("kda",doc["teams"]["ally"][-1])
        self.assertEqual(len(doc["teams"]["enemy"]),5)
        self.assertFalse(doc["availability"]["patch_recommendations"])
        self.assertFalse(doc["availability"]["native_coaching"])
    def test_incomplete_team(self):
        data=result()
        data["sortedEnemy"].pop()
        with self.assertRaises(ValueError): import_analysis(data)
    def test_duplicate_roster_id(self):
        data=roster()
        data["enemy"][0]["puuid"]=data["ally"][0]["puuid"]
        with self.assertRaises(ValueError): validate_roster(data)
    def test_invalid_roster_never_loads_engine(self):
        data=roster()
        data["ally"].pop()
        with patch("seraphine.offline_runtime.verified_analyzer_bytes") as verify:
            with self.assertRaises(ValueError): analyze_roster(data,Path("no.zip"))
            verify.assert_not_called()
    def test_verified_engine_route(self):
        # Synthetic test double ONLY. Does not execute or substitute original game logic.
        data=roster()
        calls=[]
        module=SimpleNamespace(analyze=lambda a,e: calls.append((a,e)) or result(), analyzeTeam=lambda p: [])
        with patch("seraphine.offline_runtime.verified_analyzer_bytes",return_value=b"sentinel"):
            doc=analyze_roster(data,Path("test.zip"),loader=lambda b: module)
        self.assertEqual(calls,[(data["ally"],data["enemy"])])
        self.assertIn("analyzer_sha256",doc["provenance"])
    def test_wrong_archive_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.zip"; path.write_bytes(b"corrupt")
            with self.assertRaises((ValueError,RuntimeError)): verified_analyzer_bytes(path)
    def test_export_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"out.json"
            doc=import_analysis(result())
            export_json(doc,path)
            self.assertEqual(read_json(path),doc)
            with self.assertRaises(FileExistsError): export_json(doc,path)
    def test_json_nonfinite_and_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"input.json"
            for invalid in ('{"value":NaN}','{"value":1,"value":2}'):
                path.write_text(invalid)
                with self.assertRaises(ValueError): read_json(path)
if __name__=="__main__":
    unittest.main()
