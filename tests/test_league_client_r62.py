import unittest
from seraphine.league_client import LeagueClient, LCUError, parse_lockfile

class FakeClient(LeagueClient):
    def __init__(self,phase,session=None):
        super().__init__()
        self.phase=phase
        self.session=session or {}
    def get(self,path):
        if path=="/lol-gameflow/v1/gameflow-phase":return self.phase
        if path=="/lol-champ-select/v1/session":return self.session
        raise AssertionError(path)

class LeagueClientTests(unittest.TestCase):
    def test_parse_lockfile(self):
        info=parse_lockfile("LeagueClient:1234:54321:secret:https")
        self.assertEqual(info["port"],54321)
        self.assertEqual(info["password"],"secret")
        self.assertEqual(info["protocol"],"https")
    def test_reject_malformed_lockfile(self):
        for value in ("bad","a:b:c:d:e:f","a:b:notaport:pw:https","a:b:12:pw:ftp"):
            with self.subTest(value=value):
                with self.assertRaises(LCUError):parse_lockfile(value)
    def test_non_champ_select_phase_returns_inactive(self):
        result=FakeClient("InProgress").champion_select()
        self.assertFalse(result["active"])
        self.assertEqual(result["phase"],"InProgress")
    def test_maps_only_explicit_local_champ_select_rosters(self):
        session={"localPlayerCellId":2,"timer":{"phase":"FINALIZATION"},
                 "myTeam":[{"summonerId":1,"cellId":2,"championId":103,"assignedPosition":"middle","isLocalPlayer":True}],
                 "theirTeam":[{"summonerId":8,"cellId":8,"championId":157,"assignedPosition":"top"}]}
        result=FakeClient("ChampSelect",session).champion_select()
        self.assertTrue(result["active"])
        self.assertEqual(result["ally_roster"][0]["championId"],103)
        self.assertEqual(result["ally_roster"][0]["position"],"MIDDLE")
        self.assertTrue(result["ally_roster"][0]["isLocalPlayer"])
        self.assertEqual(result["enemy_roster"][0]["team"],"enemy")
    def test_pick_intent_is_not_treated_as_confirmed_champion(self):
        session={"myTeam":[{"cellId":1,"championId":0,"championPickIntent":157,"assignedPosition":"top"}],
                 "theirTeam":[{"cellId":2,"championId":103,"championPickIntent":0,"isLocked":True,"assignedPosition":"middle"}]}
        result=FakeClient("ChampSelect",session).champion_select()
        ally=result["ally_roster"][0]
        enemy=result["enemy_roster"][0]
        self.assertEqual(ally["championId"],0)
        self.assertEqual(ally["championPickIntent"],157)
        self.assertFalse(ally["pickLocked"])
        self.assertEqual(enemy["championId"],103)
        self.assertTrue(enemy["pickLocked"])

    def test_only_allowed_read_endpoints(self):
        class CredentialClient(LeagueClient):
            def _credentials(self):return {"port":1234,"password":"secret"}
        client=CredentialClient()
        with self.assertRaises(LCUError):client.get("/lol-champ-select/v1/session/123/ban")

if __name__=="__main__":unittest.main()
