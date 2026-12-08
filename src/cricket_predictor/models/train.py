"""Train, select and save the score-prediction model for one format.

Protocol (the order matters):
  1. Split MATCHES by date: oldest 70% train, next 15% validation, newest 15% test.
  2. Fit every candidate on train, compare on validation. The test set is not touched.
  3. Calibrate prediction ranges from the best model's validation residuals.
  4. Refit the winner on train+validation and report on test, once.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from cricket_predictor.config import MODELS_DIR, PROCESSED_DIR, RANDOM_SEED
from cricket_predictor.features.builder import (
    BASELINE_COLUMN, CATEGORICAL_FEATURES, FEATURES, NUMERIC_FEATURES, TARGET)
from cricket_predictor.formats import FormatConfig, get_format
from cricket_predictor.models import evaluate as ev
from cricket_predictor.models.estimators import FinalScoreModel
from cricket_predictor.models.registry import save_artifacts

log = logging.getLogger(__name__)

MIN_CATEGORY_ROWS = 100   # categories rarer than this (~2 matches) are pooled as "infrequent"


def temporal_split(df: pd.DataFrame, val_frac: float = 0.15, test_frac: float = 0.15):
    """Split by match, ordered by date. Returns (train, val, test) with no shared matches."""
    matches = (df.groupby("match_id")["date"].first().reset_index()
               .sort_values(["date", "match_id"], kind="stable").reset_index(drop=True))
    n = len(matches)
    n_test, n_val = int(round(n * test_frac)), int(round(n * val_frac))
    n_train = n - n_val - n_test
    if min(n_train, n_val, n_test) < 1:
        raise ValueError(f"Too few matches ({n}) to split")
    ids = matches["match_id"]
    parts = (ids[:n_train], ids[n_train:n_train + n_val], ids[n_train + n_val:])
    return tuple(df[df["match_id"].isin(p)].reset_index(drop=True) for p in parts)


def make_preprocessor() -> ColumnTransformer:
    return ColumnTransformer([
        ("num", StandardScaler(), NUMERIC_FEATURES),
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=MIN_CATEGORY_ROWS,
                              sparse_output=False, dtype=np.float32), CATEGORICAL_FEATURES),
    ])


def default_candidates(seed: int = RANDOM_SEED) -> dict[str, object]:
    return {
        "ridge": Ridge(alpha=10.0),
        "random_forest": RandomForestRegressor(
            n_estimators=150, min_samples_leaf=20, max_features=0.5, n_jobs=-1, random_state=seed),
        "hist_gradient_boosting": HistGradientBoostingRegressor(
            max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=50,
            l2_regularization=1.0, early_stopping=False, random_state=seed),
    }


def _wrap(regressor, predict_remaining: bool) -> FinalScoreModel:
    pipe = Pipeline([("pre", make_preprocessor()), ("reg", regressor)])
    return FinalScoreModel(pipe, predict_remaining=predict_remaining)


def _model_meta(cfg: FormatConfig, name: str, train_val: pd.DataFrame, test: pd.DataFrame,
                intervals: list[dict], predict_remaining: bool) -> dict:
    per_match = train_val.groupby("match_id")[["venue"]].first()
    venue_counts = per_match["venue"].value_counts()
    teams = sorted(set(train_val["batting_team"]) | set(train_val["bowling_team"]))
    return {
        "format": cfg.key, "max_overs": cfg.max_overs,
        "recent_window_overs": cfg.recent_window_overs,
        "model": name, "predict_remaining": predict_remaining,
        "numeric_features": NUMERIC_FEATURES, "categorical_features": CATEGORICAL_FEATURES,
        "teams": teams,
        "venues": venue_counts.index.tolist(), "venue_match_counts": venue_counts.to_dict(),
        "intervals": intervals, "interval_quantiles": [0.10, 0.90],
        "trained_on_matches": int(train_val["match_id"].nunique()),
        "trained_through": str(train_val["date"].max().date()),
        "test_period": [str(test["date"].min().date()), str(test["date"].max().date())],
        "sklearn_version": sklearn.__version__,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def train(format_key: str, *, features_path: Path | None = None, models_dir: Path = MODELS_DIR,
          gender: str | None = "male", predict_remaining: bool = True,
          val_frac: float = 0.15, test_frac: float = 0.15,
          candidates: dict[str, object] | None = None, save: bool = True) -> dict:
    cfg = get_format(format_key)
    path = Path(features_path or PROCESSED_DIR / f"{cfg.key.lower()}_features.parquet")
    df = pd.read_parquet(path)
    if gender:
        df = df[df["gender"] == gender].reset_index(drop=True)
    n_matches = df["match_id"].nunique()
    if n_matches < 100:
        log.warning("Only %d matches - results will be very noisy", n_matches)

    train_df, val_df, test_df = temporal_split(df, val_frac, test_frac)
    log.info("Split: train %d / val %d / test %d matches",
             train_df.match_id.nunique(), val_df.match_id.nunique(), test_df.match_id.nunique())

    # --- 2. compare candidates on validation -------------------------------------------------
    cands = candidates or default_candidates()
    val_report: dict[str, dict] = {"baseline": ev.regression_metrics(val_df[TARGET], val_df[BASELINE_COLUMN])}
    val_preds: dict[str, np.ndarray] = {}
    for name, reg in cands.items():
        model = _wrap(reg, predict_remaining).fit(train_df[FEATURES], train_df[TARGET])
        val_preds[name] = model.predict(val_df[FEATURES])
        val_report[name] = ev.regression_metrics(val_df[TARGET], val_preds[name])
        log.info("val  %-24s MAE %.2f  RMSE %.2f  R2 %.3f", name,
                 val_report[name]["mae"], val_report[name]["rmse"], val_report[name]["r2"])
    log.info("val  %-24s MAE %.2f", "baseline", val_report["baseline"]["mae"])

    best = min(cands, key=lambda k: val_report[k]["mae"])
    beats_baseline = val_report[best]["mae"] < val_report["baseline"]["mae"]
    if not beats_baseline:
        log.warning("Best model (%s) does not beat the run-rate baseline on validation", best)

    # --- 3. calibrate ranges on validation residuals ----------------------------------------
    intervals = ev.residual_quantiles(val_df, val_preds[best], cfg)

    # --- 4. refit on train+val, evaluate on test once ---------------------------------------
    train_val = pd.concat([train_df, val_df], ignore_index=True)
    final = _wrap(cands[best], predict_remaining).fit(train_val[FEATURES], train_val[TARGET])
    test_pred = final.predict(test_df[FEATURES])
    by_over = ev.error_by_over(test_df, test_pred, cfg)

    metrics = {
        "format": cfg.key, "gender": gender, "selected_model": best,
        "beats_baseline_on_validation": beats_baseline,
        "split_matches": {"train": int(train_df.match_id.nunique()),
                          "val": int(val_df.match_id.nunique()),
                          "test": int(test_df.match_id.nunique())},
        "validation": val_report,
        "test": {
            "model": ev.regression_metrics(test_df[TARGET], test_pred),
            "baseline": ev.regression_metrics(test_df[TARGET], test_df[BASELINE_COLUMN]),
            "interval_coverage": ev.interval_coverage(test_df, test_pred, intervals),
            "by_over": by_over.to_dict(orient="records"),
        },
    }
    log.info("TEST %s MAE %.2f vs baseline %.2f | 80%% range coverage %.1f%%", best,
             metrics["test"]["model"]["mae"], metrics["test"]["baseline"]["mae"],
             100 * metrics["test"]["interval_coverage"])

    meta = _model_meta(cfg, best, train_val, test_df, intervals, predict_remaining)
    if save:
        out = save_artifacts(cfg.key, final, metrics, meta, models_dir)
        log.info("Saved to %s", out)
    return {"model": final, "metrics": metrics, "meta": meta}