"""Risk score computation"""

import pandas as pd
import numpy as np
from src.config import RISK_WEIGHTS, RISK_THRESHOLDS


def normalize_value(
    value: float,
    min_val: float = 0,
    max_val: float = 100,
) -> float:
    """Normalize value to 0-1 range.

    Args:
        value: Value to normalize
        min_val: Minimum expected value
        max_val: Maximum expected value

    Returns:
        Normalized value (0-1)
    """
    if max_val == min_val:
        return 0.5

    normalized = (value - min_val) / (max_val - min_val)
    return max(0, min(1, normalized))


def compute_risk_score(
    active_fires: int,
    total_frp: float,
    max_pm25: float,
    weights: dict = None,
) -> float:
    """Compute composite risk score (0-100).

    Combines active fire count, Fire Radiative Power, and PM2.5 levels.

    Args:
        active_fires: Number of active fires
        total_frp: Total Fire Radiative Power (MW)
        max_pm25: Maximum PM2.5 concentration (µg/m³)
        weights: Dict with keys 'frp', 'pm25', 'fire_count' and normalized weights

    Returns:
        Risk score 0-100
    """
    weights = weights or RISK_WEIGHTS

    frp_norm = normalize_value(total_frp, min_val=0, max_val=1000)
    pm25_norm = normalize_value(max_pm25, min_val=0, max_val=250)
    fire_count_norm = normalize_value(active_fires, min_val=0, max_val=100)

    score = (
        weights.get("frp", 0.4) * frp_norm +
        weights.get("pm25", 0.35) * pm25_norm +
        weights.get("fire_count", 0.25) * fire_count_norm
    )

    return min(100, max(0, score * 100))


def classify_risk(score: float) -> str:
    """Classify risk score into category.

    Args:
        score: Risk score (0-100)

    Returns:
        Risk category: Low, Moderate, High, or Extreme
    """
    if score < RISK_THRESHOLDS.get("low", 25):
        return "Low"
    elif score < RISK_THRESHOLDS.get("moderate", 50):
        return "Moderate"
    elif score < RISK_THRESHOLDS.get("high", 75):
        return "High"
    else:
        return "Extreme"


def compute_daily_risk_scores(
    hotspots_agg_df: pd.DataFrame,
    aq_df: pd.DataFrame,
    date_col: str = "acq_date",
    state_col: str = "state",
) -> pd.DataFrame:
    """Compute risk scores for each day and state.

    Args:
        hotspots_agg_df: Daily fire aggregates (result of aggregate_by_state_day)
                         Must have: acq_date, state, fire_count, total_frp
        aq_df: Air quality data grouped by date, state
               Must have: date, state, max_pm25
        date_col: Name of date column
        state_col: Name of state column

    Returns:
        DataFrame with daily risk scores per state
    """
    if hotspots_agg_df.empty:
        return pd.DataFrame()

    fire_data = hotspots_agg_df.copy()
    if "acq_date" in fire_data.columns:
        fire_data["date"] = pd.to_datetime(fire_data["acq_date"]).dt.normalize()
    else:
        fire_data["date"] = pd.to_datetime(fire_data.get("date", fire_data.get(date_col)))

    aq_data = aq_df.copy() if not aq_df.empty else pd.DataFrame()
    if not aq_data.empty and "date" in aq_data.columns:
        aq_data["date"] = pd.to_datetime(aq_data["date"]).dt.normalize()

        aq_grouped = aq_data.groupby(["date", aq_data.get(state_col, "state")]).agg({
            "pm25": "max",
        }).reset_index()
        aq_grouped.columns = ["date", "state", "max_pm25"]
    else:
        aq_grouped = pd.DataFrame()

    if not aq_grouped.empty:
        merged = fire_data.merge(
            aq_grouped,
            on=["date", "state"],
            how="left",
        )
    else:
        merged = fire_data.copy()
        merged["max_pm25"] = 0

    merged["max_pm25"] = merged["max_pm25"].fillna(0)

    merged["risk_score"] = merged.apply(
        lambda row: compute_risk_score(
            active_fires=row.get("fire_count", 0),
            total_frp=row.get("total_frp", 0),
            max_pm25=row.get("max_pm25", 0),
        ),
        axis=1,
    )

    merged["risk_label"] = merged["risk_score"].apply(classify_risk)

    return merged[[
        "date",
        "state",
        "fire_count",
        "total_frp",
        "max_pm25",
        "risk_score",
        "risk_label",
    ]]


def compute_risk_by_state_today(
    current_fires: dict,
    current_aq: dict,
) -> pd.DataFrame:
    """Compute risk scores for current state (real-time or near real-time).

    Args:
        current_fires: Dict mapping state -> {"count": int, "total_frp": float}
        current_aq: Dict mapping state -> {"max_pm25": float}

    Returns:
        DataFrame with today's risk per state
    """
    rows = []

    all_states = set(current_fires.keys()) | set(current_aq.keys())

    for state in all_states:
        fires = current_fires.get(state, {})
        aq = current_aq.get(state, {})

        score = compute_risk_score(
            active_fires=fires.get("count", 0),
            total_frp=fires.get("total_frp", 0),
            max_pm25=aq.get("max_pm25", 0),
        )

        rows.append({
            "state": state,
            "fire_count": fires.get("count", 0),
            "total_frp": fires.get("total_frp", 0),
            "max_pm25": aq.get("max_pm25", 0),
            "risk_score": score,
            "risk_label": classify_risk(score),
        })

    return pd.DataFrame(rows)
