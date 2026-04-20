"""Air quality analysis page"""

import streamlit as st
from dashboard.components.sidebar import render_sidebar
from dashboard.components.data_loader import load_air_quality
from src.visualization.charts import pm25_timeseries


st.set_page_config(page_title="Air Quality", page_icon="💨", layout="wide")

filters = render_sidebar()

st.title("💨 Air Quality Analysis")

st.markdown("""
Monitor PM2.5 concentrations across major Australian cities and their relationship
to bushfire activity in the region.
""")

with st.spinner("Loading air quality data..."):
    aq_data = load_air_quality(filters["start_date"], filters["end_date"], filters["selected_cities"])

if aq_data.empty:
    st.warning("No air quality data available for the selected date range and cities.")
else:
    st.subheader("PM2.5 Over Time")
    fig = pm25_timeseries(aq_data, cities=filters["selected_cities"])
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.subheader("📊 Summary Statistics")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if "pm25" in aq_data.columns:
            avg_pm25 = aq_data["pm25"].mean()
            st.metric("Average PM2.5", f"{avg_pm25:.1f} µg/m³")

    with col2:
        if "pm25" in aq_data.columns:
            max_pm25 = aq_data["pm25"].max()
            st.metric("Max PM2.5", f"{max_pm25:.1f} µg/m³")

    with col3:
        if "aqi_category" in aq_data.columns:
            unhealthy_days = len(aq_data[aq_data["aqi_category"].isin(["Unhealthy", "Very Unhealthy"])])
            st.metric("Unhealthy Days", unhealthy_days)

    with col4:
        num_cities = aq_data["city_name"].nunique()
        st.metric("Cities Monitored", num_cities)

    st.divider()

    st.subheader("City Comparison")

    city_stats = aq_data.groupby("city_name").agg({
        "pm25": ["mean", "max", "min"],
        "date": "count",
    }).round(1)

    city_stats.columns = ["Avg PM2.5", "Max PM2.5", "Min PM2.5", "Days"]
    st.dataframe(city_stats, use_container_width=True)

    st.divider()

    st.subheader("AQI Category Distribution")

    if "aqi_category" in aq_data.columns:
        category_counts = aq_data["aqi_category"].value_counts()

        col1, col2 = st.columns(2)

        with col1:
            st.bar_chart(category_counts)

        with col2:
            st.write("**Category Breakdown:**")
            for category, count in category_counts.items():
                pct = 100 * count / len(aq_data)
                st.write(f"{category}: {count} days ({pct:.1f}%)")

    st.divider()

    st.subheader("Detailed Data")
    display_cols = [c for c in ["date", "city_name", "pm25", "pm25_7d_avg", "aqi_category"] if c in aq_data.columns]
    aq_sorted = aq_data.sort_values("date", ascending=False)
    st.dataframe(aq_sorted[display_cols], use_container_width=True)
