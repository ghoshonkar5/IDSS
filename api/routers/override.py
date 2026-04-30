from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies.db import get_db
from api.schemas.override import OverrideCreate, OverrideResponse
from data.models import Override
import uuid
from datetime import datetime

router = APIRouter()


@router.post("/override", response_model=OverrideResponse)
def create_override(payload: OverrideCreate, db: Session = Depends(get_db)):
    override = Override(
        override_id=f"OVR-{uuid.uuid4().hex[:8].upper()}",
        enquiry_id=payload.enquiry_id,
        prediction_id=payload.prediction_id,
        field_name=payload.field_name,
        override_value=payload.override_value,
        reason_text=payload.reason_text,
        overridden_by=payload.overridden_by,
        created_at=datetime.utcnow(),
    )
    db.add(override)
    db.commit()
    db.refresh(override)
    return override