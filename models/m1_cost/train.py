"""
M1 Cost Model Training
Trains 4 XGBoost models (materials, labour, logistics, overhead) wrapped with MAPIE.
Run: python -m models.m1_cost.train --version v1
"""

import argparse
import os
import sys
import json
import joblib
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dotenv import load_dotenv
load_dotenv()

from data.models import get_engine, get_session_factory, Analogue
from models.m1_cost.features import build_feature_matrix, FEATURE_NAMES
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_percentage_error
from xgboost import XGBRegressor
from mapie.regression import MapieRegressor
import json as _json


COMPONENTS = ["materials", "labour", "logistics", "overhead"]


def get_component_targets(analogues: list) -> dict:
    """Derive component costs from actual_cost_inr using fixed split ratios with noise."""
    np.random.seed(42)
    targets = {c: [] for c in COMPONENTS}
    for a in analogues:
        cost = a.actual_cost_inr or 0
        m = cost * np.random.uniform(0.45, 0.60)
        l = cost * np.random.uniform(0.15, 0.25)
        lg = cost * np.random.uniform(0.04, 0.15)
        ov = cost - m - l - lg
        targets["materials"].append(max(0, m))
        targets["labour"].append(max(0, l))
        targets["logistics"].append(max(0, lg))
        targets["overhead"].append(max(0, ov))
    return targets


def train(version: str, min_records: int = 80):
    db_path = os.getenv("DB_PATH", "data/idss.db")
    models_dir = os.getenv("MODELS_DIR", "models")

    engine = get_engine(db_path)
    db = get_session_factory(engine)()

    analogues = db.query(Analogue).filter(
        Analogue.actual_cost_inr.isnot(None)
    ).all()

    print(f"Training M1 Cost models on {len(analogues)} records...")

    if len(analogues) < min_records:
        print(f"ERROR: Need at least {min_records} records, got {len(analogues)}")
        sys.exit(1)

    X = build_feature_matrix(analogues)
    component_targets = get_component_targets(analogues)

    output_dir = os.path.join(models_dir, version)
    os.makedirs(output_dir, exist_ok=True)

    mape_results = {}

    for component in COMPONENTS:
        y = np.array(component_targets[component])
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        base_model = XGBRegressor(
            n_estimators=200,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            verbosity=0,
        )

        mapie = MapieRegressor(
            estimator=base_model,
            method="plus",
            cv=5,
        )
        mapie.fit(X_train, y_train)

        y_pred, y_pis = mapie.predict(X_val, alpha=[0.1, 0.5, 0.9])
        mape = mean_absolute_percentage_error(y_val, y_pred)
        mape_results[component] = round(mape, 4)
        print(f"  {component}: MAPE={mape:.4f} ({mape*100:.1f}%)")

        pkl_path = os.path.join(output_dir, f"m1_cost_{component}.pkl")
        joblib.dump(mapie, pkl_path)
        print(f"  Saved: {pkl_path}")

    # Save MAPE results
    meta_path = os.path.join(output_dir, "m1_cost_meta.json")
    with open(meta_path, "w") as f:
        _json.dump({"mape": mape_results, "n_records": len(analogues)}, f)

    print(f"\nM1 training complete. Results: {mape_results}")
    db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v1")
    parser.add_argument("--min-records", type=int, default=80)
    args = parser.parse_args()
    train(args.version, args.min_records)