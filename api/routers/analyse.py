from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies.db import get_db
from api.schemas.enquiry import EnquiryCreate
from api.schemas.prediction import PredictionResponse
from data.models import Enquiry, Prediction
from datetime import datetime
import time
import uuid

router = APIRouter()


@router.post("/analyse")
def analyse(enquiry: EnquiryCreate, db: Session = Depends(get_db)):
    start = time.time()
    try:
        # Generate enquiry ID
        year = datetime.utcnow().year
        count = db.query(Enquiry).count() + 1
        enquiry_id = f"ENQ-{year}-{count:04d}"

        # Compute INR values
        fx_overall = enquiry.fx_rate_overall or 1.0
        fx_india   = enquiry.fx_rate_india or 1.0
        total_overall_inr = (enquiry.total_sales_value_overall or enquiry.quoted_value or 0) * fx_overall
        total_india_inr   = (enquiry.total_sales_value_india or 0) * fx_india

        # Save enquiry to database
        db_enquiry = Enquiry(
            enquiry_id                    = enquiry_id,
            enquiry_date                  = enquiry.enquiry_date,
            client_name                   = enquiry.client_name,
            project_description           = enquiry.project_description,
            product_category              = enquiry.product_category,
            region                        = enquiry.region,
            sales_stage                   = enquiry.sales_stage,
            channel                       = enquiry.channel,
            quoted_value                  = enquiry.quoted_value,
            quote_date                    = enquiry.quote_date,
            expected_decision_date        = enquiry.expected_decision_date,
            probability_tier              = enquiry.probability_tier,
            win_probability_pct           = enquiry.win_probability_pct,
            total_sales_value_overall     = enquiry.total_sales_value_overall,
            currency_overall              = enquiry.currency_overall,
            total_sales_value_india       = enquiry.total_sales_value_india,
            currency_india                = enquiry.currency_india,
            fx_rate_overall               = enquiry.fx_rate_overall,
            india_share_pct               = enquiry.india_share_pct,
            fx_rate_india                 = enquiry.fx_rate_india,
            total_sales_value_overall_inr = total_overall_inr,
            total_sales_value_india_inr   = total_india_inr,
            fx_snapshot_date              = datetime.utcnow().date(),
            po_date                       = enquiry.po_date,
            likely_award_date             = enquiry.likely_award_date,
        )
        db.add(db_enquiry)
        db.commit()
        db.refresh(db_enquiry)

        # Run pipeline
        from pipeline.run import run_pipeline
        result = run_pipeline(enquiry=enquiry, db=db)
        result["enquiry_id"] = enquiry_id

        # Save prediction to database
        db_prediction = Prediction(
            prediction_id      = result["prediction_id"],
            enquiry_id         = enquiry_id,
            model_version      = result["model_version"],
            m1_cost_inr_p10    = result["cost"].get("total_p10_inr"),
            m1_cost_inr_p50    = result["cost"].get("total_p50_inr"),
            m1_cost_inr_p90    = result["cost"].get("total_p90_inr"),
            m1_cost_materials_inr = result["cost"].get("materials_inr"),
            m1_cost_labour_inr    = result["cost"].get("labour_inr"),
            m1_cost_logistics_inr = result["cost"].get("logistics_inr"),
            m1_cost_overhead_inr  = result["cost"].get("overhead_inr"),
            m2_cashflow_json   = str(result.get("cash_flow", [])),
            m2_wc_warning      = 1 if result.get("wc_warning") else 0,
            m2_award_date_type = result.get("award_date_type"),
            m3_margin_p10      = result["margin"].get("margin_p10"),
            m3_margin_p50      = result["margin"].get("margin_p50"),
            m3_margin_p90      = result["margin"].get("margin_p90"),
            m3_margin_india_p50 = result["margin"].get("margin_india_p50"),
            m4_loss_probability = result["risk"].get("loss_probability"),
            m4_risk_label       = result["risk"].get("risk_label"),
            shap_top3_json      = str(result["shap"].get("top3_drivers", [])),
            analogue_ids_json   = str([a.get("enquiry_id") for a in (result.get("analogues") or [])]),
            fallback_flags_json = str(result.get("fallback_flags", [])),
            runtime_seconds     = result.get("runtime_seconds"),
        )
        db.add(db_prediction)
        db.commit()

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))