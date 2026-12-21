import json
import ssl
import threading
import time
import unittest
from unittest.mock import Mock
from seraphine.live_client import (
    HOST, PORT, PATHS, MAX_RESPONSE_BYTES, LiveClient, LivePoller,
    LiveUnavailable, LiveProtocolError, PollStopped, normalize_snapshot,
)

def fixture():
    players = [
        {"riotId": "test-ally#AAA", "championName": "test-hero", "team": "ORDER",
         "level": 7, "position": "TOP", "scores": {"kills": 0, "deaths": 1, "assists": 2, "creepScore": 0}},
        {"riotId": "test-enemy#BBB", "team": "CHAOS", "scores": {"kills": 2, "deaths": 0}}
    ]
    stats = {"gameTime": 125.5, "gameMode": "TEST", "mapName": "test-map"}
    return players, stats, "test-ally#AAA"

class FakeResponse:
    def __init__(self, value=None, status=200, raw=None):
        self.status = status
        self.data = raw if raw is not None else json.dumps(value).encode()
    def read(self, n):
        return self.data[:n]

class LiveClientTests(unittest.TestCase):
    def test_snapshot_missing_zero_and_teams(self):
        doc = normalize_snapshot(*fixture())
        own, enemy = doc["players"]
        self.assertEqual(own["side"],"我方")
        self.assertTrue(own["is_active_player"])
        self.assertEqual(own["kills"],0)
        self.assertEqual(own["creep_score"],0)
        self.assertIsNone(own["ward_score"])
        self.assertIsNone(enemy["assists"])
        self.assertEqual(doc["active_team"],"ORDER")
        self.assertFalse(doc["availability"]["historical_kda"])
        self.assertFalse(doc["availability"]["patch_recommendations"])
    def test_unknown_identity_never_guesses_side(self):
        players, stats, _ = fixture()
        snap = normalize_snapshot(players, stats, "not-present")
        self.assertIsNone(snap["active_team"])
        self.assertTrue(all(row["side"] is None for row in snap["players"]))
    def test_ambiguous_identity_never_guesses_side(self):
        players,stats,name = fixture()
        players[1]["riotId"] = name
        snap = normalize_snapshot(players,stats,name)
        self.assertIsNone(snap["active_team"])
    def test_invalid_values_not_zero(self):
        players,stats,name=fixture()
        players[0]["scores"].update({"kills":True,"deaths":-3,"assists":1.5,"creepScore":"4","wardScore":float("nan")})
        own=normalize_snapshot(players,stats,name)["players"][0]
        self.assertTrue(all(own[k] is None for k in ("kills","deaths","assists","creep_score","ward_score")))
    def test_invalid_payload(self):
        for players,stats in (([],{}),([None], {"gameTime":1}),([{}], {"gameTime":-2})):
            with self.assertRaises(LiveProtocolError):
                normalize_snapshot(players,stats,None)
    def test_fixed_get_endpoints_and_default_tls(self):
        connections=[]
        def factory(host,port,**kwargs):
            self.assertEqual((host,port),(HOST,PORT))
            self.assertEqual(kwargs["context"].verify_mode,ssl.CERT_REQUIRED)
            conn=Mock()
            conn.getresponse.return_value=FakeResponse(fixture()[len(connections)])
            connections.append(conn)
            return conn
        client=LiveClient(connection_factory=factory)
        doc=client.fetch()
        self.assertEqual(len(doc["players"]),2)
        for path,conn in zip(PATHS,connections):
            conn.request.assert_called_once_with("GET",path,headers={"Accept":"application/json","Connection":"close"})
            conn.close.assert_called_once()
        with self.assertRaises(ValueError):
            client._get("/arbitrary")
    def test_redirect_not_followed(self):
        conn=Mock()
        conn.getresponse.return_value=FakeResponse(status=302)
        factory=Mock(return_value=conn)
        client=LiveClient(connection_factory=factory)
        with self.assertRaises(LiveUnavailable): client.fetch()
        self.assertEqual(factory.call_count,1)
        conn.close.assert_called_once()
    def test_invalid_json_and_response_limit(self):
        for raw in (b"not json",b'{"v": NaN}', b"x"*(MAX_RESPONSE_BYTES+1)):
            conn=Mock()
            conn.getresponse.return_value=FakeResponse(raw=raw)
            with self.assertRaises(LiveProtocolError):
                LiveClient(connection_factory=Mock(return_value=conn)).fetch()
    def test_cancel_before_request(self):
        factory=Mock()
        with self.assertRaises(PollStopped):
            LiveClient(connection_factory=factory).fetch(lambda:True)
        factory.assert_not_called()
    def test_certificate_error(self):
        conn=Mock()
        conn.request.side_effect=ssl.SSLCertVerificationError()
        with self.assertRaisesRegex(LiveUnavailable,"证书"):
            LiveClient(connection_factory=Mock(return_value=conn)).fetch()
        conn.close.assert_called_once()
    def test_compatibility_is_explicit(self):
        client=LiveClient(allow_unverified_loopback=True)
        self.assertEqual(client.context.verify_mode,ssl.CERT_NONE)
        with self.assertRaises(ValueError):
            LiveClient(cafile="test.crt",allow_unverified_loopback=True)

class PollerTests(unittest.TestCase):
    def wait_for(self,poller,state,timeout=3):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            latest=poller.take_latest()
            if latest and latest[0]==state:
                return latest[1]
            time.sleep(0.02)
        self.fail("Timed out waiting for "+state)
    def test_failure_then_reconnect_and_stop(self):
        client=Mock()
        client.fetch.side_effect=[LiveUnavailable("waiting"),normalize_snapshot(*fixture())]
        poller=LivePoller(interval=1,retry_max=1)
        try:
            self.assertTrue(poller.start(client))
            self.assertFalse(poller.start(client))
            self.assertIn("waiting",self.wait_for(poller,"waiting")["message"])
            self.assertEqual(len(self.wait_for(poller,"connected")["players"]),2)
        finally:
            poller.stop()
        self.assertIsNone(poller.take_latest())
    def test_late_result_discarded_after_stop(self):
        entered,release=threading.Event(),threading.Event()
        class SlowClient:
            def fetch(self,stop):
                entered.set()
                release.wait(2)
                return normalize_snapshot(*fixture())
        poller=LivePoller()
        try:
            self.assertTrue(poller.start(SlowClient()))
            self.assertTrue(entered.wait(1))
            poller.stop()
            self.assertFalse(poller.start(SlowClient()))
            release.set()
            deadline=time.monotonic()+2
            while poller.running() and time.monotonic()<deadline: time.sleep(.02)
            self.assertFalse(poller.running())
            self.assertIsNone(poller.take_latest())
        finally:
            release.set()
            poller.stop()
if __name__=="__main__":
    unittest.main()
