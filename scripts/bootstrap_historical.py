#!/usr/bin/env python
"""CLI entry point for historical data backfill"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pipeline.historical_pipeline import run_historical_backfill


def main():
    parser = argparse.ArgumentParser(
        description="Backfill historical bushfire and air quality data (2019-2023)"
    )

    parser.add_argument(
        "--years",
        type=int,
        nargs="+",
        default=list(range(2019, 2024)),
        help="Years to backfill (default: 2019-2023)",
    )

    parser.add_argument(
        "--skip-ga-polygons",
        action="store_true",
        help="Skip loading GA fire polygons",
    )

    parser.add_argument(
        "--skip-waqi-csvs",
        action="store_true",
        help="Skip loading WAQI historical CSVs",
    )

    parser.add_argument(
        "--skip-risk",
        action="store_true",
        help="Skip risk score computation",
    )

    args = parser.parse_args()

    run_historical_backfill(
        firms_years=args.years,
        load_ga_polygons=not args.skip_ga_polygons,
        load_waqi_csvs=not args.skip_waqi_csvs,
        rebuild_risk=not args.skip_risk,
    )


if __name__ == "__main__":
    main()
