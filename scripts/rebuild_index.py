"""
Rebuilds the FAISS index from all records in the analogues table.
Run: python scripts/rebuild_index.py --version v1
"""

import argparse
import sys
import os
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from data.models import get_engine, get_session_factory, Analogue
from retrieval.index_manager import build_index, save_index
from nlp.embeddings.composite import build_composite_vector


def rebuild(version: str):
    db_path = os.getenv("DB_PATH", "data/idss.db")
    models_dir = os.getenv("MODELS_DIR", "models")

    engine = get_engine(db_path)
    db = get_session_factory(engine)()

    analogues = db.query(Analogue).all()
    print(f"Building FAISS index from {len(analogues)} analogues...")

    vectors  = []
    metadata = {}

    for i, a in enumerate(analogues):
        vec = build_composite_vector(
            description=a.project_description or "",
            product_category=a.product_category,
            sector=a.sector,
            region=a.region,
        )
        vectors.append(vec)
        metadata[i] = a.enquiry_id

        if (i + 1) % 25 == 0:
            print(f"  Embedded {i+1}/{len(analogues)}...")

    vectors_np = np.stack(vectors).astype(np.float32)
    index = build_index(vectors_np)

    index_path = os.path.join(models_dir, version, "faiss.index")
    meta_path  = os.path.join(models_dir, version, "faiss_metadata.pkl")
    save_index(index, metadata, index_path, meta_path)

    print(f"\nFAISS index saved to {index_path}")
    print(f"Total vectors: {index.ntotal}")
    db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v1")
    args = parser.parse_args()
    rebuild(args.version)