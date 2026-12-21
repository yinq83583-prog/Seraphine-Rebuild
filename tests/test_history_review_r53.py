import unittest
from seraphine.history_review import HistoryFormatError, load_match_documents, review_match

def match(match_id, patch="16.24", queue=420, puuid_suffix="", champion="Ahri", kills=4, deaths=2, assists=6, win=True, position="MIDDLE"):
    participants=[]
    for i in range(10):
        puuid=f"player-{i}{puuid_suffix}"
        participants.append({
            "puuid":puuid, "riotIdGameName":f"Player{i}", "riotIdTagline":"NA1",
            "championName":champion if i==0 else ("EnemyAhri" if i==5 else "TestChampion"),
            "teamPosition":position if i in (0,5) else ("TOP" if i in (1,6) else "JUNGLE"),
            "teamId":100 if i<5 else 200, "kills":kills if i==0 else 1,
            "deaths":deaths if i==0 else 2, "assists":assists if i==0 else 3,
            "totalMinionsKilled":180, "neutralMinionsKilled":20,
            "goldEarned":12000, "totalDamageDealtToChampions":20000,
            "win":win if i==0 else i<5, "item0":3006, "item1":6671,
        })
    return {"metadata":{"matchId":match_id},"info":{
        "gameVersion":patch+".123.456", "queueId":queue, "gameMode":"CLASSIC",
        "gameDuration":1800, "gameCreation":1760000000000, "participants":participants}}

class HistoryReviewTests(unittest.TestCase):
    def test_exact_puuid_and_same_patch_queue_only(self):
        anchor=match("anchor")
        same=match("same",kills=8,deaths=2,assists=4,win=True)
        wrong_patch=match("wrong-patch",patch="16.23",kills=99)
        wrong_queue=match("wrong-queue",queue=450,kills=99)
        other_identity=match("other-identity",puuid_suffix="-renamed",kills=99)
        result=review_match(anchor,[anchor,same,wrong_patch,wrong_queue,other_identity])
        p=result["players"][0]
        self.assertEqual(p["history"]["sample_count"],1)
        self.assertEqual(p["history"]["kda_average"],6.0)
        self.assertEqual(p["history"]["win_rate"],100.0)
        self.assertEqual(result["eligible_history_match_count"],2)
        self.assertTrue(result["filter"]["exact_puuid"])
        self.assertFalse(result["availability"]["patch_mixing"])
        self.assertFalse(result["availability"]["queue_mixing"])
    def test_excludes_anchor_match_even_when_reimported(self):
        anchor=match("same-id")
        result=review_match(anchor,[anchor])
        self.assertEqual(result["eligible_history_match_count"],0)
        self.assertEqual(result["players"][0]["history"]["sample_count"],0)
        self.assertIsNone(result["players"][0]["history"]["kda_average"])
    def test_no_fuzzy_name_fallback(self):
        anchor=match("anchor")
        history=match("history",puuid_suffix="-different")
        for p in history["info"]["participants"]:
            p["riotIdGameName"]="Player0"
        result=review_match(anchor,[history])
        self.assertEqual(result["players"][0]["history"]["sample_count"],0)
    def test_zero_deaths_kda_and_cs_minute(self):
        anchor=match("anchor",kills=5,deaths=0,assists=5)
        history=match("history",kills=5,deaths=0,assists=5)
        result=review_match(anchor,[history])
        self.assertEqual(result["players"][0]["current"]["kda"],10.0)
        self.assertEqual(result["players"][0]["history"]["cs_per_min_average"],6.67)
    def test_unknown_stats_are_not_zero(self):
        anchor=match("anchor")
        history=match("history")
        for p in history["info"]["participants"]:
            if p["puuid"]=="player-0":
                p["kills"]="unknown"
                p["deaths"]=None
                p["assists"]=False
        result=review_match(anchor,[history])
        self.assertIsNone(result["players"][0]["history"]["kda_average"])
    def test_requires_ten_unique_puuids(self):
        anchor=match("anchor")
        anchor["info"]["participants"][1]["puuid"]="player-0"
        with self.assertRaises(HistoryFormatError):
            review_match(anchor,[])
    def test_reject_duplicate_match_ids(self):
        a=match("one")
        b=match("one")
        with self.assertRaises(HistoryFormatError):
            load_match_documents([a,b])
    def test_reject_bad_patch_queue_and_duration(self):
        for mutate in (
            lambda m:m["info"].update(gameVersion="unknown"),
            lambda m:m["info"].update(queueId="420"),
            lambda m:m["info"].update(gameDuration=0),
        ):
            bad=match("bad")
            mutate(bad)
            with self.assertRaises(HistoryFormatError):
                load_match_documents(bad)
    def test_caps_history_input(self):
        with self.assertRaises(HistoryFormatError):
            load_match_documents([match(str(i)) for i in range(501)])
    def test_does_not_merge_queue_even_if_patch_same(self):
        anchor=match("anchor",queue=420)
        history=match("history",queue=440)
        result=review_match(anchor,[history])
        self.assertEqual(result["eligible_history_match_count"],0)
    def test_same_lane_matchup_and_item_samples_require_exact_lane(self):
        anchor=match("anchor")
        history=[match(f"m{i}",champion="Ahri") for i in range(5)]
        result=review_match(anchor,history)
        player=result["players"][0]
        matchup=player["history"]["same_lane_matchups"][0]
        self.assertEqual(matchup["enemy_champion"],"EnemyAhri")
        self.assertEqual(matchup["games"],5)
        self.assertEqual(matchup["win_rate"],100.0)
        self.assertEqual(matchup["reliability"],"usable")
        self.assertEqual(player["history"]["same_champion_item_samples"][0],
                         {"item_id":3006,"appearances":5})
    def test_low_sample_matchup_is_marked_unreliable(self):
        result=review_match(match("anchor"),[match("one")])
        matchup=result["players"][0]["history"]["same_lane_matchups"][0]
        self.assertEqual(matchup["reliability"],"low_sample")
        self.assertEqual(matchup["games"],1)
    def test_player_profile_requires_five_same_patch_queue_samples(self):
        anchor=match("anchor")
        result=review_match(anchor,[match("h1"),match("h2"),match("h3"),match("h4")])
        profile=result["players"][0]["history"]["performance_profile"]
        self.assertEqual(profile["confidence"],"low_sample")
        self.assertEqual(profile["strengths"],[])
        self.assertEqual(profile["weaknesses"],[])
        result=review_match(anchor,[match(f"h{i}") for i in range(5)])
        profile=result["players"][0]["history"]["performance_profile"]
        self.assertEqual(profile["confidence"],"sample_based")
        self.assertIn("同版本同队列历史胜率较高",profile["strengths"])
        self.assertIn("历史 KDA 表现较好",profile["strengths"])
        self.assertTrue(profile["response_plan"])
    def test_relative_ranks_compare_only_available_player_history(self):
        anchor=match("anchor")
        history=[match(f"rank-{i}",kills=8,deaths=2,assists=4) for i in range(5)]
        result=review_match(anchor,history)
        by_id={p["puuid"]:p for p in result["players"]}
        best=by_id["player-0"]["history"]["relative_ranks"]
        self.assertEqual(best["kda_average"],{"rank":1,"out_of":10})
        other=by_id["player-1"]["history"]["relative_ranks"]
        self.assertEqual(other["kda_average"]["rank"],2)
        self.assertEqual(other["kda_average"]["out_of"],10)
        self.assertIsNotNone(best["win_rate"])
        self.assertIsNotNone(best["cs_per_min_average"])

    def test_recent_trend_compares_last_five_with_previous_five(self):
        anchor=match("anchor")
        history=[]
        for i in range(10):
            row=match(f"trend-{i}",kills=2,deaths=4,assists=2,win=False)
            row["info"]["gameCreation"]=1760000000000+i*86400000
            if i >= 5:
                for p in row["info"]["participants"]:
                    if p["puuid"]=="player-0":
                        p["kills"]=10
                        p["deaths"]=1
                        p["assists"]=5
                        p["win"]=True
            history.append(row)
        result=review_match(anchor,history)
        trend=result["players"][0]["history"]["recent_trend"]
        self.assertEqual(trend["confidence"],"comparative")
        self.assertEqual(trend["sample_count"],10)
        self.assertGreater(trend["change"]["kda"],0)
        self.assertEqual(trend["recent_five"]["win_rate"],100.0)

    def test_recent_trend_requires_ten_dated_games(self):
        anchor=match("anchor")
        history=[match(f"short-{i}") for i in range(9)]
        result=review_match(anchor,history)
        trend=result["players"][0]["history"]["recent_trend"]
        self.assertEqual(trend["confidence"],"low_sample")
        self.assertEqual(trend["metrics"],{})

    def test_five_lane_comparison_and_champion_proficiency_are_separate(self):
        anchor=match("anchor")
        history=[match(f"lane-{i}",champion="Ahri" if i%2 else "Lux",kills=8,deaths=2,assists=4) for i in range(5)]
        result=review_match(anchor,history)
        lanes=result["lane_comparison"]
        self.assertEqual([row["lane"] for row in lanes],["TOP","JUNGLE","MIDDLE","BOTTOM","UTILITY"])
        middle=next(row for row in lanes if row["lane"]=="MIDDLE")
        self.assertIsNotNone(middle["blue"])
        self.assertIsNotNone(middle["red"])
        profile=result["players"][0]["history"]["champion_proficiency"]
        self.assertTrue(profile)
        self.assertIn(profile[0]["champion"],("Ahri","Lux"))
        self.assertIn(profile[0]["confidence"],("low_sample","sample_based"))

    def test_champion_sample_distribution(self):
        anchor=match("anchor")
        h1=match("h1",champion="Ahri")
        h2=match("h2",champion="Lux")
        result=review_match(anchor,[h1,h2])
        self.assertEqual(result["players"][0]["history"]["champion_samples"],{"Ahri":1,"Lux":1})

if __name__=="__main__":
    unittest.main()
