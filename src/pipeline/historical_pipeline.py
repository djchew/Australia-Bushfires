"""Historical data backfill pipeline (2019-2023)"""

import pandas as pd
import sqlite3
from datetime import datetime
from pathlib import Path
from src.config import (
    DB_PATH,
    DATA_PROCESSED,
    STUDY_YEARS,
)
from src.ingestion import firms_ingestor, ga_ingestor, waqi_ingestor
from src.processing import hotspot_processor, aq_processor, spatial_joiner, risk_scorer


def init_database(db_path: Path = DB_PATH) -> None:
    """Initialize SQLite database with schema.

    Args:
        db_path: Path to SQLite database
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS refresh_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            dataset TEXT NOT NULL,
            status TEXT NOT NULL,
            rows_added INTEGER,
            duration_s REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS city_registry (
            city_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            state TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            waqi_station_id TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS download_manifest (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dataset TEXT NOT NULL,
            year INTEGER,
            filename TEXT NOT NULL,
            downloaded_at TIMESTAMP,
            checksum TEXT
        )
    """)

    conn.commit()
    conn.close()


def log_refresh(
    dataset: str,
    status: str,
    rows_added: int = 0,
    duration_s: float = 0,
    db_path: Path = DB_PATH,
) -> None:
    """Log refresh event to database.

    Args:
        dataset: Name of dataset (e.g., 'firms_hotspots', 'air_quality')
        status: Status (e.g., 'success', 'failed')
        rows_added: Number of rows added/processed
        duration_s: Duration in seconds
        db_path: Path to SQLite database
    """
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO refresh_log (date, dataset, status, rows_added, duration_s)
        VALUES (?, ?, ?, ?, ?)
    """, (datetime.today().date().isoformat(), dataset, status, rows_added, duration_s))

    conn.commit()
    conn.close()


def run_historical_backfill(
    firms_years: list = None,
    load_ga_polygons: bool = True,
    load_waqi_csvs: bool = True,
    rebuild_risk: bool = True,
) -> None:
    """Run full historical data backfill for 2019-2023.

    Args:
        firms_years: List of years to backfill (default: STUDY_YEARS)
        load_ga_polygons: Whether to load GA fire polygons
        load_waqi_csvs: Whether to load WAQI historical CSVs
        rebuild_risk: Whether to recompute risk scores at end
    """
    firms_years = firms_years or STUDY_YEARS
    print("=== HISTORICAL BACKFILL PIPELINE ===\n")

    init_database()

    print("1. Loading FIRMS hotspots...")
    start_time = datetime.now()
    try:
        hotspots_df = firms_ingestor.load_all_firms_archives(years=firms_years)
        if not hotspots_df.empty:
            hotspots_df = hotspot_processor.clean_hotspots(hotspots_df)
            hotspots_df = hotspot_processor.compute_frp_percentiles(hotspots_df)
            hotspots_df = hotspot_processor.assign_state_from_geometry(hotspots_df)

            hotspots_parquet = DATA_PROCESSED / "hotspots.parquet"
            hotspots_df.to_parquet(hotspots_parquet, index=False)
            print(f"   ✓ Saved {len(hotspots_df)} hotspots to {hotspots_parquet.name}")

            duration = (datetime.now() - start_time).total_seconds()
            log_refresh("firms_hotspots", "success", len(hotspots_df), duration)
        else:
            print("   ✗ No FIRMS data loaded")
            log_refresh("firms_hotspots", "failed")

    except Exception as e:
        print(f"   ✗ Error: {e}")
        log_refresh("firms_hotspots", "failed")

    print("\n2. Loading Geoscience Australia fire polygons...")
    start_time = datetime.now()
    try:
        if load_ga_polygons:
            from src.config import DATA_RAW
            ga_gdb = DATA_RAW / "ga_bushfire" / "Historical_Bushfire_Boundaries_v3.gdb"

            if ga_gdb.exists():
                polygons_gdf = ga_ingestor.load_fire_polygons(ga_gdb)
                polygons_gdf = ga_ingestor.simplify_polygons(polygons_gdf, tolerance=0.01)

                from src.processing import polygon_processor
                polygons_gdf = polygon_processor.simplify_polygons(polygons_gdf)

                polygons_parquet = DATA_PROCESSED / "fire_polygons.parquet"
                polygons_gdf.to_parquet(polygons_parquet, index=False)
                print(f"   ✓ Saved {len(polygons_gdf)} polygons to {polygons_parquet.name}")

                duration = (datetime.now() - start_time).total_seconds()
                log_refresh("fire_polygons", "success", len(polygons_gdf), duration)
            else:
                print(f"   ✗ GeoDatabase not found: {ga_gdb}")
                log_refresh("fire_polygons", "failed")

    except Exception as e:
        print(f"   ✗ Error: {e}")
        log_refresh("fire_polygons", "failed")

    print("\n3. Loading air quality data...")
    start_time = datetime.now()
    try:
        if load_waqi_csvs:
            aq_df = waqi_ingestor.load_all_waqi_csvs()
            if not aq_df.empty:
                aq_df = aq_processor.normalize_pm25(aq_df)
                aq_df = aq_processor.compute_rolling_averages(aq_df)
                aq_df = aq_processor.add_aqi_category(aq_df)
                aq_df = aq_processor.gap_fill(aq_df)

                aq_parquet = DATA_PROCESSED / "air_quality.parquet"
                aq_df.to_parquet(aq_parquet, index=False)
                print(f"   ✓ Saved {len(aq_df)} air quality records to {aq_parquet.name}")

                duration = (datetime.now() - start_time).total_seconds()
                log_refresh("air_quality", "success", len(aq_df), duration)
            else:
                print("   ✗ No air quality data loaded (ensure CSVs are in data/raw/waqi/)")
                log_refresh("air_quality", "failed")

    except Exception as e:
        print(f"   ✗ Error: {e}")
        log_refresh("air_quality", "failed")

    print("\n4. Computing risk scores...")
    start_time = datetime.now()
    try:
        if rebuild_risk:
            hotspots_agg = hotspot_processor.aggregate_by_state_day(hotspots_df)

            if "aq_df" in locals() and not aq_df.empty:
                risk_df = risk_scorer.compute_daily_risk_scores(hotspots_agg, aq_df)
            else:
                risk_df = risk_scorer.compute_daily_risk_scores(hotspots_agg, pd.DataFrame())

            risk_parquet = DATA_PROCESSED / "risk_scores.parquet"
            risk_df.to_parquet(risk_parquet, index=False)
            print(f"   ✓ Saved {len(risk_df)} risk records to {risk_parquet.name}")

            duration = (datetime.now() - start_time).total_seconds()
            log_refresh("risk_scores", "success", len(risk_df), duration)

    except Exception as e:
        print(f"   ✗ Error: {e}")
        log_refresh("risk_scores", "failed")

    print("\n=== BACKFILL COMPLETE ===")


if __name__ == "__main__":
    run_historical_backfill()
