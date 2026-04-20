"""WAQI air quality data ingestion"""

import pandas as pd
import requests
from pathlib import Path
from datetime import date
from typing import Optional
from src.config import DATA_RAW, WAQI_TOKEN


def fetch_city_latest(city: str, token: str = WAQI_TOKEN) -> dict:
    """Fetch latest air quality data for a city.

    Args:
        city: City name (e.g., 'sydney')
        token: WAQI API token

    Returns:
        Dictionary with city air quality data or empty dict on failure
    """
    if not token:
        raise ValueError("WAQI_TOKEN not set in environment")

    url = f"https://api.waqi.info/feed/{city}/"
    params = {"token": token}

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data.get("status") == "ok":
            return data.get("data", {})
        else:
            print(f"WAQI API error for {city}: {data.get('data', 'Unknown')}")
            return {}
    except requests.RequestException as e:
        print(f"Failed to fetch WAQI data for {city}: {e}")
        return {}


def parse_waqi_csv(filepath: Path, city_id: str) -> pd.DataFrame:
    """Parse WAQI CSV file (manually downloaded from aqicn.org/historical).

    Args:
        filepath: Path to WAQI CSV
        city_id: City identifier (e.g., 'sydney')

    Returns:
        DataFrame with columns: date, city_id, city_name, pm25, aqi_category
    """
    df = pd.read_csv(filepath)

    if "Date" in df.columns:
        df.rename(columns={"Date": "date"}, inplace=True)
    if "PM2.5" in df.columns:
        df.rename(columns={"PM2.5": "pm25"}, inplace=True)
    elif "PM25" in df.columns:
        df.rename(columns={"PM25": "pm25"}, inplace=True)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])

    if "pm25" in df.columns:
        df["pm25"] = pd.to_numeric(df["pm25"], errors="coerce")
    else:
        df["pm25"] = None

    df["city_id"] = city_id
    df["city_name"] = city_id.capitalize()

    keep_cols = ["date", "city_id", "city_name", "pm25"]
    return df[[c for c in keep_cols if c in df.columns]]


def load_all_waqi_csvs(waqi_dir: Path = None) -> pd.DataFrame:
    """Load all WAQI CSV files from a directory.

    Args:
        waqi_dir: Directory containing WAQI CSVs (default: data/raw/waqi/)

    Returns:
        Combined DataFrame with all air quality data
    """
    waqi_dir = waqi_dir or DATA_RAW / "waqi"

    if not waqi_dir.exists():
        print(f"WAQI directory not found: {waqi_dir}")
        return pd.DataFrame()

    csv_files = list(waqi_dir.glob("*.csv"))

    if not csv_files:
        print(f"No CSV files found in {waqi_dir}")
        return pd.DataFrame()

    all_dfs = []

    for filepath in csv_files:
        city_id = filepath.stem.lower()
        try:
            df = parse_waqi_csv(filepath, city_id)
            all_dfs.append(df)
        except Exception as e:
            print(f"Failed to parse {filepath}: {e}")

    if not all_dfs:
        return pd.DataFrame()

    combined = pd.concat(all_dfs, ignore_index=True)
    combined = combined.drop_duplicates(subset=["date", "city_id"])

    return combined.sort_values(["city_id", "date"]).reset_index(drop=True)


def fetch_today_waqi(cities: list, token: str = WAQI_TOKEN) -> pd.DataFrame:
    """Fetch today's air quality data for multiple cities.

    Args:
        cities: List of city dicts with 'id' and 'name' keys
        token: WAQI API token

    Returns:
        DataFrame with today's air quality for each city
    """
    rows = []

    for city in cities:
        city_id = city.get("id") or city.get("waqi_station")
        city_name = city.get("name", city_id)

        data = fetch_city_latest(city_id, token)

        if data:
            pm25 = None
            if "iaqi" in data and "pm25" in data["iaqi"]:
                pm25 = data["iaqi"]["pm25"].get("v")

            rows.append({
                "date": pd.Timestamp.today().normalize(),
                "city_id": city_id,
                "city_name": city_name,
                "pm25": pm25,
            })

    return pd.DataFrame(rows) if rows else pd.DataFrame()
