"""
Evaluates all models against MVT targets.
Run: python scripts/evaluate_models.py --version v1
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

MVT = {
    "m1_mape_launch":         0.12,
    "m3_margin_error_launch": 8.0,
    "m4_auc_launch":          0.70,
    "m2_mae_weeks_launch":    2.0,
}

def load_meta(models_dir, version, filename):
    path = os.path.join(models_dir, version, filename)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v1")
    args = parser.parse_args()

    from dotenv import load_dotenv
    load_dotenv()
    models_dir = os.getenv("MODELS_DIR", "models")
    v = args.version

    results = []

    # M1
    m1 = load_meta(models_dir, v, "m1_cost_meta.json")
    if m1:
        for component, mape in m1["mape"].items():
            status = "PASS" if mape <= MVT["m1_mape_launch"] else "FAIL"
            results.append(("M1", component, f"MAPE={mape:.4f}", f"target<={MVT['m1_mape_launch']}", status))
    else:
        results.append(("M1", "all", "no meta file", "-", "MISSING"))

    # M2
    m2 = load_meta(models_dir, v, "m2_cashflow_meta.json")
    if m2:
        for variant, meta in m2.items():
            mae = meta.get("mae_weeks", 999)
            status = "PASS" if mae <= MVT["m2_mae_weeks_launch"] else "FAIL"
            results.append(("M2", variant, f"MAE={mae:.2f}w", f"target<={MVT['m2_mae_weeks_launch']}w", status))
    else:
        results.append(("M2", "all", "no meta file", "-", "MISSING"))

    # M3
    m3 = load_meta(models_dir, v, "m3_margin_meta.json")
    if m3:
        mae = m3.get("mae_pp", 999)
        status = "PASS" if mae <= MVT["m3_margin_error_launch"] else "FAIL"
        results.append(("M3", "margin", f"MAE={mae:.2f}pp", f"target<={MVT['m3_margin_error_launch']}pp", status))
    else:
        results.append(("M3", "margin", "no meta file", "-", "MISSING"))

    # M4
    m4 = load_meta(models_dir, v, "m4_risk_meta.json")
    if m4:
        auc = m4.get("auc", 0)
        status = "PASS" if auc >= MVT["m4_auc_launch"] else "FAIL"
        results.append(("M4", "risk", f"AUC={auc:.4f}", f"target>={MVT['m4_auc_launch']}", status))
    else:
        results.append(("M4", "risk", "no meta file", "-", "MISSING"))

    print(f"\nModel Evaluation — version {v}")
    print(f"{'Model':<6} {'Component':<12} {'Metric':<20} {'Target':<20} {'Status'}")
    print("-" * 70)
    for row in results:
        print(f"{row[0]:<6} {row[1]:<12} {row[2]:<20} {row[3]:<20} {row[4]}")