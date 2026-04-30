"""
M1 Cost Model Inference
Returns P10/P50/P90 for each cost component and total.
"""

import os
import joblib
import numpy as np
from typing import Optional
from models.m1_cost.features import build_features

COMPONENTS = ["materials", "labour", "logistics", "overhead"]


def predict_cost(
    models_dir: str,
    version: str,
    **feature_kwargs,
) -> dict:
    X = build_features(**feature_kwargs).reshape(1, -1)
    results = {}
    total_p10 = total_p50 = total_p90 = 0.0

    for component in COMPONENTS:
        pkl_path = os.path.join(models_dir, version, f"m1_cost_{component}.pkl")
        if not os.path.exists(pkl_path):
            results[component] = {"p10": 0, "p50": 0, "p90": 0}
            continue

        mapie = joblib.load(pkl_path)
        y_pred, y_pis = mapie.predict(X, alpha=[0.1, 0.5, 0.9])

        p50 = float(y_pred[0])
        p10 = float(y_pis[0, 0, 0]) if y_pis is not None else p50 * 0.85
        p90 = float(y_pis[0, 1, 0]) if y_pis is not None else p50 * 1.15

        results[component] = {
            "p10": max(0, p10),
            "p50": max(0, p50),
            "p90": max(0, p90),
        }
        total_p10 += max(0, p10)
        total_p50 += max(0, p50)
        total_p90 += max(0, p90)

    results["total"] = {
        "p10": total_p10,
        "p50": total_p50,
        "p90": total_p90,
    }
    return results