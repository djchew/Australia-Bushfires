"""Geoscience Australia bushfire data ingestion"""

import geopandas as gpd
import pandas as pd
import fiona
from pathlib import Path
from typing import Optional
from src.config import (
    DATA_RAW,
    CRS_WGS84,
    CRS_GDA2020,
    FIRE_SEVERITY_AREA_HA,
)


def list_gdb_layers(gdb_path: Path) -> list[str]:
    """List all layers in a GeoDatabase file.

    Args:
        gdb_path: Path to .gdb file

    Returns:
        List of layer names
    """
    try:
        return fiona.listlayers(str(gdb_path))
    except Exception as e:
        raise RuntimeError(f"Failed to list layers in {gdb_path}: {e}")


def load_fire_polygons(
    gdb_path: Path,
    year_min: int = 2019,
    year_max: int = 2023,
    output_gdf: Optional[gpd.GeoDataFrame] = None,
) -> gpd.GeoDataFrame:
    """Load bushfire polygon data from GA GeoDatabase.

    Args:
        gdb_path: Path to Historical_Bushfire_Boundaries_v3.gdb
        year_min: Minimum year to include
        year_max: Maximum year to include
        output_gdf: Optional pre-loaded GeoDataFrame to append to

    Returns:
        GeoDataFrame with columns: fire_id, start_date, end_date, state, area_ha,
                                   geometry, severity_class (in WGS84)
    """
    if not gdb_path.exists():
        raise FileNotFoundError(f"GeoDatabase not found: {gdb_path}")

    try:
        layer_name = "Bushfire_Boundaries"
        gdf = gpd.read_file(str(gdb_path), layer=layer_name)
    except Exception as e:
        raise RuntimeError(f"Failed to load layer {layer_name} from {gdb_path}: {e}")

    if gdf.empty:
        raise ValueError(f"Layer {layer_name} is empty")

    gdf_list = [gdf]
    if output_gdf is not None and not output_gdf.empty:
        gdf_list.append(output_gdf)

    gdf = pd.concat(gdf_list, ignore_index=True) if len(gdf_list) > 1 else gdf

    gdf = gdf.drop_duplicates(subset=["geometry"])

    if "StartDate" in gdf.columns:
        gdf.rename(columns={"StartDate": "start_date"}, inplace=True)
    if "EndDate" in gdf.columns:
        gdf.rename(columns={"EndDate": "end_date"}, inplace=True)

    if "start_date" in gdf.columns:
        gdf["start_date"] = pd.to_datetime(gdf["start_date"], errors="coerce")

    if "end_date" in gdf.columns:
        gdf["end_date"] = pd.to_datetime(gdf["end_date"], errors="coerce")
    else:
        gdf["end_date"] = gdf.get("start_date", pd.NaT)

    if "start_date" in gdf.columns:
        gdf["year"] = gdf["start_date"].dt.year
        gdf = gdf[(gdf["year"] >= year_min) & (gdf["year"] <= year_max)]

    if gdf.empty:
        raise ValueError(f"No fire data found for years {year_min}-{year_max}")

    if gdf.crs is None:
        gdf = gdf.set_crs(CRS_GDA2020)

    if gdf.crs != CRS_WGS84:
        gdf = gdf.to_crs(CRS_WGS84)

    gdf = compute_fire_metrics(gdf)
    gdf = compute_severity_class(gdf)

    return gdf[["start_date", "end_date", "state", "area_ha", "severity_class", "geometry"]]


def compute_fire_metrics(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Compute area and other metrics for fire polygons.

    Args:
        gdf: GeoDataFrame with fire polygons (must be in projected CRS)

    Returns:
        GeoDataFrame with added columns: area_ha, perimeter_km
    """
    gdf = gdf.copy()

    if gdf.crs is None or gdf.crs.to_string().startswith("EPSG:4"):
        gdf_projected = gdf.to_crs("EPSG:3577")
    else:
        gdf_projected = gdf

    gdf_projected["area_m2"] = gdf_projected.geometry.area
    gdf_projected["area_ha"] = gdf_projected["area_m2"] / 10000
    gdf_projected["perimeter_m"] = gdf_projected.geometry.length
    gdf_projected["perimeter_km"] = gdf_projected["perimeter_m"] / 1000

    if gdf.crs and gdf.crs.to_string().startswith("EPSG:4"):
        gdf["area_ha"] = gdf_projected["area_ha"].values
        gdf["perimeter_km"] = gdf_projected["perimeter_km"].values
    else:
        gdf["area_ha"] = gdf_projected["area_ha"].values
        gdf["perimeter_km"] = gdf_projected["perimeter_km"].values

    return gdf.drop(columns=["area_m2", "perimeter_m"], errors="ignore")


def compute_severity_class(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Classify fire severity by area.

    Args:
        gdf: GeoDataFrame with area_ha column

    Returns:
        GeoDataFrame with added column: severity_class
    """
    gdf = gdf.copy()

    if "area_ha" not in gdf.columns:
        gdf = compute_fire_metrics(gdf)

    def classify(area):
        for severity, (min_ha, max_ha) in FIRE_SEVERITY_AREA_HA.items():
            if min_ha <= area < max_ha:
                return severity
        return "extreme"

    gdf["severity_class"] = gdf["area_ha"].apply(classify)

    return gdf


def simplify_polygons(
    gdf: gpd.GeoDataFrame, tolerance: float = 0.01
) -> gpd.GeoDataFrame:
    """Simplify polygon geometries for web performance.

    Args:
        gdf: GeoDataFrame with polygon geometries
        tolerance: Simplification tolerance in map units (degrees for WGS84)

    Returns:
        GeoDataFrame with simplified geometries
    """
    gdf = gdf.copy()
    gdf["geometry"] = gdf.geometry.simplify(tolerance)
    return gdf
