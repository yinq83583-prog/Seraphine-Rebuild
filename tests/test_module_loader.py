import importlib.util
from pathlib import Path

import pytest

from seraphine.recovered.module_loader import (
    decode_embedded_pyc,
    load_original_analysis,
    load_pyc_module,
)


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(
    importlib.util.MAGIC_NUMBER != bytes.fromhex("cb0d0d0a"),
    reason="R17 frozen bytecode is Python 3.12 only",
)
def test_original_analysis_code_object_loads_and_exposes_real_api():
    encoded = ROOT / "recovery-input" / "app_lol_analysis.pyc.gz.b64"
    module = load_original_analysis(encoded, patch_ordering=False)
    assert callable(module.analyze)
    assert callable(module.analyzeTeam)
    assert callable(module.evaluateSummoner)
    assert callable(module.labelByKda)
    assert module.labelByKda(3.6) == module.LABEL_TOP
    assert module.labelByKda(2.5) == module.LABEL_MID
    assert module.labelByKda(1.9) == module.LABEL_LOW


@pytest.mark.skipif(
    importlib.util.MAGIC_NUMBER != bytes.fromhex("cb0d0d0a"),
    reason="R17 frozen bytecode is Python 3.12 only",
)
def test_loader_can_apply_sorting_adapter_without_replacing_original_logic():
    encoded = ROOT / "recovery-input" / "app_lol_analysis.pyc.gz.b64"
    module = load_original_analysis(encoded, patch_ordering=True)
    assert module.__seraphine_adapter_status__ == {
        "analyze": True,
        "analyzeTeam": True,
    }
    assert callable(module.analyze.__wrapped__)
    assert module.labelByKda(3.6) == module.LABEL_TOP


def test_rejects_non_312_runtime_before_marshal_load():
    if importlib.util.MAGIC_NUMBER == bytes.fromhex("cb0d0d0a"):
        pytest.skip("This guard is intended for non-3.12 runtimes")
    with pytest.raises(RuntimeError, match="requires Python 3.12"):
        load_pyc_module("app.lol.analysis", b"\0" * 32)


def test_embedded_payload_decodes_to_python312_pyc():
    encoded = ROOT / "recovery-input" / "app_lol_analysis.pyc.gz.b64"
    pyc = decode_embedded_pyc(encoded)
    assert pyc[:4] == bytes.fromhex("cb0d0d0a")
    assert len(pyc) > 20_000


@pytest.mark.skipif(
    importlib.util.MAGIC_NUMBER != bytes.fromhex("cb0d0d0a"),
    reason="R17 frozen bytecode is Python 3.12 only",
)
def test_original_analyze_team_runs_and_adapter_sorts_horse_tiers_by_kda():
    encoded = ROOT / "recovery-input" / "app_lol_analysis.pyc.gz.b64"
    module = load_original_analysis(encoded, patch_ordering=True)

    def summoner(puuid, name, kills, deaths, assists):
        return {
            "puuid": puuid,
            "name": name,
            "selectedPosition": "TOP",
            "championId": 1,
            "rankInfo": {},
            "gamesInfo": [{
                "queueId": 420,
                "remake": False,
                "kills": kills,
                "deaths": deaths,
                "assists": assists,
                "win": True,
                "championId": 1,
            }],
        }

    # KDA = (kills + assists) / max(deaths, 1).
    players = module.analyzeTeam([
        summoner("low", "Low", 1, 2, 1),       # 1.0 -> 下等马
        summoner("mid", "Mid", 3, 2, 2),       # 2.5 -> 中等马
        summoner("top", "Top", 8, 2, 2),       # 5.0 -> 上等马
    ])

    assert [p["name"] for p in players] == ["Top", "Mid", "Low"]
    assert [p["label"] for p in players] == [
        module.LABEL_TOP, module.LABEL_MID, module.LABEL_LOW
    ]
    assert [p["kda"] for p in players] == [5.0, 2.5, 1.0]
    assert module.analyze.__wrapped__ is not None
    assert module.analyzeTeam.__wrapped__ is not None


@pytest.mark.skipif(
    importlib.util.MAGIC_NUMBER != bytes.fromhex("cb0d0d0a"),
    reason="R17 frozen bytecode is Python 3.12 only",
)
def test_original_analyze_builds_ten_player_and_lane_result():
    encoded = ROOT / "recovery-input" / "app_lol_analysis.pyc.gz.b64"
    module = load_original_analysis(encoded, patch_ordering=True)
    positions = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]

    def team(prefix, offset):
        return [
            {
                "puuid": f"{prefix}-{position}",
                "summonerId": f"{prefix}-{position}",
                "name": f"{prefix}-{position}",
                "tagLine": "NA1",
                "selectedPosition": position,
                "championId": 1 + offset + index,
                "rankInfo": {},
                "gamesInfo": [{
                    "queueId": 420,
                    "remake": False,
                    "kills": 2 + index,
                    "deaths": 2,
                    "assists": 3,
                    "win": index % 2 == 0,
                    "championId": 1 + offset + index,
                }],
            }
            for index, position in enumerate(positions)
        ]

    result = module.analyze(team("ALLY", 0), team("ENEMY", 10))

    assert set(("ally", "enemy", "sortedAlly", "sortedEnemy", "lanes",
                "allySummary", "enemySummary", "mvp", "weakest", "players")) <= set(result)
    assert len(result["ally"]) == 5
    assert len(result["enemy"]) == 5
    assert len(result["sortedAlly"]) == 5
    assert len(result["sortedEnemy"]) == 5
    assert len(result["lanes"]) == 5
    assert len(result["players"]) == 10
    assert result["mvp"] is not None
    assert result["weakest"] is not None
    assert all("label" in player and "rankScoreFinal" in player for player in result["ally"])


@pytest.mark.skipif(
    importlib.util.MAGIC_NUMBER != bytes.fromhex("cb0d0d0a"),
    reason="R17 frozen bytecode is Python 3.12 only",
)
def test_load_original_match_report_from_recovery_kit_pyc(tmp_path):
    import marshal

    from seraphine.recovered.module_loader import load_original_match_report

    code = compile(
        "def buildDetailedMessages(*args, **kwargs): return ['original-report']\n"
        "def laneAdvice(*args, **kwargs): return 'lane-plan'\n"
        "def teamTiming(*args, **kwargs): return {'peak': 'mid'}\n",
        "app/lol/match_report.py",
        "exec",
    )
    pyc_path = tmp_path / "app_lol_match_report.pyc"
    pyc_path.write_bytes(importlib.util.MAGIC_NUMBER + b"\\0" * 12 + marshal.dumps(code))
    module = load_original_match_report(pyc_path)
    assert module.buildDetailedMessages() == ["original-report"]
    assert module.laneAdvice() == "lane-plan"
    assert module.teamTiming() == {"peak": "mid"}
