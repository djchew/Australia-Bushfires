"""Shared sidebar components and filters"""

import streamlit as st
from datetime import date, timedelta
from src.config import CITIES


def render_sidebar() -> dict:
    """Render sidebar with filters.

    Returns:
        Dict with selected filter values
    """
    st.sidebar.title("🔥 Bushfire Dashboard")
    st.sidebar.markdown("---")

    st.sidebar.subheader("📅 Date Range")
    date_range_option = st.sidebar.radio(
        "Select date range:",
        ("Last 7 days", "Last 30 days", "Last 90 days", "Custom"),
        key="date_range_option",
    )

    if date_range_option == "Custom":
        start_date = st.sidebar.date_input("Start date", value=date.today() - timedelta(days=30))
        end_date = st.sidebar.date_input("End date", value=date.today())
    else:
        end_date = date.today()
        if date_range_option == "Last 7 days":
            start_date = end_date - timedelta(days=7)
        elif date_range_option == "Last 30 days":
            start_date = end_date - timedelta(days=30)
        else:  # Last 90 days
            start_date = end_date - timedelta(days=90)

    st.sidebar.markdown("---")
    st.sidebar.subheader("🗺️ Geographic Filters")

    states = ["All"] + sorted(set(city["state"] for city in CITIES))
    selected_states = st.sidebar.multiselect("Select states:", states, default="All")

    if "All" in selected_states:
        selected_states = states[1:]

    cities_for_state = [c for c in CITIES if c["state"] in selected_states]
    city_names = [c["name"] for c in cities_for_state]
    selected_cities = st.sidebar.multiselect("Select cities:", city_names, default=city_names[:3])

    st.sidebar.markdown("---")
    st.sidebar.subheader("🎨 Map Settings")

    map_tiles = st.sidebar.selectbox(
        "Map tiles:",
        ["OpenStreetMap", "Stamen Toner", "Stamen Terrain"],
        key="map_tiles",
    )

    show_heatmap = st.sidebar.checkbox("Show hotspot heatmap", value=True)
    show_polygons = st.sidebar.checkbox("Show fire polygons", value=True)
    show_cities = st.sidebar.checkbox("Show city air quality", value=True)

    st.sidebar.markdown("---")
    st.sidebar.subheader("ℹ️ About")
    st.sidebar.markdown(
        """
        **Australia Bushfire & Air Quality Dashboard**

        Visualizes Australian bushfire activity (2019-2023)
        and correlation with air quality impacts.

        **Data sources:**
        - NASA FIRMS (satellite hotspots)
        - Geoscience Australia (fire polygons)
        - WAQI (air quality readings)

        **Last updated:** Daily at 06:00 AM AEDT
        """
    )

    return {
        "start_date": start_date,
        "end_date": end_date,
        "selected_states": selected_states,
        "selected_cities": selected_cities,
        "map_tiles": map_tiles,
        "show_heatmap": show_heatmap,
        "show_polygons": show_polygons,
        "show_cities": show_cities,
    }
