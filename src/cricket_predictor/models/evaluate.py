"""Metrics, per-over error breakdown, baseline comparison and prediction-interval calibration."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, median_absolute_error, r2_score

from cricket_predictor.features.builder import BASELINE_COLUMN, TARGET
from cricket_predictor.formats import FormatConfig


def regression_metrics(y_true, y_pred) -> dict[str, float]:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "median_ae": float(median_absolute_error(y_true, y_pred)),
        "r2": float(r2_score(y_true, y_pred)),
        "bias": float(np.mean(y_pred - y_true)),   # >0 = over-predicts on average
    }


def over_buckets(cfg: FormatConfig, n_buckets: int = 5) -> list[tuple[int, int]]:
    """Split overs 1..max_overs-1 into roughly equal ranges (ODI: 1-10, 11-20, ... 41-49)."""
    last = cfg.max_overs - 1
    size = int(np.ceil(last / n_buckets))
    return [(lo, min(lo + size - 1, last)) for lo in range(1, last + 1, size)]


def _bucket_labels(overs: pd.Series, buckets: list[tuple[int, int]]) -> pd.Series:
    out = pd.Series(index=overs.index, dtype=object)
    for lo, hi in buckets:
        out[(overs >= lo) & (overs <= hi)] = f"{lo}-{hi}"
    return out


def error_by_over(df: pd.DataFrame, pred, cfg: FormatConfig) -> pd.DataFrame:
    """MAE of the model and of the run-rate baseline per bucket of overs completed.

    `skill` = 1 - model_mae / baseline_mae  (0 = no better than baseline, >0 = better).
    """
    tmp = pd.DataFrame({
        "bucket": _bucket_labels(df["overs_completed"], over_buckets(cfg)),
        "model_ae": np.abs(df[TARGET].to_numpy() - np.asarray(pred)),
        "baseline_ae": np.abs(df[TARGET].to_numpy() - df[BASELINE_COLUMN].to_numpy()),
    })
    g = tmp.groupby("bucket", sort=False).agg(
        n=("model_ae", "size"), model_mae=("model_ae", "mean"), baseline_mae=("baseline_ae", "mean"))
    g["skill"] = 1 - g["model_mae"] / g["baseline_mae"]
    return g.reset_index()


def residual_quantiles(df: pd.DataFrame, pred, cfg: FormatConfig,
                       lo: float = 0.10, hi: float = 0.90) -> list[dict]:
    """Empirical (true - predicted) quantiles per over bucket, for prediction ranges.

    Use residuals from data the model did NOT train on. The range for a new prediction is
    [pred + q_lo, pred + q_hi]; it should cover roughly (hi - lo) of future outcomes.
    """
    resid = df[TARGET].to_numpy() - np.asarray(pred)
    overs = df["overs_completed"].to_numpy()
    out = []
    for b_lo, b_hi in over_buckets(cfg):
        r = resid[(overs >= b_lo) & (overs <= b_hi)]
        if len(r) == 0:
            continue
        out.append({"from": b_lo, "to": b_hi, "n": int(len(r)),
                    "q_lo": float(np.quantile(r, lo)), "q_hi": float(np.quantile(r, hi))})
    return out


def interval_coverage(df: pd.DataFrame, pred, intervals: list[dict]) -> float:
    """Share of rows whose true final score lands inside the calibrated range."""
    y, pred, overs = df[TARGET].to_numpy(), np.asarray(pred), df["overs_completed"].to_numpy()
    inside = np.zeros(len(df), dtype=bool)
    for iv in intervals:
        m = (overs >= iv["from"]) & (overs <= iv["to"])
        inside[m] = (y[m] >= pred[m] + iv["q_lo"]) & (y[m] <= pred[m] + iv["q_hi"])
    return float(inside.mean())