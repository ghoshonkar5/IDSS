
"""
M2 Cash Flow Model Training
Trains two AFT survival models: po_confirmed and likely variants.
Run: python -m models.m2_cashflow.train --version v1
"""

import argparse
import os
import sys
import joblib
import json
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dotenv import load_dotenv
load_dotenv()

from data.models import get_engine, get_session_factory, Analogue
from lifelines import WeibullAFTFitter, LogNormalAFTFitter


def build_survival_df(analogues: list) -> pd.DataFrame:
    rows = []
    for a in analogues:
        if not a.probable_award_date or not a.quote_date:
            continue
        duration = (a.probable_award_date - a.quote_date).days
        if duration <= 0:
            continue
        rows.append({
            "duration":         float(duration),
            "event_observed":   1.0,
            "complexity_score": float(a.complexity_score or 3),
            "scope_change":     float(1 if a.scope_change_flag else 0),
            "region_india":     float(1 if a.region and "India" in a.region else 0),
            "win_prob":         float(a.win_probability_pct or 50.0),
        })
    return pd.DataFrame(rows)


def select_best_aft(df: pd.DataFrame, duration_col: str, event_col: str):
    covariates = [c for c in df.columns if c not in [duration_col, event_col]]

    weibull = WeibullAFTFitter()
    weibull.fit(df, duration_col=duration_col, event_col=event_col)

    lognormal = LogNormalAFTFitter()
    lognormal.fit(df, duration_col=duration_col, event_col=event_col)

    # Select by AIC
    if weibull.AIC_ <= lognormal.AIC_:
        print(f"    Selected WeibullAFT (AIC={weibull.AIC_:.1f})")
        return weibull
    else:
        print(f"    Selected LogNormalAFT (AIC={lognormal.AIC_:.1f})")
        return lognormal


def train(version: str, min_records: int = 50):
    db_path    = os.getenv("DB_PATH", "data/idss.db")
    models_dir = os.getenv("MODELS_DIR", "models")

    engine = get_engine(db_path)
    db     = get_session_factory(engine)()

    all_analogues = db.query(Analogue).filter(
        Analogue.probable_award_date.isnot(None)
    ).all()

    po_analogues     = [a for a in all_analogues if a.award_date_type == "po_confirmed"]
    likely_analogues = [a for a in all_analogues if a.award_date_type == "likely"]

    print(f"M2 Training — PO confirmed: {len(po_analogues)} | Likely: {len(likely_analogues)}")

    output_dir = os.path.join(models_dir, version)
    os.makedirs(output_dir, exist_ok=True)
    meta = {}

    for variant, analogues in [("po", po_analogues), ("likely", likely_analogues)]:
        print(f"\n  Training {variant} variant on {len(analogues)} records...")
        if len(analogues) < 10:
            print(f"  Skipping {variant} — not enough records")
            continue

        df = build_survival_df(analogues)
        if len(df) < 10:
            print(f"  Skipping {variant} — not enough valid date pairs")
            continue

        model = select_best_aft(df, duration_col="duration", event_col="event_observed")

        median_pred = model.predict_median(df)
        actual      = df["duration"]
        mae_weeks   = float(np.abs(median_pred - actual).mean() / 7)
        print(f"    MAE: {mae_weeks:.2f} weeks (target: <= 2 weeks)")

        pkl_path = os.path.join(output_dir, f"m2_cashflow_{variant}.pkl")
        joblib.dump(model, pkl_path)
        print(f"    Saved: {pkl_path}")
        meta[variant] = {"mae_weeks": mae_weeks, "n_records": len(df)}

    meta_path = os.path.join(output_dir, "m2_cashflow_meta.json")
    with open(meta_path, "w") as f:
        json.dump(meta, f)

    db.close()
    print("\nM2 training complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v1")
    parser.add_argument("--min-records", type=int, default=50)
    args = parser.parse_args()
    train(args.version, args.min_records)