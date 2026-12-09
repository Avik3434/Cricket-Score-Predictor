
from pathlib import Path
import json
import sys

import joblib
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = PROJECT_ROOT / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from cricket_predictor.config import MODELS_DIR


class ModelService:
    def __init__(self):
        self.model = None
        self.metadata = None
        self.metrics = None

        self.model_path = MODELS_DIR / "odi" / "model.joblib"
        self.meta_path = MODELS_DIR / "odi" / "meta.json"
        self.metrics_path = MODELS_DIR / "odi" / "metrics.json"

    def load_model(self):
        if self.model is not None:
            return True

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Trained model not found: {self.model_path}"
            )

        self.model = joblib.load(self.model_path)

        with open(self.meta_path, "r", encoding="utf-8") as file:
            self.metadata = json.load(file)

        with open(self.metrics_path, "r", encoding="utf-8") as file:
            self.metrics = json.load(file)

        return True

    def predict(self, features):
        if self.model is None:
            self.load_model()

        numeric = self.metadata["numeric_features"]
        categorical = self.metadata["categorical_features"]
        required = numeric + categorical

        missing = [name for name in required if name not in features]
        if missing:
            raise ValueError(f"Missing prediction features: {missing}")

        input_data = pd.DataFrame(
            [{name: features[name] for name in required}]
        )

        prediction = self.model.predict(input_data)[0]

        return round(float(prediction))

    def get_metrics(self):
        if self.metrics is None:
            self.load_model()
        return self.metrics

    def get_metadata(self):
        if self.metadata is None:
            self.load_model()
        return self.metadata

    def get_model_name(self):
        return "Random Forest"
