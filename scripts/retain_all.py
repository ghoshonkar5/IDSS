"""
Retrains all 4 models in sequence.
Run: python scripts/retrain_all.py --version v2
"""
import argparse
import subprocess
import sys
import os

def run(cmd):
    print(f"\n>>> {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if result.returncode != 0:
        print(f"FAILED: {' '.join(cmd)}")
        sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v1")
    args = parser.parse_args()

    python = sys.executable
    v = args.version

    run([python, "-m", "models.m1_cost.train",    "--version", v])
    run([python, "-m", "models.m2_cashflow.train", "--version", v])
    run([python, "-m", "models.m3_margin.train",   "--version", v])
    run([python, "-m", "models.m4_risk.train",     "--version", v])
    run([python, "scripts/rebuild_index.py",       "--version", v])

    print(f"\nAll models retrained and index rebuilt for version {v}")