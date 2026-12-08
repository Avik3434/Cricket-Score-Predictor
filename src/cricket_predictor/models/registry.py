"""Save / load a trained model with its metrics and metadata, one folder per format."""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np

from cricket_predictor.config import MODELS_DIR


def _builtin(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"Not JSON serializable: {type(o)}")


def format_dir(format_key: str, models_dir: Path = MODELS_DIR) -> Path:
    return Path(models_dir) / format_key.lower()


def save_artifacts(format_key: str, model, metrics: dict, meta: dict,
                   models_dir: Path = MODELS_DIR) -> Path:
    d = format_dir(format_key, models_dir)
    d.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, d / "model.joblib")
    (d / "metrics.json").write_text(json.dumps(metrics, indent=2, default=_builtin))
    (d / "meta.json").write_text(json.dumps(meta, indent=2, default=_builtin))
    return d


def artifacts_exist(format_key: str, models_dir: Path = MODELS_DIR) -> bool:
    d = format_dir(format_key, models_dir)
    return all((d / f).exists() for f in ("model.joblib", "metrics.json", "meta.json"))


def load_artifacts(format_key: str, models_dir: Path = MODELS_DIR):
    """Return (model, metrics, meta). Raises FileNotFoundError if the format isn't trained."""
    d = format_dir(format_key, models_dir)
    if not artifacts_exist(format_key, models_dir):
        raise FileNotFoundError(f"No trained {format_key} model in {d}")
    return (joblib.load(d / "model.joblib"),
            json.loads((d / "metrics.json").read_text()),
            json.loads((d / "meta.json").read_text()))