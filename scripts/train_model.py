
import sys
from pathlib import Path

# Add the src directory to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from cricket_predictor.models.train import train


def main():
    print("=" * 55)
    print("       CRICKET SCORE PREDICTOR - MODEL TRAINING")
    print("=" * 55)

    print("\nStarting ODI model training...")
    print("This may take some time. Please don't close the terminal.\n")

    train("ODI")

    print("\nTraining process completed!")


if __name__ == "__main__":
    main()
