from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from api.dependencies.db import get_db
from data.models import Enquiry
from typing import Optional
from datetime import date

router = APIRouter()


@router.get("/history")
def get_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sales_stage: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Enquiry)
    if sales_stage:
        query = query.filter(Enquiry.sales_stage == sales_stage)
    if date_from:
        query = query.filter(Enquiry.enquiry_date >= date_from)
    if date_to:
        query = query.filter(Enquiry.enquiry_date <= date_to)

    total = query.count()
    records = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "records": [
            {
                "enquiry_id": r.enquiry_id,
                "client_name": r.client_name,
                "project_description": r.project_description[:100],
                "sales_stage": r.sales_stage,
                "quoted_value": r.quoted_value,
                "enquiry_date": str(r.enquiry_date),
            }
            for r in records
        ],
    }