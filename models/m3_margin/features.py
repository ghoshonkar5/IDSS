"""
M3 Margin Model — Feature Engineering
M1's 14 features + 4 analogue-derived features = 18 total
"""

import numpy as np
import pandas as pd
from models.m1_cost.features import build_features as build_m1_features, FEATURE_NAMES


M3_EXTRA_FEATURES = [
    "analogue_margin_mean",
    "analogue_margin_std",
    "analogue_cost_variance_mean",
    "india_share_pct_m3",
]

M3_FEATURE_NAMES = FEATURE_NAMES + M3_EXTRA_FEATURES


def build_m3_features(
    analogue_margin_mean: float = 14.0,
    analogue_margin_std: float = 4.0,
    analogue_cost_variance_mean: float = 1.0,
    **m1_kwargs,
) -> np.ndarray:
    m1 = build_m1_features(**m1_kwargs)
    extra = np.array([
        float(analogue_margin_mean),
        float(analogue_margin_std),
        float(analogue_cost_variance_mean),
        float(m1_kwargs.get("india_share_pct", 50.0)),
    ], dtype=np.float32)
    return np.concatenate([m1, extra])


def build_m3_feature_matrix(analogues: list) -> pd.DataFrame:
    rows = []
    for a in analogues:
        quote_to_decision = 30
        if a.expected_decision_date and a.quote_date:
            quote_to_decision = (a.expected_decision_date - a.quote_date).days

        row = build_m3_features(
            analogue_margin_mean=14.0,
            analogue_margin_std=4.0,
            analogue_cost_variance_mean=1.0,
            complexity_score=a.complexity_score or 3,
            sector=a.sector or "unknown",
            client_type=a.client_type or "unknown",
            scope_change_flag=bool(a.scope_change_flag),
            currency_overall=a.currency_overall or "INR",
            currency_india=a.currency_india or "INR",
            fx_rate_overall=a.fx_rate_overall or 1.0,
            fx_rate_india=a.fx_rate_india or 1.0,
            india_share_pct=a.india_share_pct or 50.0,
            region=a.region or "unknown",
            sales_stage=a.sales_stage or "Closed",
            analogue_cost_deviation_mean=1.0,
            milestone_count=5,
            project_duration_days=a.project_duration_days or 180,
            quote_to_decision_days=quote_to_decision,
        )
        rows.append(row)
    return pd.DataFrame(rows, columns=M3_FEATURE_NAMES)