"""Risk forecast and scoring page"""

import streamlit as st
import pandas as pd
from dashboard.components.sidebar import render_sidebar
from dashboard.components.data_loader import load_risk_scores
from src.visualization.risk_gauge import risk_gauge_chart, risk_state_bar_chart
from src.visualization.charts import risk_trend_line_chart


st.set_page_config(page_title="Risk Forecast", page_icon="⚠️", layout="wide")

filters = render_sidebar()

st.title("⚠️ Risk Assessment & Forecast")

st.markdown("""
Integrated risk scoring combines fire activity intensity (FRP), air quality (PM2.5),
and active fire counts to provide a composite risk assessment.
""")

with st.spinner("Loading risk data..."):
    risk_scores = load_risk_scores(filters["start_date"], filters["end_date"], filters["selected_states"])

if risk_scores.empty:
    st.warning("No risk data available for the selected date range.")
else:
    latest_risk = risk_scores.sort_values("date").tail(1)

    st.subheader("Today's Risk Overview")

    if not latest_risk.empty:
        latest_date = latest_risk["date"].values[0]

        col1, col2, col3 = st.columns(3)

        with col1:
            current_risk = latest_risk["risk_score"].mean()
            st.metric(
                "Overall Risk Score",
                f"{current_risk:.0f}/100",
                delta=None,
            )

        with col2:
            total_fires = latest_risk["fire_count"].sum()
            st.metric("Active Fires", int(total_fires))

        with col3:
            max_pm25 = latest_risk["max_pm25"].max()
            st.metric("Max PM2.5", f"{max_pm25:.1f} µg/m³")

        st.divider()

        st.subheader("Risk Gauge - Overall Assessment")

        fig_gauge = risk_gauge_chart(current_risk, "National Risk Score")
        st.plotly_chart(fig_gauge, use_container_width=True)

    else:
        st.info("No current risk data available.")

st.divider()

st.subheader("Risk by State (Current)")

if not latest_risk.empty:
    fig_state_bars = risk_state_bar_chart(latest_risk)
    st.plotly_chart(fig_state_bars, use_container_width=True)

st.divider()

st.subheader("Risk Trend (Last 30 days)")

risk_30d = risk_scores.tail(30)

if not risk_30d.empty:
    avg_risk = risk_30d.groupby("date").agg({
        "risk_score": "mean",
    }).reset_index()

    fig_trend = risk_trend_line_chart(avg_risk, days=30)
    st.plotly_chart(fig_trend, use_container_width=True)

st.divider()

st.subheader("Risk Score Methodology")

with st.expander("📐 How is risk calculated?"):
    st.markdown("""
    The risk score is a **weighted composite** of three factors:

    **Risk Score = 0.4 × Normalized(FRP) + 0.35 × Normalized(PM2.5) + 0.25 × Normalized(Fire Count)**

    Where:
    - **FRP (Fire Radiative Power)**: Intensity of fires detected (MW)
      - Normalized to 0-1000 MW range
      - Weight: 40%

    - **PM2.5 (Particulate Matter)**: Air pollution concentration (µg/m³)
      - Normalized to 0-250 µg/m³ range
      - Weight: 35%

    - **Fire Count**: Number of active fires detected
      - Normalized to 0-100 fires range
      - Weight: 25%

    **Risk Classifications:**
    - **Low**: 0-25 (🟢)
    - **Moderate**: 25-50 (🟡)
    - **High**: 50-75 (🟠)
    - **Extreme**: 75-100 (🔴)
    """)

st.divider()

st.subheader("Detailed Risk Data")

if not risk_scores.empty:
    display_cols = [c for c in ["date", "state", "fire_count", "total_frp", "max_pm25", "risk_score", "risk_label"] if c in risk_scores.columns]
    risk_sorted = risk_scores.sort_values("date", ascending=False)
    st.dataframe(risk_sorted[display_cols], use_container_width=True)

    if st.checkbox("Show statistics"):
        st.subheader("Risk Statistics by State")
        risk_stats = risk_scores.groupby("state").agg({
            "risk_score": ["mean", "max", "min"],
            "fire_count": "mean",
            "max_pm25": "mean",
        }).round(1)
        risk_stats.columns = ["Avg Risk", "Max Risk", "Min Risk", "Avg Fires", "Avg PM2.5"]
        st.dataframe(risk_stats, use_container_width=True)
