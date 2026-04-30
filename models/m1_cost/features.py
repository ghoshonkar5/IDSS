"""
M1 Cost Model — Feature Engineering
Produces the 14 input features from Section 7.1
"""

import numpy as np
import pandas as pd
from typing import List, Optional


# Encoding maps — must be consistent across train and predict
SECTOR_MAP = {
    "oil_and_gas": 0, "power": 1, "infrastructure": 2, "petrochemical": 3,
    "water_treatment": 4, "mining": 5, "manufacturing": 6, "defence": 7,
    "refinery": 8, "unknown": 9,
}

CLIENT_TYPE_MAP = {
    "EPC_contractor": 0, "Government": 1, "Private": 2,
    "OEM": 3, "Utility": 4, "unknown": 5,
}

CURRENCY_MAP = {"CNY": 0, "EUR": 1, "GBP": 2, "INR": 3, "USD": 4, "unknown": 5}

REGION_MAP = {
    "North_India": 0, "South_India": 1, "East_India": 2, "West_India": 3,
    "Middle_East": 4, "Southeast_Asia": 5, "Europe": 6, "Africa": 7, "unknown": 8,
}

SALES_STAGE_MAP = {
    "Prospect": 0, "Qualified": 1, "Proposal": 2,
    "Negotiation": 3, "Closed": 4, "unknown": 5,
}

FEATURE_NAMES = [
    "complexity_score",
    "sector_encoded",
    "client_type_encoded",
    "scope_change_flag",
    "currency_overall_encoded",
    "currency_india_encoded",
    "fx_rate_overall",
    "fx_rate_india",
    "india_share_pct",
    "region_encoded",
    "sales_stage_encoded",
    "analogue_cost_deviation_mean",
    "milestone_density",
    "quote_to_decision_days",
]


def build_features(
    complexity_score: int = 3,
    sector: str = "unknown",
    client_type: str = "unknown",
    scope_change_flag: bool = False,
    currency_overall: str = "INR",
    currency_india: str = "INR",
    fx_rate_overall: float = 1.0,
    fx_rate_india: float = 1.0,
    india_share_pct: float = 50.0,
    region: str = "unknown",
    sales_stage: str = "Proposal",
    analogue_cost_deviation_mean: float = 1.0,
    milestone_count: int = 5,
    project_duration_days: int = 180,
    quote_to_decision_days: int = 30,
) -> np.ndarray:

    milestone_density = milestone_count / max(project_duration_days, 1)

    features = np.array([
        float(complexity_score),
        float(SECTOR_MAP.get(sector, SECTOR_MAP["unknown"])),
        float(CLIENT_TYPE_MAP.get(client_type, CLIENT_TYPE_MAP["unknown"])),
        float(1 if scope_change_flag else 0),
        float(CURRENCY_MAP.get(currency_overall, CURRENCY_MAP["unknown"])),
        float(CURRENCY_MAP.get(currency_india, CURRENCY_MAP["unknown"])),
        float(fx_rate_overall),
        float(fx_rate_india),
        float(india_share_pct),
        float(REGION_MAP.get(region, REGION_MAP["unknown"])),
        float(SALES_STAGE_MAP.get(sales_stage, SALES_STAGE_MAP["unknown"])),
        float(analogue_cost_deviation_mean),
        float(milestone_density),
        float(quote_to_decision_days),
    ], dtype=np.float32)

    return features


def build_feature_matrix(analogues: list) -> pd.DataFrame:
    """Build feature matrix from list of Analogue ORM objects for training."""
    rows = []
    for a in analogues:
        quote_to_decision = 30
        if a.expected_decision_date and a.quote_date:
            quote_to_decision = (a.expected_decision_date - a.quote_date).days

        row = build_features(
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
            sales_stage=a.sales_stage or "Proposal",
            analogue_cost_deviation_mean=1.0,
            milestone_count=5,
            project_duration_days=a.project_duration_days or 180,
            quote_to_decision_days=quote_to_decision,
        )
        rows.append(row)

    return pd.DataFrame(rows, columns=FEATURE_NAMES)