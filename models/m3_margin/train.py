"""
M3 Margin Model Training — CatBoost MultiQuantile
Run: python -m models.m3_margin.train --version v1
"""

import argparse
import os
import sys
import joblib
import json
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dotenv import load_dotenv
load_dotenv()

from data.models import get_engine, get_session_factory, Analogue
from models.m3_margin.features import build_m3_feature_matrix
from sklearn.model_selection import train_test_split
from catboost import CatBoostRegressor


def train(version: str, min_records: int = 80):
    db_path = os.getenv("DB_PATH", "data/idss.db")
    models_dir = os.getenv("MODELS_DIR", "models")

    engine = get_engine(db_path)
    db = get_session_factory(engine)()

    analogues = db.query(Analogue).filter(
        Analogue.actual_margin_pct.isnot(None)
    ).all()

    print(f"Training M3 Margin model on {len(analogues)} records...")

    if len(analogues) < min_records:
        print(f"ERROR: Need at least {min_records} records, got {len(analogues)}")
        sys.exit(1)

    X = build_m3_feature_matrix(analogues)
    y = np.array([a.actual_margin_pct for a in analogues])

    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = CatBoostRegressor(
        iterations=300,
        learning_rate=0.05,
        depth=4,
        loss_function="MultiQuantile:alpha=0.1,0.5,0.9",
        random_seed=42,
        verbose=0,
    )
    model.fit(X_train, y_train)

    preds = model.predict(X_val)
    p50_preds = preds[:, 1]
    errors = np.abs(p50_preds - y_val)
    mae = float(np.mean(errors))
    print(f"  P50 MAE: {mae:.2f} percentage points")
    print(f"  MVT target: <= 8.0 pp — {'PASS' if mae <= 8.0 else 'FAIL'}")

    output_dir = os.path.join(models_dir, version)
    os.makedirs(output_dir, exist_ok=True)
    pkl_path = os.path.join(output_dir, "m3_margin.pkl")
    joblib.dump(model, pkl_path)
    print(f"  Saved: {pkl_path}")

    meta_path = os.path.join(output_dir, "m3_margin_meta.json")
    with open(meta_path, "w") as f:
        json.dump({"mae_pp": mae, "n_records": len(analogues)}, f)

    db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v1")
    parser.add_argument("--min-records", type=int, default=80)
    args = parser.parse_args()
    train(args.version, args.min_records)