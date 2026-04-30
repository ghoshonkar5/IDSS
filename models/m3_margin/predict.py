"""
M3 Margin Model Inference
Returns P10/P50/P90 margin percentages.
"""

import os
import joblib
import numpy as np
from models.m3_margin.features import build_m3_features


def predict_margin(models_dir: str, version: str, **feature_kwargs) -> dict:
    pkl_path = os.path.join(models_dir, version, "m3_margin.pkl")
    if not os.path.exists(pkl_path):
        return {"p10": None, "p50": None, "p90": None, "india_p50": None}

    model = joblib.load(pkl_path)
    X = build_m3_features(**feature_kwargs).reshape(1, -1)
    preds = model.predict(X)

    p10 = float(preds[0, 0])
    p50 = float(preds[0, 1])
    p90 = float(preds[0, 2])

    india_share = feature_kwargs.get("india_share_pct", 50.0) / 100.0
    india_p50 = round(p50 * india_share, 2)

    return {
        "p10": round(p10, 2),
        "p50": round(p50, 2),
        "p90": round(p90, 2),
        "india_p50": india_p50,
    }