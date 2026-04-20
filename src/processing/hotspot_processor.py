"""Hotspot data processing and cleaning"""

import pandas as pd
import numpy as np
from typing import Optional


def clean_hotspots(df: pd.DataFrame, confidence_threshold: int = 30) -> pd.DataFrame:
    """Clean hotspot data: drop low confidence, remove duplicates.

    Args:
        df: DataFrame with hotspot records
        confidence_threshold: Minimum confidence to keep (0-100)

    Returns:
        Cleaned DataFrame
    """
    df = df.copy()

    if "confidence" in df.columns:
        df = df[df["confidence"] >= confidence_threshold]

    df = df.drop_duplicates(
        subset=["acq_date", "latitude", "longitude"],
        keep="first"
    )

    return df.reset_index(drop=True)


def compute_frp_percentiles(df: pd.DataFrame) -> pd.DataFrame:
    """Compute FRP percentile for color scaling in visualizations.

    Args:
        df: DataFrame with frp column

    Returns:
        DataFrame with added frp_pct column (0-100)
    """
    df = df.copy()

    if "frp" not in df.columns or df["frp"].isna().all():
        df["frp_pct"] = 50
        return df

    valid_frp = df["frp"].dropna()
    if len(valid_frp) == 0:
        df["frp_pct"] = 50
        return df

    min_frp = valid_frp.min()
    max_frp = valid_frp.max()

    if max_frp == min_frp:
        df["frp_pct"] = 50
    else:
        df["frp_pct"] = (
            (df["frp"] - min_frp) / (max_frp - min_frp) * 100
        ).fillna(50)

    return df


def aggregate_by_state_day(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate hotspots by state and day.

    Args:
        df: DataFrame with hotspots

    Returns:
        DataFrame with daily aggregates per state
    """
    df = df.copy()

    if "state" not in df.columns:
        df["state"] = ""

    if "acq_date" not in df.columns:
        return pd.DataFrame()

    groupby_cols = [col for col in ["acq_date", "state"] if col in df.columns]

    agg_dict = {}
    if "latitude" in df.columns:
        agg_dict["latitude"] = "count"
    agg_dict["frp"] = "sum"
    if "brightness" in df.columns:
        agg_dict["brightness"] = "max"

    aggregated = df.groupby(groupby_cols, as_index=False).agg(agg_dict)
    aggregated.rename(columns={"latitude": "fire_count"}, inplace=True)

    if "frp" in aggregated.columns:
        aggregated.rename(columns={"frp": "total_frp"}, inplace=True)

    return aggregated


def filter_by_date_range(
    df: pd.DataFrame,
    start_date: pd.Timestamp,
    end_date: pd.Timestamp,
) -> pd.DataFrame:
    """Filter hotspots to a date range.

    Args:
        df: DataFrame with acq_date column
        start_date: Start date (inclusive)
        end_date: End date (inclusive)

    Returns:
        Filtered DataFrame
    """
    df = df.copy()

    if "acq_date" not in df.columns:
        return df

    df["acq_date"] = pd.to_datetime(df["acq_date"])

    return df[
        (df["acq_date"] >= start_date) & (df["acq_date"] <= end_date)
    ]


def assign_state_from_geometry(
    hotspots_df: pd.DataFrame,
    state_boundaries_gdf: Optional[object] = None,
) -> pd.DataFrame:
    """Assign state to each hotspot based on lat/lon.

    If state_boundaries_gdf is not provided, uses a simplified lookup table.

    Args:
        hotspots_df: DataFrame with latitude, longitude
        state_boundaries_gdf: Optional GeoDataFrame with state polygons

    Returns:
        DataFrame with state column assigned
    """
    df = hotspots_df.copy()

    state_lookup = {
        "NSW": {"lat_min": -28.8, "lat_max": -42.1, "lon_min": 141.0, "lon_max": 154.0},
        "VIC": {"lat_min": -34.1, "lat_max": -39.2, "lon_min": 141.0, "lon_max": 150.0},
        "QLD": {"lat_min": -10.6, "lat_max": -28.8, "lon_min": 138.0, "lon_max": 154.0},
        "WA": {"lat_min": -13.7, "lat_max": -35.1, "lon_min": 113.0, "lon_max": 129.0},
        "SA": {"lat_min": -26.0, "lat_max": -37.5, "lon_min": 129.0, "lon_max": 141.0},
        "ACT": {"lat_min": -35.1, "lat_max": -35.4, "lon_min": 149.0, "lon_max": 149.2},
        "TAS": {"lat_min": -40.6, "lat_max": -43.6, "lon_min": 144.0, "lon_max": 148.0},
        "NT": {"lat_min": -11.0, "lat_max": -26.0, "lon_min": 129.0, "lon_max": 138.0},
    }

    def get_state(lat, lon):
        for state, bounds in state_lookup.items():
            if (bounds["lat_min"] <= lat <= bounds["lat_max"] and
                bounds["lon_min"] <= lon <= bounds["lon_max"]):
                return state
        return "Unknown"

    if "state" not in df.columns:
        df["state"] = ""

    if "latitude" in df.columns and "longitude" in df.columns:
        df["state"] = df.apply(
            lambda row: get_state(row["latitude"], row["longitude"]),
            axis=1
        )

    return df
