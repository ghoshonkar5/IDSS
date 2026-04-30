"""
M4 Loss Probability Classifier Training
XGBoost binary classifier + SMOTE for class imbalance.
Run: python -m models.m4_risk.train --version v1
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
from models.m4_risk.features import build_m4_feature_matrix
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
from xgboost import XGBClassifier
from imblearn.over_sampling import SMOTE


def train(version: str, min_records: int = 60):
    db_path = os.getenv("DB_PATH", "data/idss.db")
    models_dir = os.getenv("MODELS_DIR", "models")

    engine = get_engine(db_path)
    db = get_session_factory(engine)()

    analogues = db.query(Analogue).filter(
        Analogue.project_outcome.isnot(None)
    ).all()

    print(f"Training M4 Risk model on {len(analogues)} records...")

    if len(analogues) < min_records:
        print(f"ERROR: Need at least {min_records} records, got {len(analogues)}")
        sys.exit(1)

    X = build_m4_feature_matrix(analogues)
    y = np.array([
        1 if a.project_outcome == "loss" else 0
        for a in analogues
    ])

    print(f"  Class distribution — Loss: {y.sum()} | Non-loss: {(y==0).sum()}")

    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # SMOTE on training set only
    smote = SMOTE(random_state=42, k_neighbors=min(5, y_train.sum() - 1))
    X_train_sm, y_train_sm = smote.fit_resample(X_train, y_train)
    print(f"  After SMOTE — Loss: {y_train_sm.sum()} | Non-loss: {(y_train_sm==0).sum()}")

    neg = (y_train_sm == 0).sum()
    pos = y_train_sm.sum()
    scale_pos_weight = neg / pos if pos > 0 else 1.0

    model = XGBClassifier(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=scale_pos_weight,
        random_state=42,
        verbosity=0,
        eval_metric="auc",
    )
    model.fit(X_train_sm, y_train_sm)

    y_prob = model.predict_proba(X_val)[:, 1]
    auc = roc_auc_score(y_val, y_prob)
    print(f"  AUC: {auc:.4f}")
    print(f"  MVT target: >= 0.70 — {'PASS' if auc >= 0.70 else 'FAIL (expected with synthetic data)'}")

    output_dir = os.path.join(models_dir, version)
    os.makedirs(output_dir, exist_ok=True)
    pkl_path = os.path.join(output_dir, "m4_risk.pkl")
    joblib.dump(model, pkl_path)
    print(f"  Saved: {pkl_path}")

    meta_path = os.path.join(output_dir, "m4_risk_meta.json")
    with open(meta_path, "w") as f:
        json.dump({"auc": auc, "n_records": len(analogues)}, f)

    db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v1")
    parser.add_argument("--min-records", type=int, default=60)
    args = parser.parse_args()
    train(args.version, args.min_records)