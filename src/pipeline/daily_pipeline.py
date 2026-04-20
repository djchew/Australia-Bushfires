"""Daily incremental data refresh pipeline"""

import pandas as pd
from datetime import date, timedelta
from src.config import DATA_PROCESSED, DB_PATH, CITIES, WAQI_TOKEN
from src.ingestion import dea_ingestor, waqi_ingestor
from src.processing import hotspot_processor, aq_processor, spatial_joiner, risk_scorer
from src.pipeline.historical_pipeline import log_refresh


def append_to_parquet(
    parquet_path,
    new_data_df: pd.DataFrame,
    unique_cols: list = None,
) -> None:
    """Append new data to existing parquet file with deduplication.

    Args:
        parquet_path: Path to parquet file
        new_data_df: DataFrame with new rows
        unique_cols: Columns to use for deduplication (if None, no dedup)
    """
    if new_data_df.empty:
        return

    try:
        existing_df = pd.read_parquet(parquet_path)
        combined = pd.concat([existing_df, new_data_df], ignore_index=True)

        if unique_cols:
            combined = combined.drop_duplicates(subset=unique_cols, keep="last")

        combined.to_parquet(parquet_path, index=False)
    except FileNotFoundError:
        new_data_df.to_parquet(parquet_path, index=False)


def run_daily_refresh(
    target_date: date = None,
) -> dict:
    """Run daily incremental refresh (typically for yesterday's date).

    Args:
        target_date: Date to refresh (default: yesterday)

    Returns:
        Dict with refresh summary
    """
    target_date = target_date or (date.today() - timedelta(days=1))
    print(f"=== DAILY REFRESH: {target_date} ===\n")

    summary = {
        "date": target_date.isoformat(),
        "dea_hotspots": 0,
        "air_quality": 0,
        "risk_scores": 0,
        "status": "success",
    }

    print("1. Fetching DEA hotspots...")
    try:
        dea_gdf = dea_ingestor.fetch_dea_hotspots(target_date)

        if not dea_gdf.empty:
            hotspots_df = pd.DataFrame({
                "acq_date": [target_date] * len(dea_gdf),
                "latitude": dea_gdf.geometry.y,
                "longitude": dea_gdf.geometry.x,
                "frp": dea_gdf.get("frp", 0),
                "confidence": dea_gdf.get("confidence", 80),
                "instrument": "DEA",
            })

            hotspots_df = hotspot_processor.clean_hotspots(hotspots_df)
            hotspots_df = hotspot_processor.compute_frp_percentiles(hotspots_df)
            hotspots_df = hotspot_processor.assign_state_from_geometry(hotspots_df)

            hotspots_parquet = DATA_PROCESSED / "hotspots.parquet"
            append_to_parquet(
                hotspots_parquet,
                hotspots_df,
                unique_cols=["acq_date", "latitude", "longitude"],
            )

            print(f"   ✓ Appended {len(hotspots_df)} DEA hotspots")
            summary["dea_hotspots"] = len(hotspots_df)
            log_refresh("dea_hotspots", "success", len(hotspots_df))

        else:
            print("   ℹ No DEA hotspots for this date")

    except Exception as e:
        print(f"   ✗ Error: {e}")
        summary["status"] = "partial_failure"
        log_refresh("dea_hotspots", "failed")

    print("\n2. Fetching air quality data...")
    try:
        aq_df = waqi_ingestor.fetch_today_waqi(CITIES)

        if not aq_df.empty:
            aq_df = aq_processor.normalize_pm25(aq_df)
            aq_df = aq_processor.add_aqi_category(aq_df)

            aq_parquet = DATA_PROCESSED / "air_quality.parquet"
            append_to_parquet(
                aq_parquet,
                aq_df,
                unique_cols=["date", "city_id"],
            )

            print(f"   ✓ Appended {len(aq_df)} air quality records")
            summary["air_quality"] = len(aq_df)
            log_refresh("air_quality", "success", len(aq_df))

        else:
            print("   ℹ No air quality data available")

    except Exception as e:
        print(f"   ✗ Error: {e}")
        summary["status"] = "partial_failure"
        log_refresh("air_quality", "failed")

    print("\n3. Computing risk scores...")
    try:
        hotspots_parquet = DATA_PROCESSED / "hotspots.parquet"
        if hotspots_parquet.exists():
            hotspots_df = pd.read_parquet(hotspots_parquet)
            hotspots_agg = hotspot_processor.aggregate_by_state_day(
                hotspots_df[hotspots_df["acq_date"] == target_date]
            )

            aq_parquet = DATA_PROCESSED / "air_quality.parquet"
            if aq_parquet.exists():
                aq_df = pd.read_parquet(aq_parquet)
                aq_today = aq_df[aq_df["date"] == target_date]
            else:
                aq_today = pd.DataFrame()

            risk_df = risk_scorer.compute_daily_risk_scores(hotspots_agg, aq_today)

            if not risk_df.empty:
                risk_parquet = DATA_PROCESSED / "risk_scores.parquet"
                append_to_parquet(
                    risk_parquet,
                    risk_df,
                    unique_cols=["date", "state"],
                )

                print(f"   ✓ Computed {len(risk_df)} risk scores")
                summary["risk_scores"] = len(risk_df)
                log_refresh("risk_scores", "success", len(risk_df))

    except Exception as e:
        print(f"   ✗ Error: {e}")
        summary["status"] = "partial_failure"
        log_refresh("risk_scores", "failed")

    print(f"\n=== REFRESH COMPLETE: {summary['status'].upper()} ===")
    print(f"Summary: {summary}")

    return summary


if __name__ == "__main__":
    run_daily_refresh()
