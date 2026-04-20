"""Risk gauge and metric card builders"""

import plotly.graph_objects as go


def risk_gauge_chart(
    score: float,
    label: str = "Overall Risk",
) -> go.Figure:
    """Create gauge chart for risk score.

    Args:
        score: Risk score (0-100)
        label: Gauge label

    Returns:
        Plotly figure
    """
    if score < 25:
        risk_category = "Low"
        color = "green"
    elif score < 50:
        risk_category = "Moderate"
        color = "yellow"
    elif score < 75:
        risk_category = "High"
        color = "orange"
    else:
        risk_category = "Extreme"
        color = "red"

    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=score,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": label},
        delta={"reference": 50},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": color},
            "steps": [
                {"range": [0, 25], "color": "rgba(0, 255, 0, 0.3)"},
                {"range": [25, 50], "color": "rgba(255, 255, 0, 0.3)"},
                {"range": [50, 75], "color": "rgba(255, 165, 0, 0.3)"},
                {"range": [75, 100], "color": "rgba(255, 0, 0, 0.3)"},
            ],
            "threshold": {
                "line": {"color": "black", "width": 4},
                "thickness": 0.75,
                "value": 90,
            },
        },
        number={"suffix": f" ({risk_category})", "font": {"size": 20}},
    ))

    fig.update_layout(
        font={"family": "Arial", "size": 12},
        height=400,
        margin=dict(l=40, r=40, t=40, b=40),
    )

    return fig


def metric_card(
    value: float,
    label: str,
    unit: str = "",
    prefix: str = "",
    color: str = "blue",
) -> dict:
    """Create metric card data for display.

    Args:
        value: Metric value
        label: Label for metric
        unit: Unit of measurement
        prefix: Prefix for value (e.g., "$", "↑")
        color: Card color (for Streamlit)

    Returns:
        Dict with metric information
    """
    return {
        "value": value,
        "label": label,
        "unit": unit,
        "prefix": prefix,
        "color": color,
    }


def create_metric_row(
    metrics: list[dict],
) -> dict:
    """Organize metrics into a row for display.

    Args:
        metrics: List of metric dicts (result of metric_card)

    Returns:
        Dict with organized metric row
    """
    return {
        "metrics": metrics,
        "columns": len(metrics),
    }


def comparison_bar_chart(
    data: dict,
    title: str = "Metric Comparison",
) -> go.Figure:
    """Create horizontal bar chart for comparing values across categories.

    Args:
        data: Dict mapping category -> value
        title: Chart title

    Returns:
        Plotly figure
    """
    categories = list(data.keys())
    values = list(data.values())

    fig = go.Figure(data=[
        go.Bar(
            y=categories,
            x=values,
            orientation="h",
            marker=dict(
                color=values,
                colorscale="RdYlGn_r",
                showscale=True,
            ),
            text=values,
            textposition="auto",
        )
    ])

    fig.update_layout(
        title=title,
        xaxis_title="Value",
        yaxis_title="Category",
        height=400,
    )

    return fig


def summary_stats_table(
    stats_dict: dict,
    title: str = "Summary Statistics",
) -> go.Figure:
    """Create summary statistics table.

    Args:
        stats_dict: Dict mapping stat_name -> value
        title: Table title

    Returns:
        Plotly figure
    """
    stat_names = list(stats_dict.keys())
    stat_values = list(stats_dict.values())

    fig = go.Figure(data=[go.Table(
        header=dict(
            values=["Statistic", "Value"],
            fill_color="paleturquoise",
            align="left",
            font=dict(color="black", size=12),
        ),
        cells=dict(
            values=[stat_names, stat_values],
            fill_color="lavender",
            align="left",
            font=dict(color="black", size=11),
        ),
    )])

    fig.update_layout(title=title, height=200 + len(stat_names) * 30)

    return fig
