from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from api.dependencies.db import get_db
from typing import Optional

router = APIRouter()


@router.get("/similar")
def get_similar(
    enquiry_id: Optional[str] = Query(None),
    description: Optional[str] = Query(None),
    top_k: int = Query(10),
    db: Session = Depends(get_db),
):
    from retrieval.search import search_similar
    results = search_similar(
        enquiry_id=enquiry_id,
        description=description,
        top_k=top_k,
        db=db,
    )
    return {"analogues": results}