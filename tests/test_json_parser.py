import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cricket_predictor.data.json_parser import SkipMatch, build_dataset, parse_match  # noqa: E402


def _innings(team, n_overs, wickets=0, target=None, extra_ball_in_first_over=False):
    overs = []
    for o in range(n_overs):
        dels = [{"batter": "A", "bowler": "B", "non_striker": "C",
                 "runs": {"batter": 1, "extras": 0, "total": 1}} for _ in range(6)]
        if o == 0 and extra_ball_in_first_over:
            dels.insert(2, {"batter": "A", "bowler": "B", "non_striker": "C",
                            "extras": {"wides": 1}, "runs": {"batter": 0, "extras": 1, "total": 1}})
        overs.append({"over": o, "deliveries": dels})
    for i in range(wickets):
        overs[min(i, n_overs - 1)]["deliveries"][-1]["wickets"] = [
            {"player_out": f"P{i}", "kind": "bowled"}]
    inn = {"team": team, "overs": overs}
    if target:
        inn["target"] = target
    return inn


def _match(tmp_path, name="1.json", match_type="ODI", overs=50, outcome=None, innings=None):
    data = {
        "meta": {}, "info": {
            "balls_per_over": 6, "city": "X", "dates": ["2020-01-01"], "gender": "male",
            "match_type": match_type, "overs": overs, "team_type": "international",
            "teams": ["T1", "T2"], "toss": {"winner": "T1", "decision": "bat"}, "venue": "V",
            "outcome": outcome or {"winner": "T1", "by": {"runs": 10}}},
        "innings": innings or [_innings("T1", 50), _innings("T2", 50, target={"overs": 50, "runs": 301})],
    }
    p = tmp_path / name
    p.write_text(json.dumps(data))
    return p


def test_full_match_parses(tmp_path):
    df = parse_match(_match(tmp_path))
    assert set(df["innings"]) == {1, 2}
    assert df[df.innings == 1]["legal_ball"].max() == 300
    assert df[df.innings == 1]["runs_total"].sum() == 300


def test_wide_is_not_a_legal_ball(tmp_path):
    inns = [_innings("T1", 50, extra_ball_in_first_over=True)]
    df = parse_match(_match(tmp_path, innings=inns))
    assert df["legal_ball"].max() == 300
    assert (~df["is_legal"]).sum() == 1


def test_reduced_chase_drops_second_innings_only(tmp_path):
    inns = [_innings("T1", 50), _innings("T2", 40, target={"overs": 44, "runs": 250})]
    df = parse_match(_match(tmp_path, innings=inns))
    assert set(df["innings"]) == {1}


def test_all_out_first_innings_is_valid(tmp_path):
    inns = [_innings("T1", 30, wickets=10), _innings("T2", 50, target={"overs": 50, "runs": 181})]
    assert not parse_match(_match(tmp_path, innings=inns)).empty


def test_curtailed_first_innings_skipped(tmp_path):
    inns = [_innings("T1", 30, wickets=4)]
    with pytest.raises(SkipMatch):
        parse_match(_match(tmp_path, innings=inns))


@pytest.mark.parametrize("kw", [{"match_type": "ODM"}, {"match_type": "T20"}, {"overs": 40},
                                {"outcome": {"result": "no result"}}])
def test_unsupported_matches_skipped(tmp_path, kw):
    with pytest.raises(SkipMatch):
        parse_match(_match(tmp_path, **kw))


def test_build_dataset_writes_parquet_and_survives_bad_file(tmp_path):
    raw = tmp_path / "raw"; raw.mkdir()
    _match(raw, "1.json"); _match(raw, "2.json", match_type="ODM")
    (raw / "bad.json").write_text("{not json")
    out = build_dataset(raw, tmp_path / "out")
    assert list(out) == ["ODI"] and out["ODI"].exists()