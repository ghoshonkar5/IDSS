"""
Main retrieval entry point.
Tries FAISS first, falls back to keyword search.
"""

import os
import numpy as np
from typing import Optional, List
from sqlalchemy.orm import Session
from dotenv import load_dotenv

load_dotenv()

MODELS_DIR      = os.getenv("MODELS_DIR", "models")
MODEL_VERSION   = os.getenv("CURRENT_MODEL_VERSION", "v1")


def _index_paths():
    base = os.path.join(MODELS_DIR, MODEL_VERSION)
    return (
        os.path.join(base, "faiss.index"),
        os.path.join(base, "faiss_metadata.pkl"),
    )


def search_similar(
    enquiry_id: Optional[str] = None,
    description: Optional[str] = None,
    product_category: Optional[str] = None,
    sector: Optional[str] = None,
    region: Optional[str] = None,
    top_k: int = 10,
    db: Session = None,
) -> List[dict]:
    from retrieval.index_manager import load_index, search_index
    from retrieval.keyword_fallback import keyword_search
    from data.models import Analogue

    index_path, meta_path = _index_paths()
    index, metadata = load_index(index_path, meta_path)

    # If enquiry_id given, load description from DB
    if enquiry_id and db and not description:
        record = db.query(Analogue).filter(Analogue.enquiry_id == enquiry_id).first()
        if record:
            description      = record.project_description
            product_category = product_category or record.product_category
            sector           = sector or record.sector
            region           = region or record.region

    if index is not None and description:
        from nlp.embeddings.composite import build_composite_vector
        query_vec = build_composite_vector(description, product_category, sector, region)
        raw_results = search_index(index, metadata, query_vec, top_k=top_k + 1)

        # Fetch full records from DB
        results = []
        for r in raw_results:
            if r["enquiry_id"] == enquiry_id:
                continue  # exclude self
            analogue = db.query(Analogue).filter(
                Analogue.enquiry_id == r["enquiry_id"]
            ).first() if db else None

            results.append({
                "enquiry_id":       r["enquiry_id"],
                "similarity_score": r["similarity_score"],
                "distance":         r["distance"],
                "client_name":      analogue.client_name if analogue else None,
                "project_description": analogue.project_description[:120] if analogue else None,
                "product_category": analogue.product_category if analogue else None,
                "region":           analogue.region if analogue else None,
                "actual_cost_inr":  analogue.actual_cost_inr if analogue else None,
                "actual_margin_pct": analogue.actual_margin_pct if analogue else None,
                "project_outcome":  analogue.project_outcome if analogue else None,
            })
        return results[:top_k]

    else:
        # Fallback to keyword search
        analogues = keyword_search(description or "", top_k=top_k, db=db)
        return [
            {
                "enquiry_id":        a.enquiry_id,
                "similarity_score":  None,
                "distance":          None,
                "client_name":       a.client_name,
                "project_description": a.project_description[:120] if a.project_description else None,
                "product_category":  a.product_category,
                "region":            a.region,
                "actual_cost_inr":   a.actual_cost_inr,
                "actual_margin_pct": a.actual_margin_pct,
                "project_outcome":   a.project_outcome,
            }
            for a in analogues
        ]