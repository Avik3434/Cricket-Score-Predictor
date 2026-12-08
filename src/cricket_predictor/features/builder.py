"""Turn the flat delivery table into a model-ready table.

One row per *completed over* of a first innings. Each row describes the match state at that
moment and carries the innings' final total as the target.

Leakage rule: every feature in a row at `overs_completed = k` is computed from deliveries up
to and including the k-th over only. `final_score` is the target, never a feature.
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from cricket_predictor.features.encoders import normalize_team, normalize_venue
from cricket_predictor.formats import FormatConfig, get_format

log = logging.getLogger(__name__)

REQUIRED_COLUMNS = [
    "match_id", "date", "gender", "team_type", "venue", "toss_winner", "innings",
    "batting_team", "bowling_team", "delivery_idx", "legal_ball", "is_legal",
    "runs_total", "is_wicket",
]

ID_COLUMNS = ["match_id", "date", "gender", "team_type"]
NUMERIC_FEATURES = ["overs_completed", "score", "wickets_lost", "run_rate",
                    "runs_recent", "wickets_recent", "won_toss"]
CATEGORICAL_FEATURES = ["phase", "batting_team", "bowling_team", "venue"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
BASELINE_COLUMN = "baseline_projection"   # current score + current run rate * overs left
TARGET = "final_score"
OUTPUT_COLUMNS = ID_COLUMNS + FEATURES + ["balls_left", BASELINE_COLUMN, TARGET]


def build_features(balls: pd.DataFrame, cfg: FormatConfig) -> pd.DataFrame:
    """Build the feature table for first innings of `balls` (a delivery table)."""
    missing = set(REQUIRED_COLUMNS) - set(balls.columns)
    if missing:
        raise ValueError(f"Delivery table is missing columns: {sorted(missing)}")

    bpo = cfg.balls_per_over
    df = (balls.loc[balls["innings"] == 1, REQUIRED_COLUMNS]
          .sort_values(["match_id", "delivery_idx"]).copy())
    if df.empty:
        raise ValueError("No first-innings deliveries found")

    # Running totals, ball by ball.
    by_match = df.groupby("match_id", sort=False)
    df["score"] = by_match["runs_total"].cumsum()
    df["wickets_lost"] = df["is_wicket"].astype(int).groupby(df["match_id"], sort=False).cumsum()
    df[TARGET] = by_match["runs_total"].transform("sum")

    # Snapshot = the delivery that completes each over (the 6th legal ball).
    snap = df[df["is_legal"] & (df["legal_ball"] % bpo == 0)].copy()
    snap["overs_completed"] = snap["legal_ball"] // bpo

    # Runs / wickets in the last N overs = difference to the snapshot N overs earlier.
    n = cfg.recent_window_overs
    k_prev = (snap["overs_completed"] - n).clip(lower=0)
    lookup = snap.set_index(["match_id", "overs_completed"])[["score", "wickets_lost"]]
    prev = lookup.reindex(pd.MultiIndex.from_arrays([snap["match_id"], k_prev]))
    at_start = (k_prev == 0).to_numpy()
    prev_score = np.where(at_start, 0, prev["score"].to_numpy())
    prev_wkts = np.where(at_start, 0, prev["wickets_lost"].to_numpy())
    snap["runs_recent"] = snap["score"].to_numpy() - prev_score
    snap["wickets_recent"] = snap["wickets_lost"].to_numpy() - prev_wkts

    # Keep states that still have something to predict.
    k = snap["overs_completed"]
    snap = snap[(k >= 1) & (k <= cfg.max_overs - 1) & (snap["wickets_lost"] < 10)].copy()
    k = snap["overs_completed"]

    snap["run_rate"] = snap["score"] / k
    snap["balls_left"] = cfg.max_balls - snap["legal_ball"]
    snap[BASELINE_COLUMN] = snap["score"] + snap["run_rate"] * (cfg.max_overs - k)
    snap["won_toss"] = (snap["toss_winner"] == snap["batting_team"]).astype(int)
    # Phase of the over about to be bowled (0-indexed), so k=10 in an ODI is "middle".
    snap["phase"] = k.map({v: cfg.phase_for_over(v) for v in k.unique()})

    snap["batting_team"] = snap["batting_team"].map(normalize_team)
    snap["bowling_team"] = snap["bowling_team"].map(normalize_team)
    snap["venue"] = snap["venue"].map(normalize_venue)
    snap["date"] = pd.to_datetime(snap["date"])

    out = snap[OUTPUT_COLUMNS].reset_index(drop=True)
    _validate(out)
    return out


def _validate(df: pd.DataFrame) -> None:
    nulls = df[NUMERIC_FEATURES + [TARGET]].isna().sum()
    if nulls.any():
        raise ValueError(f"NaNs in feature table:\n{nulls[nulls > 0]}")
    if (df[TARGET] < df["score"]).any():
        raise ValueError("final_score smaller than current score - corrupt data")


def build_feature_file(format_key: str, interim_dir: Path, processed_dir: Path) -> Path:
    """Read <format>_balls.parquet and write <format>_features.parquet."""
    cfg = get_format(format_key)
    src = Path(interim_dir) / f"{cfg.key.lower()}_balls.parquet"
    if not src.exists():
        raise FileNotFoundError(f"{src} not found - run the parser first")
    feats = build_features(pd.read_parquet(src), cfg)
    processed_dir = Path(processed_dir)
    processed_dir.mkdir(parents=True, exist_ok=True)
    dst = processed_dir / f"{cfg.key.lower()}_features.parquet"
    feats.to_parquet(dst, index=False)
    log.info("%s: %d matches, %d rows -> %s", cfg.key, feats["match_id"].nunique(), len(feats), dst)
    return dst