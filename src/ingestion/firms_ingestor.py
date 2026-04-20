"""NASA FIRMS archive data ingestion"""

import pandas as pd
import requests
from pathlib import Path
from typing import Optional
from tqdm import tqdm
from src.config import (
    FIRMS_MAP_KEY,
    DATA_RAW,
    AUSTRALIA_BBOX,
    STUDY_YEARS,
)


def download_firms_archive(
    year: int, api_key: str = FIRMS_MAP_KEY, output_dir: Optional[Path] = None
) -> list[Path]:
    """Download FIRMS CSV archives for all instruments for a given year.

    Args:
        year: Year to download (e.g., 2020)
        api_key: NASA FIRMS MAP_KEY
        output_dir: Directory to save CSVs (default: data/raw/firms/)

    Returns:
        List of downloaded file paths
    """
    if not api_key:
        raise ValueError("FIRMS_MAP_KEY not set in environment")

    output_dir = output_dir or DATA_RAW / "firms"
    output_dir.mkdir(parents=True, exist_ok=True)

    instruments = [
        ("MODIS_C6_1", "Aqua"),
        ("MODIS_C6_1", "Terra"),
        ("VIIRS_C2", "SNPP"),
        ("VIIRS_C2", "NOAA-20"),
    ]

    downloaded_files = []

    for product, satellite in instruments:
        url = (
            f"https://firms.modaps.eosdis.nasa.gov/country/archive/"
            f"{product}/AUS/{year}/{satellite}_{product}_AUS_{year}.csv"
        )

        filename = f"FIRMS_{satellite}_{product}_{year}.csv"
        filepath = output_dir / filename

        if filepath.exists():
            print(f"File already exists: {filepath}")
            downloaded_files.append(filepath)
            continue

        print(f"Downloading {satellite} {product} {year}...")
        try:
            response = requests.get(url, params={"map_key": api_key}, timeout=30)
            response.raise_for_status()

            with open(filepath, "wb") as f:
                f.write(response.content)

            downloaded_files.append(filepath)
            print(f"Downloaded: {filepath}")
        except requests.RequestException as e:
            print(f"Failed to download {url}: {e}")

    return downloaded_files


def parse_firms_csv(filepath: Path) -> pd.DataFrame:
    """Parse FIRMS CSV file and extract relevant columns.

    Args:
        filepath: Path to FIRMS CSV

    Returns:
        DataFrame with columns: latitude, longitude, brightness, frp, acq_date,
                               acq_time, confidence, instrument, satellite
    """
    df = pd.read_csv(filepath)

    df.rename(columns={
        "latitude": "latitude",
        "longitude": "longitude",
        "brightness": "brightness",
        "frp": "frp",
        "acq_date": "acq_date",
        "acq_time": "acq_time",
        "confidence": "confidence",
        "instrument": "instrument",
        "satellite": "satellite",
    }, inplace=True)

    keep_cols = ["latitude", "longitude", "brightness", "frp", "acq_date",
                 "acq_time", "confidence", "instrument", "satellite"]
    available_cols = [c for c in keep_cols if c in df.columns]
    df = df[available_cols]

    df["acq_date"] = pd.to_datetime(df["acq_date"])
    df["acq_time"] = df.get("acq_time", "").apply(
        lambda x: f"{int(x)//100:02d}:{int(x)%100:02d}" if pd.notna(x) else ""
    )

    df = df.dropna(subset=["latitude", "longitude"])

    return df


def filter_australia_bbox(df: pd.DataFrame) -> pd.DataFrame:
    """Filter hotspots to Australia bounding box.

    Args:
        df: DataFrame with latitude, longitude columns

    Returns:
        Filtered DataFrame
    """
    return df[
        (df["latitude"] >= AUSTRALIA_BBOX["lat_min"])
        & (df["latitude"] <= AUSTRALIA_BBOX["lat_max"])
        & (df["longitude"] >= AUSTRALIA_BBOX["lon_min"])
        & (df["longitude"] <= AUSTRALIA_BBOX["lon_max"])
    ]


def load_all_firms_archives(years: list = STUDY_YEARS, output_dir: Optional[Path] = None) -> pd.DataFrame:
    """Load and combine all FIRMS CSV files for a list of years.

    Args:
        years: List of years to load
        output_dir: Directory containing FIRMS CSVs

    Returns:
        Combined DataFrame with all hotspots
    """
    output_dir = output_dir or DATA_RAW / "firms"
    all_dfs = []

    csv_files = sorted(output_dir.glob("FIRMS_*.csv"))

    for filepath in tqdm(csv_files, desc="Loading FIRMS CSVs"):
        df = parse_firms_csv(filepath)
        df = filter_australia_bbox(df)
        all_dfs.append(df)

    if not all_dfs:
        return pd.DataFrame()

    combined = pd.concat(all_dfs, ignore_index=True)
    combined["year"] = combined["acq_date"].dt.year
    combined["month"] = combined["acq_date"].dt.month
    combined["state"] = ""

    return combined
