"""Air quality data processing"""

import pandas as pd
import numpy as np
from src.config import AQI_BREAKPOINTS, AQI_CATEGORIES


def normalize_pm25(
    df: pd.DataFrame,
    pm25_col: str = "pm25",
    min_val: float = 0,
    max_val: float = 500,
) -> pd.DataFrame:
    """Normalize and clip PM2.5 values.

    Args:
        df: DataFrame with PM2.5 column
        pm25_col: Name of PM2.5 column
        min_val: Minimum value to clip to
        max_val: Maximum value to clip to

    Returns:
        DataFrame with normalized PM2.5
    """
    df = df.copy()

    if pm25_col not in df.columns:
        return df

    df[pm25_col] = df[pm25_col].clip(lower=min_val, upper=max_val)

    return df


def compute_rolling_averages(
    df: pd.DataFrame,
    pm25_col: str = "pm25",
    windows: list = [7, 30],
    date_col: str = "date",
) -> pd.DataFrame:
    """Compute rolling averages for PM2.5.

    Args:
        df: DataFrame with PM2.5 and date columns
        pm25_col: Name of PM2.5 column
        windows: List of window sizes (in days)
        date_col: Name of date column

    Returns:
        DataFrame with rolling average columns added
    """
    df = df.copy()

    if pm25_col not in df.columns:
        return df

    if date_col in df.columns:
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col)

    for window in windows:
        col_name = f"{pm25_col}_{window}d_avg"
        df[col_name] = df[pm25_col].rolling(window=window, center=False).mean()

    return df


def categorize_aqi(pm25_value: float) -> str:
    """Categorize PM2.5 value into AQI category.

    Uses EPA breakpoints:
    0-12: Good
    12-35.4: Moderate
    35.4-55.4: Unhealthy for Sensitive Groups
    55.4-150.4: Unhealthy
    150.4-250.4: Very Unhealthy
    >250.4: Hazardous

    Args:
        pm25_value: PM2.5 value in µg/m³

    Returns:
        AQI category string
    """
    if pd.isna(pm25_value):
        return "Unknown"

    for i, breakpoint in enumerate(AQI_BREAKPOINTS):
        if pm25_value < breakpoint:
            return AQI_CATEGORIES[i]

    return AQI_CATEGORIES[-1]


def add_aqi_category(
    df: pd.DataFrame,
    pm25_col: str = "pm25",
) -> pd.DataFrame:
    """Add AQI category column based on PM2.5 values.

    Args:
        df: DataFrame with PM2.5 column
        pm25_col: Name of PM2.5 column

    Returns:
        DataFrame with aqi_category column added
    """
    df = df.copy()

    if pm25_col not in df.columns:
        df["aqi_category"] = "Unknown"
        return df

    df["aqi_category"] = df[pm25_col].apply(categorize_aqi)

    return df


def gap_fill(
    df: pd.DataFrame,
    pm25_col: str = "pm25",
    date_col: str = "date",
    city_col: str = "city_id",
    max_gap_days: int = 3,
) -> pd.DataFrame:
    """Fill missing values using linear interpolation (within max_gap_days).

    Args:
        df: DataFrame with date and PM2.5 columns
        pm25_col: Name of PM2.5 column
        date_col: Name of date column
        city_col: Name of city/location column (for per-city interpolation)
        max_gap_days: Maximum gap to interpolate across (days)

    Returns:
        DataFrame with gaps filled
    """
    df = df.copy()

    if pm25_col not in df.columns:
        return df

    if date_col in df.columns:
        df[date_col] = pd.to_datetime(df[date_col])

    if city_col in df.columns:
        interpolated_dfs = []
        for city in df[city_col].unique():
            city_df = df[df[city_col] == city].copy()
            city_df = city_df.sort_values(date_col)

            if date_col in city_df.columns:
                city_df[pm25_col] = city_df[pm25_col].interpolate(
                    method="linear",
                    limit=max_gap_days,
                    limit_direction="both",
                )

            interpolated_dfs.append(city_df)

        df = pd.concat(interpolated_dfs, ignore_index=True)
    else:
        if date_col in df.columns:
            df = df.sort_values(date_col)

        df[pm25_col] = df[pm25_col].interpolate(
            method="linear",
            limit=max_gap_days,
            limit_direction="both",
        )

    return df.reset_index(drop=True)


def remove_outliers(
    df: pd.DataFrame,
    pm25_col: str = "pm25",
    threshold_std: float = 3,
) -> pd.DataFrame:
    """Remove PM2.5 outliers beyond threshold standard deviations from mean.

    Args:
        df: DataFrame with PM2.5 column
        pm25_col: Name of PM2.5 column
        threshold_std: Number of standard deviations for outlier threshold

    Returns:
        DataFrame with outliers removed (or marked as NaN)
    """
    df = df.copy()

    if pm25_col not in df.columns:
        return df

    mean = df[pm25_col].mean()
    std = df[pm25_col].std()

    outlier_threshold = mean + (threshold_std * std)

    df.loc[df[pm25_col] > outlier_threshold, pm25_col] = np.nan

    return df
