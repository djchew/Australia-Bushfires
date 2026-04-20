"""Fire polygon processing and serialization"""

import geopandas as gpd
import pandas as pd
from shapely.geometry import mapping
import base64


def simplify_polygons(
    gdf: gpd.GeoDataFrame,
    tolerance: float = 0.01,
) -> gpd.GeoDataFrame:
    """Simplify polygon geometries for web performance.

    Reduces vertex count while preserving overall shape.

    Args:
        gdf: GeoDataFrame with polygon geometries
        tolerance: Simplification tolerance in map units (degrees for WGS84)

    Returns:
        GeoDataFrame with simplified geometries
    """
    gdf = gdf.copy()
    gdf["geometry"] = gdf.geometry.simplify(tolerance, preserve_topology=True)
    return gdf


def compute_centroid(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Compute centroid of each polygon.

    Args:
        gdf: GeoDataFrame with polygon geometries

    Returns:
        GeoDataFrame with centroid_lat, centroid_lon columns
    """
    gdf = gdf.copy()
    centroids = gdf.geometry.centroid
    gdf["centroid_lat"] = centroids.y
    gdf["centroid_lon"] = centroids.x
    return gdf


def serialize_geometry_wkb(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Serialize geometries to WKB (Well-Known Binary) for Parquet storage.

    WKB is a compact binary format suitable for parquet files.

    Args:
        gdf: GeoDataFrame with geometries

    Returns:
        GeoDataFrame with geometry stored as WKB bytes in 'geometry_wkb' column
    """
    gdf = gdf.copy()

    if "geometry" not in gdf.columns:
        return gdf

    try:
        from shapely import wkb
        gdf["geometry_wkb"] = gdf.geometry.apply(lambda geom: geom.wkb if geom else None)
        gdf = gdf.drop(columns=["geometry"])
        gdf = gdf.rename(columns={"geometry_wkb": "geometry"})
    except ImportError:
        gdf["geometry"] = gdf.geometry.apply(lambda geom: geom.wkb if geom else None)

    return gdf


def deserialize_geometry_wkb(df: pd.DataFrame) -> gpd.GeoDataFrame:
    """Deserialize geometries from WKB bytes back to Shapely geometries.

    Args:
        df: DataFrame with geometry column containing WKB bytes

    Returns:
        GeoDataFrame with Shapely geometries
    """
    if "geometry" not in df.columns:
        return gpd.GeoDataFrame(df)

    try:
        from shapely import wkb
        geometries = [
            wkb.loads(geom_bytes) if isinstance(geom_bytes, bytes) else None
            for geom_bytes in df["geometry"]
        ]
    except ImportError:
        from shapely.wkb import loads as wkb_loads
        geometries = [
            wkb_loads(geom_bytes) if isinstance(geom_bytes, bytes) else None
            for geom_bytes in df["geometry"]
        ]

    return gpd.GeoDataFrame(df, geometry=geometries, crs="EPSG:4326")


def filter_large_fires(
    gdf: gpd.GeoDataFrame,
    min_area_ha: float = 100,
) -> gpd.GeoDataFrame:
    """Filter to fires above a minimum area threshold.

    Args:
        gdf: GeoDataFrame with area_ha column
        min_area_ha: Minimum area in hectares

    Returns:
        Filtered GeoDataFrame
    """
    gdf = gdf.copy()

    if "area_ha" not in gdf.columns:
        return gdf

    return gdf[gdf["area_ha"] >= min_area_ha]


def convert_geometry_to_geojson_string(gdf: gpd.GeoDataFrame) -> pd.DataFrame:
    """Convert geometries to GeoJSON strings for API serialization.

    Args:
        gdf: GeoDataFrame

    Returns:
        DataFrame with geometry as GeoJSON string
    """
    df = gdf.copy()

    if "geometry" in df.columns:
        df["geometry_geojson"] = df.geometry.apply(
            lambda geom: mapping(geom) if geom else None
        )

    return df
