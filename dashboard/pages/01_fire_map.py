"""Fire map page with hotspots and air quality overlay"""

import streamlit as st
import pandas as pd
from streamlit_folium import st_folium
from dashboard.components.sidebar import render_sidebar
from dashboard.components.data_loader import load_hotspots, load_fire_polygons, load_air_quality, get_city_data_with_coordinates
from src.visualization.map_builder import build_complete_map


st.set_page_config(page_title="Fire Map", page_icon="🔥", layout="wide")

filters = render_sidebar()

st.title("🔥 Interactive Fire & Air Quality Map")

st.markdown("""
This map shows active bushfire hotspots (satellite observations) overlaid with
air quality readings from major cities. Colors indicate fire severity and PM2.5 levels.
""")

with st.spinner("Loading data..."):
    hotspots = load_hotspots(filters["start_date"], filters["end_date"], filters["selected_states"])
    polygons = load_fire_polygons(filters["start_date"], filters["end_date"])
    aq_data = load_air_quality(filters["start_date"], filters["end_date"], filters["selected_cities"])
    cities_df = get_city_data_with_coordinates()

    cities_with_aq = cities_df[cities_df["name"].isin(filters["selected_cities"])].copy()

    if not aq_data.empty:
        latest_aq = aq_data.groupby("city_name").tail(1)
        cities_with_aq = cities_with_aq.merge(latest_aq[["city_name", "pm25"]], left_on="name", right_on="city_name", how="left")
    else:
        cities_with_aq["pm25"] = 0

    map_obj = build_complete_map(
        hotspots_df=hotspots,
        polygons_gdf=polygons,
        cities_aq_df=cities_with_aq,
        show_heatmap=filters["show_heatmap"],
        show_polygons=filters["show_polygons"],
        show_cities=filters["show_cities"],
    )

st.subheader("Map Legend")
col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("""
    **🟡 Hotspots (Fire Severity)**
    - Yellow: Low
    - Orange: Moderate
    - Red: High
    - Dark Red: Extreme
    """)

with col2:
    st.markdown("""
    **🟢 City Air Quality**
    - Green: Good (PM2.5 < 12)
    - Yellow: Moderate (12-35)
    - Orange: USG (35-55)
    - Red: Unhealthy (55-150)
    """)

with col3:
    st.markdown("""
    **📊 Layers**
    - Heat Map: Fire density
    - Polygons: Confirmed burn areas
    - Cities: Air quality markers
    """)

st.subheader("Map")
st_folium(map_obj, width=1400, height=600)

st.divider()

st.subheader("📊 Quick Stats")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Active Hotspots",
        len(hotspots) if not hotspots.empty else 0,
    )

with col2:
    if not hotspots.empty and "frp" in hotspots.columns:
        total_frp = hotspots["frp"].sum()
        st.metric("Total FRP (MW)", f"{total_frp:.0f}")
    else:
        st.metric("Total FRP (MW)", "0")

with col3:
    if not aq_data.empty and "pm25" in aq_data.columns:
        max_pm25 = aq_data["pm25"].max()
        st.metric("Max PM2.5", f"{max_pm25:.1f} µg/m³")
    else:
        st.metric("Max PM2.5", "N/A")

with col4:
    st.metric(
        "Fire Polygons",
        len(polygons) if not polygons.empty else 0,
    )

if not hotspots.empty:
    st.subheader("Recent Hotspots Table")
    display_cols = [c for c in ["acq_date", "latitude", "longitude", "frp", "brightness", "state"] if c in hotspots.columns]
    hotspots_sorted = hotspots.sort_values("acq_date", ascending=False).head(20)
    st.dataframe(hotspots_sorted[display_cols], use_container_width=True)
