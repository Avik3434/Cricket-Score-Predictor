"""Custom estimators. Lives in the package (not a script) so saved models can be unpickled."""
from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin, clone


class FinalScoreModel(BaseEstimator, RegressorMixin):
    """Wrap a regressor/pipeline so it predicts the innings' final total.

    predict_remaining=True  -> the inner model learns *runs still to come* (final - score)
                               and the current score is added back. Usually easier to learn.
    predict_remaining=False -> the inner model learns the final total directly.

    Either way the output is never below the current score.
    """

    def __init__(self, regressor, predict_remaining: bool = True, score_col: str = "score"):
        self.regressor = regressor
        self.predict_remaining = predict_remaining
        self.score_col = score_col

    def fit(self, X, y):
        y = np.asarray(y, dtype=float)
        target = y - X[self.score_col].to_numpy() if self.predict_remaining else y
        self.regressor_ = clone(self.regressor).fit(X, target)
        return self

    def predict(self, X):
        score = X[self.score_col].to_numpy(dtype=float)
        pred = self.regressor_.predict(X)
        if self.predict_remaining:
            pred = score + pred
        return np.maximum(pred, score)