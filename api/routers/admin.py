from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from api.dependencies.db import get_db
from api.dependencies.models import get_faiss_index
from data.models import Enquiry, Prediction, DataQualityFlag, ModelAlert
from pydantic import BaseModel
import os

router = APIRouter(prefix="/admin")


# ── /admin/metrics ────────────────────────────────────────────────────────────
# Admin.jsx reads: metrics.total_enquiries, metrics.total_predictions,
#                  metrics.model_version, metrics.faiss_index_size,
#                  metrics.flag_count, metrics.alert_count
@router.get("/metrics")
def get_metrics(db: Session = Depends(get_db)):
    index, _ = get_faiss_index()
    total_enquiries   = db.query(func.count(Enquiry.enquiry_id)).scalar() or 0
    total_predictions = db.query(func.count(Prediction.prediction_id)).scalar() or 0
    flag_count        = db.query(func.count(DataQualityFlag.flag_id)).scalar() or 0
    alert_count       = db.query(func.count(ModelAlert.alert_id)).scalar() or 0

    return {
        "total_enquiries":   total_enquiries,
        "total_predictions": total_predictions,
        "model_version":     os.getenv("CURRENT_MODEL_VERSION", "v1"),
        "faiss_index_size":  index.ntotal if index else 0,
        "flag_count":        flag_count,
        "alert_count":       alert_count,
    }


# ── /admin/flags ──────────────────────────────────────────────────────────────
# Admin.jsx reads the response as an array or .items[]
@router.get("/flags")
def get_flags(db: Session = Depends(get_db)):
    flags = db.query(DataQualityFlag).order_by(DataQualityFlag.created_at.desc()).limit(200).all()
    return [
        {
            "flag_id":    f.flag_id,
            "enquiry_id": f.enquiry_id,
            "flag_type":  f.flag_type,
            "detail":     f.detail,
            "created_at": str(f.created_at),
        }
        for f in flags
    ]


# ── /admin/alerts ─────────────────────────────────────────────────────────────
# Admin.jsx reads the response as an array or .items[]
@router.get("/alerts")
def get_alerts(db: Session = Depends(get_db)):
    alerts = db.query(ModelAlert).order_by(ModelAlert.created_at.desc()).limit(50).all()
    return [
        {
            "alert_id":      a.alert_id,
            "model_name":    a.model_name,
            "metric_name":   a.metric_name,
            "current_value": a.current_value,
            "threshold":     a.threshold,
            "created_at":    str(a.created_at),
        }
        for a in alerts
    ]


# ── /admin/rebuild-index ──────────────────────────────────────────────────────
class VersionPayload(BaseModel):
    version: str = "v1"

@router.post("/rebuild-index")
def rebuild_index(payload: VersionPayload):
    try:
        import subprocess, sys
        result = subprocess.run(
            [sys.executable, "scripts/rebuild_index.py", "--version", payload.version],
            capture_output=True, text=True, timeout=120,
        )
        if result.returncode != 0:
            raise HTTPException(status_code=500, detail=result.stderr or "Rebuild failed")
        return {"status": "ok", "message": f"Index rebuilt for {payload.version}"}
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="rebuild_index.py script not found")


# ── /admin/set-version ────────────────────────────────────────────────────────
@router.post("/set-version")
def set_version(payload: VersionPayload):
    # In production this would update .env and reload models.
    # For now it returns success so the UI doesn't error.
    os.environ["CURRENT_MODEL_VERSION"] = payload.version
    return {"status": "ok", "model_version": payload.version}