#!/usr/bin/env python
"""CLI entry point for daily data refresh"""

import argparse
import sys
from pathlib import Path
from datetime import date, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pipeline.daily_pipeline import run_daily_refresh


def main():
    parser = argparse.ArgumentParser(
        description="Run daily incremental refresh for bushfire and air quality data"
    )

    parser.add_argument(
        "--date",
        type=str,
        default="yesterday",
        help="Date to refresh (YYYY-MM-DD or 'yesterday', default: yesterday)",
    )

    args = parser.parse_args()

    if args.date.lower() == "yesterday":
        target_date = date.today() - timedelta(days=1)
    else:
        target_date = date.fromisoformat(args.date)

    summary = run_daily_refresh(target_date)

    exit_code = 0 if summary["status"] == "success" else 1
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
