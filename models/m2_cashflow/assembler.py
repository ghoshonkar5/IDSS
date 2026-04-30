
"""
M2 Cash Flow Assembler
Converts AFT survival model predictions into weekly cash flow DataFrame.
"""

import numpy as np
import pandas as pd
from datetime import date, timedelta
from typing import Optional
import joblib
import os


WC_WARNING_THRESHOLD = -5_000_000  # INR


def predict_cashflow(
    models_dir: str,
    version: str,
    award_date_type: str,
    total_cost_inr: float,
    total_revenue_inr: float,
    project_duration_days: int = 180,
    complexity_score: int = 3,
    scope_change: bool = False,
    region: str = "North_India",
    win_prob: float = 50.0,
) -> dict:
    variant = "po" if award_date_type == "po_confirmed" else "likely"
    pkl_path = os.path.join(models_dir, version, f"m2_cashflow_{variant}.pkl")

    # Duration estimate
    if os.path.exists(pkl_path):
        model = joblib.load(pkl_path)
        input_df = pd.DataFrame([{
            "duration":         float(project_duration_days),
            "event_observed":   1.0,
            "complexity_score": float(complexity_score),
            "scope_change":     float(1 if scope_change else 0),
            "region_india":     float(1 if region and "India" in region else 0),
            "win_prob":         float(win_prob),
        }])
        try:
            median_duration = float(model.predict_median(input_df).iloc[0])
        except Exception:
            median_duration = float(project_duration_days)
    else:
        median_duration = float(project_duration_days)

    # Build weekly cash flow
    n_weeks = max(4, int(median_duration / 7) + 4)

    # Payment milestones as % of total revenue
    milestone_pcts = [0.10, 0.20, 0.30, 0.20, 0.15, 0.05]
    milestone_weeks = [
        int(n_weeks * p) for p in [0.05, 0.20, 0.40, 0.60, 0.80, 1.0]
    ]

    # Cost spread (linear with front-loading)
    cost_per_week = total_cost_inr / n_weeks

    weekly_records = []
    cumulative = 0.0

    for w in range(1, n_weeks + 1):
        inflow  = sum(
            total_revenue_inr * pct
            for pct, mw in zip(milestone_pcts, milestone_weeks)
            if mw == w
        )
        outflow = cost_per_week * (1.1 if w <= n_weeks // 3 else 0.9)
        net     = inflow - outflow
        cumulative += net

        # P10/P50/P90 spread (uncertainty widens over time)
        uncertainty = total_cost_inr * 0.05 * (w / n_weeks)
        weekly_records.append({
            "week":           w,
            "net_cash_p10":   round(cumulative - uncertainty * 1.5, 2),
            "net_cash_p50":   round(cumulative, 2),
            "net_cash_p90":   round(cumulative + uncertainty * 0.5, 2),
        })

    df = pd.DataFrame(weekly_records)

    wc_warning = bool((df["net_cash_p50"] < WC_WARNING_THRESHOLD).any())

    return {
        "cashflow_records": df.to_dict(orient="records"),
        "wc_warning":       wc_warning,
        "n_weeks":          n_weeks,
        "award_date_type":  award_date_type,
    }