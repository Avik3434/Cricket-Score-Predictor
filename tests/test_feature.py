import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cricket_predictor.features import encoders  # noqa: E402
from cricket_predictor.features.builder import (  # noqa: E402
    BASELINE_COLUMN, FEATURES, TARGET, build_features)
from cricket_predictor.formats import get_format  # noqa: E402

ODI = get_format("ODI")
N = ODI.recent_window_overs


def make_balls(match_id="m1", legal_balls=300, runs=None, wicket_at=(), wide_after=(),
               innings=1, batting="A", bowling="B", venue="V", toss_winner="A"):
    """Synthetic delivery table. `runs` maps legal-ball number -> runs (default 1).
    `wicket_at` lists legal-ball numbers with a wicket; `wide_after` lists legal-ball
    numbers followed by a 1-run wide."""
    runs = runs or {}
    rows, idx = [], 0

    def add(legal, is_legal, r, wk):
        nonlocal idx
        rows.append(dict(match_id=match_id, date="2020-01-01", gender="male",
                         team_type="international", venue=venue, toss_winner=toss_winner,
                         innings=innings, batting_team=batting, bowling_team=bowling,
                         delivery_idx=idx, legal_ball=legal, is_legal=is_legal,
                         runs_total=r, is_wicket=wk))
        idx += 1

    for b in range(1, legal_balls + 1):
        add(b, True, runs.get(b, 1), b in wicket_at)
        if b in wide_after:
            add(b, False, 1, False)
    return pd.DataFrame(rows)


def test_one_row_per_over_excluding_final(tmp_path=None):
    f = build_features(make_balls(), ODI)
    assert list(f["overs_completed"]) == list(range(1, 50))


def test_values_with_constant_scoring():
    f = build_features(make_balls(), ODI).set_index("overs_completed")
    assert f.loc[20, "score"] == 120 and f.loc[20, "run_rate"] == 6.0
    assert f.loc[3, "runs_recent"] == 18                  # window clipped to 3 overs
    assert f.loc[30, "runs_recent"] == 6 * N              # full window
    assert f.loc[30, "balls_left"] == 120
    assert (f[TARGET] == 300).all()
    assert np.allclose(f[BASELINE_COLUMN], 300)           # constant rate -> baseline exact


def test_wicket_counting_and_recent_window():
    f = build_features(make_balls(wicket_at=(10, 100, 290)), ODI).set_index("overs_completed")
    assert f.loc[1, "wickets_lost"] == 0
    assert f.loc[2, "wickets_lost"] == 1                  # ball 10 falls in over 2
    assert f.loc[17, "wickets_lost"] == 2
    assert f.loc[17, "wickets_recent"] == 1               # ball 100 is in the last 10 overs
    assert f.loc[27, "wickets_recent"] == 0               # window is overs 18-27 -> none


def test_all_out_states_are_excluded():
    wk = tuple(range(6, 6 + 10 * 18, 18))                 # 10 wickets, the last at ball 168
    f = build_features(make_balls(legal_balls=max(wk), wicket_at=wk), ODI)
    assert f["wickets_lost"].max() <= 9


def test_wide_does_not_shift_over_boundary():
    f = build_features(make_balls(wide_after=(2,)), ODI).set_index("overs_completed")
    assert f.loc[1, "score"] == 7                         # 6 legal runs + 1 wide
    assert f.loc[1, "balls_left"] == 294
    assert f[TARGET].iloc[0] == 301


def test_second_innings_ignored():
    both = pd.concat([make_balls(), make_balls(innings=2, runs={b: 3 for b in range(1, 301)})])
    f = build_features(both, ODI)
    assert (f[TARGET] == 300).all()


def test_phase_is_that_of_the_next_over():
    f = build_features(make_balls(), ODI).set_index("overs_completed")["phase"]
    assert f[9] == "powerplay" and f[10] == "middle" and f[39] == "middle" and f[40] == "death"


def test_toss_and_names():
    f = build_features(make_balls(toss_winner="A"), ODI)
    assert (f["won_toss"] == 1).all()
    f = build_features(make_balls(toss_winner="B"), ODI)
    assert (f["won_toss"] == 0).all()


def _random_innings(seed, match_id="r"):
    rng = np.random.default_rng(seed)
    runs = {b: int(r) for b, r in enumerate(rng.choice([0, 1, 1, 2, 4, 6], 300), start=1)}
    wk = tuple(sorted(rng.choice(np.arange(1, 280), 7, replace=False).tolist()))
    return runs, wk


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("cut_over", [12, 25, 41])
def test_no_future_leakage(seed, cut_over):
    """Features at over k must not change if everything after over k is altered or removed."""
    runs, wk = _random_innings(seed)
    full = build_features(make_balls(runs=runs, wicket_at=wk), ODI)

    cut = cut_over * ODI.balls_per_over
    future_runs = {b: (runs[b] if b <= cut else 6) for b in runs}      # rewrite the future
    future_wk = tuple(w for w in wk if w <= cut) + (cut + 5, cut + 9)  # and its wickets
    altered = build_features(make_balls(runs=future_runs, wicket_at=future_wk), ODI)
    truncated = build_features(make_balls(legal_balls=cut, runs=runs, wicket_at=wk), ODI)

    keep = [c for c in FEATURES + ["balls_left"]]
    a = full[full.overs_completed <= cut_over].reset_index(drop=True)
    b = altered[altered.overs_completed <= cut_over].reset_index(drop=True)
    c = truncated[truncated.overs_completed <= cut_over].reset_index(drop=True)
    pd.testing.assert_frame_equal(a[keep], b[keep])
    pd.testing.assert_frame_equal(a[keep], c[keep])


def test_missing_columns_raise():
    with pytest.raises(ValueError):
        build_features(make_balls().drop(columns=["venue"]), ODI)


def test_alias_mapping_and_candidates(monkeypatch):
    monkeypatch.setitem(encoders.VENUE_ALIASES, "McLean Park", "McLean Park, Napier")
    assert encoders.normalize_venue("  McLean Park ") == "McLean Park, Napier"
    assert encoders.normalize_venue(None) == "Unknown"
    cands = encoders.find_venue_alias_candidates(["Wankhede Stadium", "Wankhede Stadium, Mumbai", "Eden Gardens"])
    assert list(cands) == ["wankhede stadium"]