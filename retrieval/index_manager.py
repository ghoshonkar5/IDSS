"""
FAISS Index Manager
Auto-selects IndexFlatL2 (exact) under 10k records, IndexIVFFlat (approximate) above.
"""

import os
import pickle
import numpy as np
import faiss
from typing import Optional, Tuple

INDEX_UPGRADE_THRESHOLD = 10_000
IVF_NLIST = 100


def build_index(vectors: np.ndarray) -> faiss.Index:
    n, dim = vectors.shape
    if n < INDEX_UPGRADE_THRESHOLD:
        index = faiss.IndexFlatL2(dim)
    else:
        quantizer = faiss.IndexFlatL2(dim)
        index = faiss.IndexIVFFlat(quantizer, dim, IVF_NLIST)
        index.train(vectors)
    index.add(vectors)
    return index


def save_index(index: faiss.Index, metadata: dict, index_path: str, meta_path: str):
    os.makedirs(os.path.dirname(index_path), exist_ok=True)
    faiss.write_index(index, index_path)
    with open(meta_path, "wb") as f:
        pickle.dump(metadata, f)


def load_index(index_path: str, meta_path: str) -> Tuple[Optional[faiss.Index], Optional[dict]]:
    if not os.path.exists(index_path) or not os.path.exists(meta_path):
        return None, None
    index = faiss.read_index(index_path)
    with open(meta_path, "rb") as f:
        metadata = pickle.load(f)
    return index, metadata


def search_index(
    index: faiss.Index,
    metadata: dict,
    query_vector: np.ndarray,
    top_k: int = 10,
) -> list:
    query = query_vector.reshape(1, -1).astype(np.float32)
    distances, indices = index.search(query, top_k)
    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx == -1:
            continue
        enquiry_id = metadata.get(idx)
        if enquiry_id:
            results.append({
                "enquiry_id": enquiry_id,
                "distance": float(dist),
                "similarity_score": float(1 / (1 + dist)),
            })
    return results