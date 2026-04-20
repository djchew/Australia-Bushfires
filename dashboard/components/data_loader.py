"""Cached data loading functions for Streamlit dashboard"""

import streamlit as st
import pandas as pd
import geopandas as gpd
from datetime import date
from pathlib import Path
from src.config import DATA_PROCESSED, CITIES
from src.processing import polygon_processor


@st.cache_data(ttl=3600)
def load_hotspots(start_date: date, end_date: date, states: list = None) -> pd.DataFrame:
    """Load and filter hotspot data.

    Args:
        start_date: Start date
        end_date: End date
        states: Optional list of states to filter

    Returns:
        Filtered hotspots DataFrame
    """
    hotspots_path = DATA_PROCESSED / "hotspots.parquet"

    if not hotspots_path.exists():
        return pd.DataFrame()

    df = pd.read_parquet(hotspots_path)

    if df.empty:
        return df

    df["acq_date"] = pd.to_datetime(df["acq_date"])

    df = df[(df["acq_date"].dt.date >= start_date) & (df["acq_date"].dt.date <= end_date)]

    if states:
        df = df[df["state"].isin(states)]

    return df


@st.cache_data(ttl=3600)
def load_fire_polygons(start_date: date, end_date: date) -> gpd.GeoDataFrame:
    """Load fire polygon data.

    Args:
        start_date: Start date
        end_date: End date

    Returns:
        Fire polygons GeoDataFrame
    """
    polygons_path = DATA_PROCESSED / "fire_polygons.parquet"

    if not polygons_path.exists():
        return gpd.GeoDataFrame()

    df = pd.read_parquet(polygons_path)

    if df.empty:
        return gpd.GeoDataFrame()

    gdf = polygon_processor.deserialize_geometry_wkb(df)

    gdf["start_date"] = pd.to_datetime(gdf["start_date"])

    gdf = gdf[
        (gdf["start_date"].dt.date >= start_date) & (gdf["start_date"].dt.date <= end_date)
    ]

    return gdf


@st.cache_data(ttl=3600)
def load_air_quality(start_date: date, end_date: date, cities: list = None) -> pd.DataFrame:
    """Load air quality data.

    Args:
        start_date: Start date
        end_date: End date
        cities: Optional list of city names to filter

    Returns:
        Air quality DataFrame
    """
    aq_path = DATA_PROCESSED / "air_quality.parquet"

    if not aq_path.exists():
        return pd.DataFrame()

    df = pd.read_parquet(aq_path)

    if df.empty:
        return df

    df["date"] = pd.to_datetime(df["date"])

    df = df[(df["date"].dt.date >= start_date) & (df["date"].dt.date <= end_date)]

    if cities:
        df = df[df["city_name"].isin(cities)]

    return df


@st.cache_data(ttl=3600)
def load_risk_scores(start_date: date, end_date: date, states: list = None) -> pd.DataFrame:
    """Load risk scores.

    Args:
        start_date: Start date
        end_date: End date
        states: Optional list of states to filter

    Returns:
        Risk scores DataFrame
    """
    risk_path = DATA_PROCESSED / "risk_scores.parquet"

    if not risk_path.exists():
        return pd.DataFrame()

    df = pd.read_parquet(risk_path)

    if df.empty:
        return df

    df["date"] = pd.to_datetime(df["date"])

    df = df[(df["date"].dt.date >= start_date) & (df["date"].dt.date <= end_date)]

    if states:
        df = df[df["state"].isin(states)]

    return df


@st.cache_data(ttl=3600)
def get_city_data_with_coordinates() -> pd.DataFrame:
    """Get city registry with coordinates.

    Returns:
        DataFrame with city information
    """
    city_data = pd.DataFrame(CITIES)
    return city_data.rename(columns={
        "lat": "city_lat",
        "lon": "city_lon",
    })
