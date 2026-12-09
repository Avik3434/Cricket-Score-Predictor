"""Launcher for the Cricket Score Predictor desktop app.

Run from the repository root:  python run_app.py
"""
import sys
from pathlib import Path

# Make `src/` importable even if the package is not pip-installed.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from cricket_predictor.gui.app import run  # noqa: E402

if __name__ == "__main__":
    sys.exit(run())