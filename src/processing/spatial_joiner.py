"""Spatial operations joining fires to cities"""

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point
from src.config import PROXIMITY_RADIUS_KM, CRS_WGS84, CRS_AUSTRALIA_ALBERS


def build_city_buffers(
    cities: list,
    radius_km: float = PROXIMITY_RADIUS_KM,
) -> gpd.GeoDataFrame:
    """Build circular buffer zones around cities in projected CRS.

    Performs all operations in Australian Albers Equal Area (EPSG:3577)
    for accurate distance calculations, then returns in WGS84.

    Args:
        cities: List of city dicts with 'lat', 'lon', 'id', 'name' keys
        radius_km: Buffer radius in kilometers

    Returns:
        GeoDataFrame with city buffers in WGS84
    """
    rows = []

    for city in cities:
        lat = city.get("lat")
        lon = city.get("lon")
        city_id = city.get("id") or city.get("name")
        city_name = city.get("name", city_id)

        if lat is None or lon is None:
            continue

        point_wgs84 = Point(lon, lat)
        rows.append({
            "city_id": city_id,
            "city_name": city_name,
            "geometry": point_wgs84,
        })

    if not rows:
        return gpd.GeoDataFrame(columns=["city_id", "city_name", "geometry"], crs=CRS_WGS84)

    gdf = gpd.GeoDataFrame(rows, crs=CRS_WGS84)

    gdf = gdf.to_crs(CRS_AUSTRALIA_ALBERS)
    gdf["geometry"] = gdf.geometry.buffer(radius_km * 1000)
    gdf = gdf.to_crs(CRS_WGS84)

    return gdf


def join_hotspots_to_cities(
    hotspots_gdf: gpd.GeoDataFrame,
    city_buffers_gdf: gpd.GeoDataFrame,
) -> pd.DataFrame:
    """Join hotspots to cities using spatial intersection.

    Args:
        hotspots_gdf: GeoDataFrame with hotspot point geometries
        city_buffers_gdf: GeoDataFrame with city buffer zones

    Returns:
        DataFrame with hotspot records augmented with city information
    """
    if hotspots_gdf.empty or city_buffers_gdf.empty:
        return pd.DataFrame()

    if hotspots_gdf.crs != CRS_WGS84:
        hotspots_gdf = hotspots_gdf.to_crs(CRS_WGS84)

    if city_buffers_gdf.crs != CRS_WGS84:
        city_buffers_gdf = city_buffers_gdf.to_crs(CRS_WGS84)

    joined = gpd.sjoin(
        hotspots_gdf,
        city_buffers_gdf[["geometry", "city_id", "city_name"]],
        how="left",
        predicate="within",
    )

    return joined


def compute_nearest_city_distance(
    hotspots_df: pd.DataFrame,
    cities: list,
) -> pd.DataFrame:
    """Compute distance from each hotspot to nearest city.

    Args:
        hotspots_df: DataFrame with latitude, longitude columns
        cities: List of city dicts with 'lat', 'lon', 'id', 'name' keys

    Returns:
        DataFrame with added columns: nearest_city, nearest_city_id, distance_km
    """
    df = hotspots_df.copy()

    if "latitude" not in df.columns or "longitude" not in df.columns:
        df["nearest_city"] = None
        df["nearest_city_id"] = None
        df["distance_km"] = None
        return df

    hotspot_points = gpd.GeoSeries(
        [Point(lon, lat) for lat, lon in zip(df["latitude"], df["longitude"])],
        crs=CRS_WGS84,
    ).to_crs(CRS_AUSTRALIA_ALBERS)

    city_points = gpd.GeoSeries(
        [Point(city["lon"], city["lat"]) for city in cities],
        crs=CRS_WGS84,
    ).to_crs(CRS_AUSTRALIA_ALBERS)

    def get_nearest_city(hotspot_point):
        distances = city_points.distance(hotspot_point)
        nearest_idx = distances.idxmin()
        nearest_city = cities[nearest_idx]

        return (
            nearest_city.get("name", nearest_city.get("id")),
            nearest_city.get("id"),
            distances[nearest_idx] / 1000,
        )

    results = hotspot_points.apply(get_nearest_city)

    df["nearest_city"] = results.apply(lambda x: x[0])
    df["nearest_city_id"] = results.apply(lambda x: x[1])
    df["distance_km"] = results.apply(lambda x: x[2])

    return df


def filter_hotspots_near_cities(
    hotspots_df: pd.DataFrame,
    distance_threshold_km: float = PROXIMITY_RADIUS_KM,
) -> pd.DataFrame:
    """Filter hotspots to only those within distance_threshold of a city.

    Args:
        hotspots_df: DataFrame with distance_km column
        distance_threshold_km: Maximum distance in kilometers

    Returns:
        Filtered DataFrame
    """
    df = hotspots_df.copy()

    if "distance_km" not in df.columns:
        return df

    return df[df["distance_km"] <= distance_threshold_km]
