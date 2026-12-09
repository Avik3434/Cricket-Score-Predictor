
from __future__ import annotations

import pandas as pd

from cricket_predictor.config import INTERIM_DIR


class DataService:
    """Loads and provides access to the processed ODI ball-by-ball dataset."""

    def __init__(self):
        self.data_path = INTERIM_DIR / "odi_balls.parquet"
        self._data = None

    def load_data(self):
        """Load the ball-by-ball dataset once and cache it."""
        if self._data is not None:
            return self._data

        if not self.data_path.exists():
            raise FileNotFoundError(
                f"ODI dataset not found: {self.data_path}"
            )

        self._data = pd.read_parquet(self.data_path)
        return self._data

    def get_matches(self):
        """Return all available match IDs."""
        data = self.load_data()
        return sorted(data["match_id"].dropna().unique().tolist())

    def get_match_data(self, match_id):
        """Return all deliveries belonging to one match."""
        data = self.load_data()

        match = data[data["match_id"] == match_id].copy()

        if match.empty:
            raise ValueError(f"No data found for match ID: {match_id}")

        return match

    def get_match_score_progression(self, match_id, innings=1):
        """Return the cumulative score after each legal delivery."""
        match = self.get_match_data(match_id)

        required = {"innings", "legal_ball", "runs_total"}
        missing = required - set(match.columns)

        if missing:
            raise ValueError(
                f"Dataset is missing required columns: {sorted(missing)}"
            )

        innings_data = match[
            match["innings"] == innings
        ].copy()

        if innings_data.empty:
            raise ValueError(
                f"No data found for innings {innings} in match {match_id}"
            )

        # Combine runs from deliveries sharing the same legal-ball count.
        progression = (
            innings_data
            .groupby("legal_ball", as_index=False)["runs_total"]
            .sum()
            .sort_values("legal_ball")
        )

        progression["score"] = progression["runs_total"].cumsum()
        progression["overs"] = progression["legal_ball"] / 6

        return progression[["overs", "score"]].reset_index(drop=True)

    def get_match_summary(self, match_id, innings=1):
        """Return basic score information for a match innings."""
        progression = self.get_match_score_progression(
            match_id, innings
        )

        final_score = int(progression["score"].iloc[-1])
        overs = float(progression["overs"].iloc[-1])

        run_rate = (
            round(final_score / overs, 2)
            if overs > 0 else 0.0
        )

        return {
            "final_score": final_score,
            "overs": round(overs, 1),
            "run_rate": run_rate,
        }
