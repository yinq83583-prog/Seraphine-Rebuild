import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from seraphine.static_catalog import CatalogError, fetch_catalog, load_catalog, save_catalog

class Response:
    def __init__(self, data): self.data=data
    def __enter__(self): return self
    def __exit__(self,*args): return False
    def read(self,limit): return self.data

class StaticCatalogTests(unittest.TestCase):
    def test_fetch_official_chinese_champion_and_item_catalog(self):
        payloads=[
            ["16.24.1"],
            {"data":{"Ahri":{"id":"Ahri","key":"103","name":"阿狸","title":"九尾妖狐","image":{"full":"Ahri.png"}}}},
            {"data":{"3006":{"name":"狂战士胫甲","description":"desc","plaintext":"鞋子","gold":{"total":1100},"image":{"full":"3006.png"},"maps":{"11":True}}}},
        ]
        seen=[]
        def opener(req,timeout):
            seen.append(req.full_url)
            return Response(json.dumps(payloads[len(seen)-1],ensure_ascii=False).encode())
        catalog=fetch_catalog(opener=opener)
        self.assertEqual(catalog["patch"],"16.24.1")
        self.assertEqual(catalog["champions"]["Ahri"]["name"],"阿狸")
        self.assertEqual(catalog["items"]["3006"]["name"],"狂战士胫甲")
        self.assertTrue(all(url.startswith("https://ddragon.leagueoflegends.com/") for url in seen))
        self.assertEqual(len(seen),3)
    def test_reject_invalid_or_empty_catalog(self):
        with self.assertRaises(CatalogError):
            fetch_catalog(opener=lambda *a,**k: Response(b'{}'))
    def test_atomic_cache_round_trip(self):
        catalog={"schema":"seraphine-riot-static-catalog-v1","patch":"16.24.1","champions":{},"items":{}}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"cache"/"catalog.json"
            save_catalog(catalog,path)
            self.assertEqual(load_catalog(path),catalog)
            self.assertEqual(list(path.parent.iterdir()),[path])
    def test_reject_corrupt_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.json"; path.write_text("{")
            with self.assertRaises(CatalogError): load_catalog(path)

if __name__=="__main__": unittest.main()
