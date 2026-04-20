"""Folium map builder for bushfires and air quality"""

import folium
import geopandas as gpd
import pandas as pd
from folium import plugins
from src.config import CRS_WGS84


def build_base_map(
    center: tuple = (-25.5, 133.5),
    zoom_start: int = 5,
    tiles: str = "OpenStreetMap",
) -> folium.Map:
    """Build base Folium map centered on Australia.

    Args:
        center: Tuple of (lat, lon) for map center
        zoom_start: Initial zoom level
        tiles: Tile provider (OpenStreetMap, Stamen Toner, etc.)

    Returns:
        Folium Map object
    """
    m = folium.Map(
        location=center,
        zoom_start=zoom_start,
        tiles=tiles,
    )

    return m


def add_hotspot_layer(
    m: folium.Map,
    hotspots_df: pd.DataFrame,
    color_by: str = "frp_pct",
    radius_range: tuple = (3, 8),
) -> folium.Map:
    """Add hotspot markers colored by severity.

    Args:
        m: Folium Map object
        hotspots_df: DataFrame with latitude, longitude, and color_by column
        color_by: Column to use for color scaling (default: frp_pct)
        radius_range: Tuple of (min_radius, max_radius) for marker sizes

    Returns:
        Map with hotspot layer added
    """
    if hotspots_df.empty:
        return m

    if "latitude" not in hotspots_df.columns or "longitude" not in hotspots_df.columns:
        return m

    if color_by not in hotspots_df.columns:
        color_by = "frp_pct" if "frp_pct" in hotspots_df.columns else None

    for idx, row in hotspots_df.iterrows():
        lat = row["latitude"]
        lon = row["longitude"]

        if color_by and color_by in row:
            pct = row[color_by]
            if 0 <= pct < 33:
                color = "yellow"
            elif 33 <= pct < 66:
                color = "orange"
            elif 66 <= pct < 90:
                color = "red"
            else:
                color = "darkred"

            radius = radius_range[0] + (pct / 100) * (radius_range[1] - radius_range[0])
        else:
            color = "orange"
            radius = (radius_range[0] + radius_range[1]) / 2

        popup_text = f"Lat: {lat:.3f}, Lon: {lon:.3f}"
        if "acq_date" in row:
            popup_text += f"<br>Date: {row['acq_date']}"
        if "frp" in row:
            popup_text += f"<br>FRP: {row.get('frp', 'N/A'):.1f}"

        folium.CircleMarker(
            location=[lat, lon],
            radius=radius,
            popup=popup_text,
            color=color,
            fill=True,
            fillColor=color,
            fillOpacity=0.7,
            weight=1,
        ).add_to(m)

    return m


def add_heatmap_layer(
    m: folium.Map,
    hotspots_df: pd.DataFrame,
    name: str = "Heat Map",
) -> folium.Map:
    """Add heatmap layer showing fire density.

    Args:
        m: Folium Map object
        hotspots_df: DataFrame with latitude, longitude columns
        name: Name for the layer

    Returns:
        Map with heatmap layer added
    """
    if hotspots_df.empty or "latitude" not in hotspots_df.columns:
        return m

    heat_data = hotspots_df[["latitude", "longitude"]].values.tolist()

    plugins.HeatMap(
        heat_data,
        name=name,
        min_opacity=0.2,
        radius=15,
        blur=25,
        max_zoom=1,
    ).add_to(m)

    return m


def add_fire_polygon_layer(
    m: folium.Map,
    polygons_gdf: gpd.GeoDataFrame,
    name: str = "Fire Polygons",
) -> folium.Map:
    """Add fire polygon layer colored by severity.

    Args:
        m: Folium Map object
        polygons_gdf: GeoDataFrame with polygon geometries and severity_class
        name: Name for the layer

    Returns:
        Map with polygon layer added
    """
    if polygons_gdf.empty or polygons_gdf.crs != CRS_WGS84:
        return m

    severity_colors = {
        "low": "yellow",
        "moderate": "orange",
        "high": "red",
        "extreme": "darkred",
    }

    for idx, row in polygons_gdf.iterrows():
        severity = row.get("severity_class", "moderate").lower()
        color = severity_colors.get(severity, "orange")

        folium.GeoJson(
            data=row.geometry.__geo_interface__,
            style_function=lambda x, c=color: {
                "color": c,
                "weight": 1,
                "opacity": 0.6,
                "fillColor": c,
                "fillOpacity": 0.3,
            },
            popup=f"{severity.capitalize()}: {row.get('area_ha', 'N/A')} ha",
            name=name,
        ).add_to(m)

    return m


def add_city_pm25_layer(
    m: folium.Map,
    cities_aq_df: pd.DataFrame,
    name: str = "City Air Quality",
) -> folium.Map:
    """Add city air quality markers.

    Args:
        m: Folium Map object
        cities_aq_df: DataFrame with city_lat, city_lon, pm25, city_name columns
        name: Name for the layer

    Returns:
        Map with city AQ layer added
    """
    if cities_aq_df.empty:
        return m

    for idx, row in cities_aq_df.iterrows():
        if "city_lat" not in row or "city_lon" not in row:
            continue

        lat = row["city_lat"]
        lon = row["city_lon"]
        pm25 = row.get("pm25", 0)
        city_name = row.get("city_name", "Unknown")

        if pm25 <= 12:
            color = "green"
            aqi = "Good"
        elif pm25 <= 35:
            color = "yellow"
            aqi = "Moderate"
        elif pm25 <= 55:
            color = "orange"
            aqi = "USG"
        elif pm25 <= 150:
            color = "red"
            aqi = "Unhealthy"
        else:
            color = "darkred"
            aqi = "Very Unhealthy"

        radius = min(5 + (pm25 / 100) * 10, 15)

        popup_text = f"<b>{city_name}</b><br>PM2.5: {pm25:.1f} µg/m³<br>Category: {aqi}"

        folium.CircleMarker(
            location=[lat, lon],
            radius=radius,
            popup=popup_text,
            color=color,
            fill=True,
            fillColor=color,
            fillOpacity=0.7,
            weight=2,
        ).add_to(m)

    return m


def add_layer_control(m: folium.Map) -> folium.Map:
    """Add layer control widget to map.

    Args:
        m: Folium Map object

    Returns:
        Map with layer control added
    """
    folium.LayerControl().add_to(m)
    return m


def build_complete_map(
    hotspots_df: pd.DataFrame = None,
    polygons_gdf: gpd.GeoDataFrame = None,
    cities_aq_df: pd.DataFrame = None,
    show_heatmap: bool = True,
    show_polygons: bool = True,
    show_cities: bool = True,
) -> folium.Map:
    """Build complete map with all layers.

    Args:
        hotspots_df: Hotspot data
        polygons_gdf: Fire polygon data
        cities_aq_df: City air quality data
        show_heatmap: Whether to show heatmap layer
        show_polygons: Whether to show fire polygons
        show_cities: Whether to show city AQ markers

    Returns:
        Complete Folium map
    """
    m = build_base_map()

    if hotspots_df is not None and not hotspots_df.empty:
        m = add_hotspot_layer(m, hotspots_df)

        if show_heatmap:
            m = add_heatmap_layer(m, hotspots_df)

    if show_polygons and polygons_gdf is not None and not polygons_gdf.empty:
        m = add_fire_polygon_layer(m, polygons_gdf)

    if show_cities and cities_aq_df is not None and not cities_aq_df.empty:
        m = add_city_pm25_layer(m, cities_aq_df)

    m = add_layer_control(m)

    return m
