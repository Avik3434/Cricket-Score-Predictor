"""raw JSON -> interim (delivery table) -> processed (feature table).

    python scripts/build_dataset.py --format ODI
    python scripts/build_dataset.py --format ODI --skip-parse   # features only
"""
import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cricket_predictor.config import INTERIM_DIR, PROCESSED_DIR, RAW_DIR  # noqa: E402
from cricket_predictor.data.json_parser import build_dataset  # noqa: E402
from cricket_predictor.features.builder import build_feature_file  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", default="ODI", choices=["ODI", "T20"])
    ap.add_argument("--raw", type=Path, default=RAW_DIR)
    ap.add_argument("--skip-parse", action="store_true", help="reuse existing interim parquet")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if not args.skip_parse:
        build_dataset(args.raw, INTERIM_DIR, formats=(args.format,))
    build_feature_file(args.format, INTERIM_DIR, PROCESSED_DIR)


if __name__ == "__main__":
    main()