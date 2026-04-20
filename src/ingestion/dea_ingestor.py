"""DEA (Digital Earth Australia) hotspot data ingestion"""

import geopandas as gpd
import pandas as pd
import requests
from datetime import date, timedelta
from pathlib import Path
from typing import Optional
from src.config import DATA_RAW, DEA_WFS_URL, CRS_WGS84


def fetch_dea_hotspots(
    target_date: date = None,
    output_dir: Optional[Path] = None,
    wfs_url: str = DEA_WFS_URL,
) -> gpd.GeoDataFrame:
    """Fetch DEA hotspots for a specific date via WFS.

    DEA Hotspots are updated every 10 minutes and are available via WFS.
    This function fetches hotspots observed on the target date.

    Args:
        target_date: Date to fetch hotspots for (default: yesterday)
        output_dir: Directory to cache GeoJSON (default: data/raw/dea/)
        wfs_url: WFS endpoint URL

    Returns:
        GeoDataFrame with hotspot geometries and attributes
    """
    if target_date is None:
        target_date = date.today() - timedelta(days=1)

    output_dir = output_dir or DATA_RAW / "dea"
    output_dir.mkdir(parents=True, exist_ok=True)

    cache_file = output_dir / f"dea_hotspots_{target_date.isoformat()}.geojson"

    if cache_file.exists():
        try:
            gdf = gpd.read_file(str(cache_file))
            return gdf
        except Exception as e:
            print(f"Failed to load cache {cache_file}: {e}")

    next_date = target_date + timedelta(days=1)

    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeName": "public:hotspots",
        "outputFormat": "application/json",
        "CQL_FILTER": (
            f"datetime>='{target_date.isoformat()}T00:00:00Z' AND "
            f"datetime<'{next_date.isoformat()}T00:00:00Z'"
        ),
    }

    try:
        response = requests.get(wfs_url, params=params, timeout=30)
        response.raise_for_status()

        data = response.json()

        with open(cache_file, "w") as f:
            import json
            json.dump(data, f)

        gdf = gpd.GeoDataFrame.from_features(data["features"])

        if gdf.empty:
            return gdf

        if gdf.crs is None:
            gdf = gdf.set_crs(CRS_WGS84)
        elif gdf.crs != CRS_WGS84:
            gdf = gdf.to_crs(CRS_WGS84)

        gdf = gdf.rename(columns={
            "confidence": "confidence",
            "power": "frp",
            "date_msec": "acq_time",
        })

        return gdf

    except requests.RequestException as e:
        print(f"Failed to fetch DEA hotspots for {target_date}: {e}")
        return gpd.GeoDataFrame()


def load_all_dea_hotspots(
    dates: list[date] = None,
    output_dir: Optional[Path] = None,
) -> gpd.GeoDataFrame:
    """Load all cached DEA hotspot GeoJSON files.

    Args:
        dates: List of dates to load (default: load all in cache directory)
        output_dir: Directory containing cached GeoJSON files

    Returns:
        GeoDataFrame combining all hotspots
    """
    output_dir = output_dir or DATA_RAW / "dea"

    if not output_dir.exists():
        print(f"DEA cache directory not found: {output_dir}")
        return gpd.GeoDataFrame()

    if dates is None:
        geojson_files = sorted(output_dir.glob("dea_hotspots_*.geojson"))
    else:
        geojson_files = [
            output_dir / f"dea_hotspots_{d.isoformat()}.geojson" for d in dates
        ]
        geojson_files = [f for f in geojson_files if f.exists()]

    if not geojson_files:
        print(f"No DEA hotspot files found in {output_dir}")
        return gpd.GeoDataFrame()

    all_gdfs = []

    for filepath in geojson_files:
        try:
            gdf = gpd.read_file(str(filepath))
            all_gdfs.append(gdf)
        except Exception as e:
            print(f"Failed to load {filepath}: {e}")

    if not all_gdfs:
        return gpd.GeoDataFrame()

    combined = gpd.GeoDataFrame(
        pd.concat([gdf for gdf in all_gdfs], ignore_index=True),
        crs=CRS_WGS84,
    )

    return combined
