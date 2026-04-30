from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies.db import get_db
from api.schemas.enquiry import EnquiryCreate
from api.schemas.prediction import PredictionResponse
import time
import uuid

router = APIRouter()


@router.post("/analyse", response_model=PredictionResponse)
def analyse(enquiry: EnquiryCreate, db: Session = Depends(get_db)):
    start = time.time()
    try:
        from pipeline.run import run_pipeline
        result = run_pipeline(enquiry=enquiry, db=db)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))