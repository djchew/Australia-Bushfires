"""Seasonal patterns and correlation analysis page"""

import streamlit as st
import pandas as pd
from dashboard.components.sidebar import render_sidebar
from dashboard.components.data_loader import load_hotspots, load_air_quality
from src.processing.hotspot_processor import aggregate_by_state_day
from src.visualization.charts import seasonal_heatmap, fire_aq_correlation_scatter


st.set_page_config(page_title="Seasonal Patterns", page_icon="📊", layout="wide")

filters = render_sidebar()

st.title("📊 Seasonal Patterns & Correlations")

st.markdown("""
Analyze seasonal trends in bushfire activity and air quality, and explore
the correlation between fire intensity and air pollution.
""")

with st.spinner("Loading data..."):
    hotspots = load_hotspots(filters["start_date"], filters["end_date"], filters["selected_states"])
    aq_data = load_air_quality(filters["start_date"], filters["end_date"], filters["selected_cities"])

if hotspots.empty:
    st.warning("No fire data available for the selected date range.")
else:
    st.subheader("Fire Activity Seasonal Heatmap (Year × Month)")
    hotspots_agg = aggregate_by_state_day(hotspots)
    fig_heatmap = seasonal_heatmap(hotspots_agg, metric="fire_count")
    st.plotly_chart(fig_heatmap, use_container_width=True)

st.divider()

if not hotspots.empty and not aq_data.empty:
    st.subheader("Fire-Air Quality Correlation")

    hotspots_agg = aggregate_by_state_day(hotspots)
    hotspots_agg["date"] = pd.to_datetime(hotspots_agg["acq_date"]).dt.normalize()

    aq_daily = aq_data.groupby(aq_data["date"].dt.normalize()).agg({
        "pm25": "max",
    }).reset_index()
    aq_daily.columns = ["date", "max_pm25"]

    merged = hotspots_agg.merge(aq_daily, on="date", how="inner")

    if not merged.empty:
        fig_corr = fire_aq_correlation_scatter(merged)
        st.plotly_chart(fig_corr, use_container_width=True)

        st.info("""
        The scatter plot above shows the relationship between fire intensity (FRP)
        and air quality (PM2.5). A positive correlation indicates that more intense
        fires tend to coincide with higher PM2.5 concentrations.
        """)
    else:
        st.warning("Insufficient overlapping data for correlation analysis.")

else:
    st.warning("Need both fire and air quality data for correlation analysis.")

st.divider()

st.subheader("Monthly Fire Statistics")

if not hotspots.empty:
    hotspots["month"] = pd.to_datetime(hotspots["acq_date"]).dt.month
    hotspots["year"] = pd.to_datetime(hotspots["acq_date"]).dt.year

    monthly_stats = hotspots.groupby(["year", "month"]).agg({
        "latitude": "count",
        "frp": "sum",
        "brightness": "mean",
    }).round(1)

    monthly_stats.columns = ["Fire Count", "Total FRP (MW)", "Avg Brightness"]

    st.dataframe(monthly_stats, use_container_width=True)

st.divider()

st.subheader("Monthly Air Quality Statistics")

if not aq_data.empty:
    aq_data["month"] = pd.to_datetime(aq_data["date"]).dt.month
    aq_data["year"] = pd.to_datetime(aq_data["date"]).dt.year

    aq_monthly = aq_data.groupby(["year", "month"]).agg({
        "pm25": ["mean", "max", "min"],
    }).round(1)

    aq_monthly.columns = ["Avg PM2.5", "Max PM2.5", "Min PM2.5"]

    st.dataframe(aq_monthly, use_container_width=True)
else:
    st.info("No air quality data available for this period.")
