"""Plotly chart builders"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from scipy.stats import pearsonr


def fire_timeline_chart(
    hotspots_agg_df: pd.DataFrame,
    state: str = None,
    title: str = "Daily Active Fires",
) -> go.Figure:
    """Create timeline chart of daily fire counts and FRP.

    Args:
        hotspots_agg_df: Daily fire aggregates with acq_date, fire_count, total_frp
        state: Optional state filter
        title: Chart title

    Returns:
        Plotly figure
    """
    if hotspots_agg_df.empty:
        return go.Figure().add_annotation(text="No data available")

    df = hotspots_agg_df.copy()

    if "acq_date" in df.columns:
        df["acq_date"] = pd.to_datetime(df["acq_date"])

    if state and "state" in df.columns:
        df = df[df["state"] == state]

    if df.empty:
        return go.Figure().add_annotation(text="No data for selected state")

    df = df.sort_values("acq_date")

    fig = go.Figure()

    if "fire_count" in df.columns:
        fig.add_trace(go.Bar(
            x=df["acq_date"],
            y=df["fire_count"],
            name="Active Fires",
            marker_color="rgba(255, 165, 0, 0.5)",
            yaxis="y",
        ))

    if "total_frp" in df.columns:
        fig.add_trace(go.Scatter(
            x=df["acq_date"],
            y=df["total_frp"],
            name="Total FRP (MW)",
            line=dict(color="red", width=2),
            yaxis="y2",
        ))

    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Fire Count",
        yaxis2=dict(
            title="Total FRP (MW)",
            overlaying="y",
            side="right",
        ),
        hovermode="x unified",
        height=400,
    )

    return fig


def pm25_timeseries(
    aq_df: pd.DataFrame,
    cities: list[str] = None,
    title: str = "PM2.5 Over Time",
) -> go.Figure:
    """Create PM2.5 time-series chart.

    Args:
        aq_df: Air quality data with date, city_name, pm25 columns
        cities: Optional list of cities to filter
        title: Chart title

    Returns:
        Plotly figure
    """
    if aq_df.empty:
        return go.Figure().add_annotation(text="No data available")

    df = aq_df.copy()
    df["date"] = pd.to_datetime(df["date"])

    if cities:
        df = df[df["city_name"].isin(cities)]

    if df.empty:
        return go.Figure().add_annotation(text="No data for selected cities")

    fig = px.line(
        df,
        x="date",
        y="pm25",
        color="city_name",
        title=title,
        labels={"pm25": "PM2.5 (µg/m³)", "city_name": "City"},
    )

    aqi_thresholds = [
        (0, 12, "Good", "green"),
        (12, 35.4, "Moderate", "yellow"),
        (35.4, 55.4, "USG", "orange"),
        (55.4, 150.4, "Unhealthy", "red"),
        (150.4, 500, "Very Unhealthy", "darkred"),
    ]

    for low, high, label, color in aqi_thresholds:
        fig.add_hline(
            y=low,
            line_dash="dash",
            line_color=color,
            annotation_text=label,
            annotation_position="right",
        )

    fig.update_layout(height=400, hovermode="x unified")

    return fig


def seasonal_heatmap(
    fire_agg_df: pd.DataFrame,
    metric: str = "fire_count",
    title: str = "Fire Activity Heatmap (Year × Month)",
) -> go.Figure:
    """Create seasonal heatmap (year × month).

    Args:
        fire_agg_df: Aggregated fire data with date column
        metric: Column to aggregate (fire_count or total_frp)
        title: Chart title

    Returns:
        Plotly figure
    """
    if fire_agg_df.empty:
        return go.Figure().add_annotation(text="No data available")

    df = fire_agg_df.copy()
    df["date"] = pd.to_datetime(df["date"] if "date" in df.columns else df.get("acq_date"))

    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month

    if metric not in df.columns:
        metric = "fire_count" if "fire_count" in df.columns else df.columns[0]

    pivot = df.groupby(["year", "month"])[metric].sum().reset_index()
    pivot = pivot.pivot(index="year", columns="month", values=metric).fillna(0)

    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    fig = go.Figure(data=go.Heatmap(
        z=pivot.values,
        x=[month_names[i-1] if i > 0 else "" for i in pivot.columns],
        y=pivot.index,
        colorscale="YlOrRd",
    ))

    fig.update_layout(
        title=title,
        xaxis_title="Month",
        yaxis_title="Year",
        height=400,
    )

    return fig


def fire_aq_correlation_scatter(
    merged_df: pd.DataFrame,
    title: str = "Fire Activity vs Air Quality Correlation",
) -> go.Figure:
    """Create scatter plot of FRP vs PM2.5 with correlation.

    Args:
        merged_df: DataFrame with total_frp and max_pm25 columns
        title: Chart title

    Returns:
        Plotly figure
    """
    if merged_df.empty or "total_frp" not in merged_df.columns or "max_pm25" not in merged_df.columns:
        return go.Figure().add_annotation(text="No correlation data available")

    df = merged_df.dropna(subset=["total_frp", "max_pm25"])

    if len(df) < 2:
        return go.Figure().add_annotation(text="Insufficient data for correlation")

    correlation, p_value = pearsonr(df["total_frp"], df["max_pm25"])

    color_col = df.get("state", None)

    fig = px.scatter(
        df,
        x="total_frp",
        y="max_pm25",
        color=color_col if color_col is not None else None,
        title=f"{title}<br>r = {correlation:.3f}, p = {p_value:.4f}",
        labels={"total_frp": "Total FRP (MW)", "max_pm25": "Max PM2.5 (µg/m³)"},
    )

    fig.update_layout(height=400, hovermode="closest")

    return fig


def risk_state_bar_chart(
    risk_df: pd.DataFrame,
    title: str = "Current Risk by State",
) -> go.Figure:
    """Create horizontal bar chart of risk scores by state.

    Args:
        risk_df: Risk data with state and risk_score columns
        title: Chart title

    Returns:
        Plotly figure
    """
    if risk_df.empty:
        return go.Figure().add_annotation(text="No risk data available")

    df = risk_df.copy()

    color_map = {
        "Low": "green",
        "Moderate": "yellow",
        "High": "red",
        "Extreme": "darkred",
    }

    fig = go.Figure()

    fig.add_trace(go.Bar(
        y=df["state"],
        x=df["risk_score"],
        orientation="h",
        marker=dict(
            color=df["risk_label"].map(color_map),
        ),
        text=df["risk_label"],
        textposition="auto",
    ))

    fig.update_layout(
        title=title,
        xaxis_title="Risk Score (0-100)",
        yaxis_title="State",
        height=400,
    )

    return fig


def risk_trend_line_chart(
    risk_df: pd.DataFrame,
    state: str = None,
    days: int = 30,
    title: str = "Risk Score Trend (30 days)",
) -> go.Figure:
    """Create line chart of risk score trend over time.

    Args:
        risk_df: Risk data with date, state, risk_score columns
        state: Optional state filter
        days: Number of days to show
        title: Chart title

    Returns:
        Plotly figure
    """
    if risk_df.empty:
        return go.Figure().add_annotation(text="No trend data available")

    df = risk_df.copy()
    df["date"] = pd.to_datetime(df["date"])

    if state and "state" in df.columns:
        df = df[df["state"] == state]

    df = df.sort_values("date").tail(days)

    if df.empty:
        return go.Figure().add_annotation(text="No data for selected state")

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=df["date"],
        y=df["risk_score"],
        mode="lines+markers",
        name="Risk Score",
        line=dict(color="red", width=2),
        fill="tozeroy",
    ))

    fig.add_hline(y=25, line_dash="dash", line_color="green", annotation_text="Low")
    fig.add_hline(y=50, line_dash="dash", line_color="yellow", annotation_text="Moderate")
    fig.add_hline(y=75, line_dash="dash", line_color="red", annotation_text="High")

    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Risk Score",
        height=400,
        hovermode="x unified",
    )

    return fig
