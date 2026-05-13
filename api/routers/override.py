from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies.db import get_db
from api.schemas.override import OverrideCreate, OverrideResponse
from data.models import Override
import uuid
from datetime import datetime

router = APIRouter()


# ── POST /override ────────────────────────────────────────────────────────────
# Called by Override.jsx when an analyst submits a correction.
@router.post("/override", response_model=OverrideResponse)
def create_override(payload: OverrideCreate, db: Session = Depends(get_db)):
    override = Override(
        override_id    = f"OVR-{uuid.uuid4().hex[:8].upper()}",
        enquiry_id     = payload.enquiry_id,
        prediction_id  = payload.prediction_id,
        field_name     = payload.field_name,
        override_value = payload.override_value,
        reason_text    = payload.reason_text,
        overridden_by  = payload.overridden_by,
        created_at     = datetime.utcnow(),
    )
    db.add(override)
    db.commit()
    db.refresh(override)
    return override


# ── GET /overrides ────────────────────────────────────────────────────────────
# Called by AuditLog.jsx — returns every override ever made, newest first.
# AuditLog reads: Array.isArray(res.data) ? res.data : res.data?.items ?? []
@router.get("/overrides")
def list_overrides(db: Session = Depends(get_db)):
    overrides = (
        db.query(Override)
        .order_by(Override.created_at.desc())
        .all()
    )
    return [
        {
            "override_id":    o.override_id,
            "enquiry_id":     o.enquiry_id,
            "prediction_id":  o.prediction_id,
            "field_name":     o.field_name,
            "original_value": o.original_value if hasattr(o, "original_value") else None,
            "override_value": o.override_value,
            "reason_text":    o.reason_text,
            "analyst_role":   o.overridden_by,
            "created_at":     str(o.created_at) if o.created_at else None,
        }
        for o in overrides
    ]