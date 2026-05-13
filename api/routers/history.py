from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from api.dependencies.db import get_db
from data.models import Enquiry, Prediction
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

    # Sort newest first
    query = query.order_by(Enquiry.enquiry_date.desc())

    total = query.count()
    total_pages = max(1, -(-total // page_size))   # ceiling division
    records = query.offset((page - 1) * page_size).limit(page_size).all()

    # Pull the latest prediction for each enquiry so the History table can
    # show m4_risk_label and win_probability_pct without a second round-trip.
    enquiry_ids = [r.enquiry_id for r in records]
    predictions = {}
    if enquiry_ids:
        preds = (
            db.query(Prediction)
            .filter(Prediction.enquiry_id.in_(enquiry_ids))
            .all()
        )
        # Keep only the latest prediction per enquiry_id
        for p in preds:
            predictions[p.enquiry_id] = p

    # ── Response shape the frontend expects: ─────────────────────────────────
    #   { total, page, page_size, total_pages, items: [...] }
    #
    #   History.jsx reads:  res.data.items  (or raw array)
    #                       res.data.total
    #                       res.data.total_pages
    #
    #   Each row needs: enquiry_id, client_name, product_category, region,
    #                   sales_stage, quoted_value, enquiry_date,
    #                   win_probability_pct, m4_risk_label
    # ─────────────────────────────────────────────────────────────────────────
    return {
        "total":       total,
        "page":        page,
        "page_size":   page_size,
        "total_pages": total_pages,
        "items": [
            {
                "enquiry_id":          r.enquiry_id,
                "client_name":         r.client_name,
                "product_category":    r.product_category,
                "region":              r.region,
                "project_description": (r.project_description or "")[:100],
                "sales_stage":         r.sales_stage,
                "quoted_value":        r.quoted_value,
                "enquiry_date":        str(r.enquiry_date) if r.enquiry_date else None,
                "win_probability_pct": r.win_probability_pct,
                # Risk label from the most recent prediction, if it exists
                "m4_risk_label": (
                    predictions[r.enquiry_id].m4_risk_label
                    if r.enquiry_id in predictions
                    else None
                ),
            }
            for r in records
        ],
    }