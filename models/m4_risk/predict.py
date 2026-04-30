"""
M4 Risk Model Inference
Returns loss probability 0-1 and risk label Low/Medium/High.
"""

import os
import joblib
import numpy as np
from models.m4_risk.features import build_m4_features


def predict_risk(models_dir: str, version: str, **feature_kwargs) -> dict:
    pkl_path = os.path.join(models_dir, version, "m4_risk.pkl")
    if not os.path.exists(pkl_path):
        return {"loss_probability": None, "risk_label": None}

    model = joblib.load(pkl_path)
    X = build_m4_features(**feature_kwargs).reshape(1, -1)
    prob = float(model.predict_proba(X)[0, 1])

    if prob < 0.25:
        label = "Low"
    elif prob < 0.55:
        label = "Medium"
    else:
        label = "High"

    return {
        "loss_probability": round(prob, 4),
        "risk_label": label,
    }