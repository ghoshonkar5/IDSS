"""
FAISS Fallback — SQLite keyword search over analogues.project_description
Used when FAISS index is absent or corrupted.
"""

from sqlalchemy.orm import Session
from data.models import Analogue
from typing import Optional


def keyword_search(
    description: str,
    top_k: int = 10,
    db: Session = None,
) -> list:
    if db is None or not description:
        return []

    # Extract keywords — remove common words
    stopwords = {"and", "or", "the", "a", "an", "for", "of", "in", "at", "to",
                 "with", "by", "from", "is", "are", "be", "will", "on", "as"}
    words = [w.strip(".,()").lower() for w in description.split() if len(w) > 3]
    keywords = [w for w in words if w not in stopwords][:10]

    if not keywords:
        return db.query(Analogue).limit(top_k).all()

    # Score each analogue by keyword hit count
    analogues = db.query(Analogue).all()
    scored = []
    for a in analogues:
        if not a.project_description:
            continue
        desc_lower = a.project_description.lower()
        hits = sum(1 for kw in keywords if kw in desc_lower)
        if hits > 0:
            scored.append((hits, a))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [a for _, a in scored[:top_k]]