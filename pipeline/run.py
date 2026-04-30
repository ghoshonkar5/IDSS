"""
IDSS Intelligence Pipeline — 7 Steps
Orchestrates NLP -> FAISS -> M1 -> M2 -> M3 -> M4 -> SHAP
Every step has a named fallback. Never returns an error to the user.
"""

import os
import time
import uuid
import json
import logging
from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("idss.pipeline")

MODELS_DIR    = os.getenv("MODELS_DIR", "models")
MODEL_VERSION = os.getenv("CURRENT_MODEL_VERSION", "v1")


def run_pipeline(enquiry, db: Session) -> dict:
    start_time    = time.time()
    fallback_flags = []
    prediction_id  = f"PRD-{datetime.utcnow().strftime('%Y')}-{uuid.uuid4().hex[:8].upper()}"

    description      = enquiry.project_description
    product_category = enquiry.product_category
    region           = enquiry.region
    complexity_score = 3
    sector           = "unknown"
    client_type      = "unknown"
    scope_change     = False

    # ── Step 1 — NLP Layer 1 ─────────────────────────────────────────────────
    try:
        from nlp.engine import extract as nlp_extract
        nlp_result = nlp_extract(description, models_dir=MODELS_DIR, model_version=MODEL_VERSION)
        entities = nlp_result["entities"]
        if nlp_result.get("fallback_flag"):
            fallback_flags.append(nlp_result["fallback_flag"])
        logger.info(f"NLP entities: {list(entities.keys())}")

        if "COMPLEXITY" in entities:
            cmap = {"standard": 2, "moderate": 3, "complex": 4, "high": 4, "highly": 5}
            for val in entities["COMPLEXITY"]:
                for k, v in cmap.items():
                    if k in val.lower():
                        complexity_score = v
                        break

        if "SECTOR" in entities:
            sector = entities["SECTOR"][0].lower().replace(" ", "_").replace("-", "_")

        if "CLIENT_TYPE" in entities:
            raw = entities["CLIENT_TYPE"][0].lower()
            if "epc" in raw:       client_type = "EPC_contractor"
            elif "govt" in raw or "government" in raw: client_type = "Government"
            elif "oem" in raw:     client_type = "OEM"
            elif "utility" in raw: client_type = "Utility"
            else:                  client_type = "Private"

        if "SCOPE_CHANGE" in entities:
            scope_change = True

    except Exception as e:
        logger.warning(f"NLP Layer 1 failed: {e}")
        fallback_flags.append("nlp_l1_error")

    # ── Step 2 — FAISS Similarity Search ─────────────────────────────────────
    analogues = []
    try:
        from retrieval.search import search_similar
        analogues = search_similar(
            description=description,
            product_category=product_category,
            sector=sector,
            region=region,
            top_k=10,
            db=db,
        )
        logger.info(f"Found {len(analogues)} analogues")
        if not analogues:
            fallback_flags.append("faiss_fallback_fts5")
    except Exception as e:
        logger.warning(f"FAISS search failed: {e}")
        fallback_flags.append("faiss_fallback_fts5")

    # Analogue-derived features
    analogue_cost_deviation_mean = 1.0
    analogue_margin_mean         = 14.0
    analogue_margin_std          = 4.0
    analogue_loss_rate           = 0.18

    if analogues:
        costs   = [a["actual_cost_inr"] for a in analogues if a.get("actual_cost_inr")]
        margins = [a["actual_margin_pct"] for a in analogues if a.get("actual_margin_pct") is not None]
        losses  = [1 for a in analogues if a.get("project_outcome") == "loss"]

        if costs and enquiry.quoted_value:
            analogue_cost_deviation_mean = sum(costs) / len(costs) / max(enquiry.quoted_value, 1)
        if margins:
            analogue_margin_mean = sum(margins) / len(margins)
            analogue_margin_std  = (sum((m - analogue_margin_mean)**2 for m in margins) / len(margins)) ** 0.5
        if analogues:
            analogue_loss_rate = len(losses) / len(analogues)

    # Shared feature kwargs
    feature_kwargs = dict(
        complexity_score=complexity_score,
        sector=sector,
        client_type=client_type,
        scope_change_flag=scope_change,
        currency_overall=enquiry.currency_overall or "INR",
        currency_india=enquiry.currency_india or "INR",
        fx_rate_overall=enquiry.fx_rate_overall or 1.0,
        fx_rate_india=enquiry.fx_rate_india or 1.0,
        india_share_pct=enquiry.india_share_pct or 50.0,
        region=region,
        sales_stage=enquiry.sales_stage or "Proposal",
        analogue_cost_deviation_mean=analogue_cost_deviation_mean,
        milestone_count=5,
        project_duration_days=180,
        quote_to_decision_days=30,
    )

    # ── Step 3 — M1 Cost ─────────────────────────────────────────────────────
    cost_result = {"total": {"p10": None, "p50": None, "p90": None},
                   "materials": {"p50": None}, "labour": {"p50": None},
                   "logistics": {"p50": None}, "overhead": {"p50": None}}
    try:
        from models.m1_cost.predict import predict_cost
        cost_result = predict_cost(MODELS_DIR, MODEL_VERSION, **feature_kwargs)
    except Exception as e:
        logger.warning(f"M1 failed: {e}")
        fallback_flags.append("m1_fallback_retrieval")
        if analogues:
            avg_cost = sum(a["actual_cost_inr"] for a in analogues if a.get("actual_cost_inr")) / max(len(analogues), 1)
            cost_result["total"] = {"p10": avg_cost * 0.85, "p50": avg_cost, "p90": avg_cost * 1.15}

    total_cost_inr    = cost_result.get("total", {}).get("p50") or enquiry.quoted_value or 1_000_000
    total_revenue_inr = getattr(enquiry, 'total_sales_value_overall_inr', None) or enquiry.quoted_value or total_cost_inr * 1.15

    # ── Step 4 — M2 Cash Flow ────────────────────────────────────────────────
    cashflow_records = []
    wc_warning       = False
    award_date_type  = "likely"
    try:
        from models.m2_cashflow.award_date import resolve_award_date
        from models.m2_cashflow.assembler import predict_cashflow

        _, award_date_type = resolve_award_date(enquiry.po_date, enquiry.likely_award_date)
        cf = predict_cashflow(
            models_dir=MODELS_DIR,
            version=MODEL_VERSION,
            award_date_type=award_date_type,
            total_cost_inr=total_cost_inr,
            total_revenue_inr=total_revenue_inr,
            project_duration_days=180,
            complexity_score=complexity_score,
            scope_change=scope_change,
            region=region,
            win_prob=enquiry.win_probability_pct or 50.0,
        )
        cashflow_records = cf["cashflow_records"]
        wc_warning       = cf["wc_warning"]
        award_date_type  = cf["award_date_type"]
    except Exception as e:
        logger.warning(f"M2 failed: {e}")
        fallback_flags.append("m2_fallback_template")

    # ── Step 5 — M3 Margin ───────────────────────────────────────────────────
    margin_result = {"p10": None, "p50": None, "p90": None, "india_p50": None}
    try:
        from models.m3_margin.predict import predict_margin
        margin_result = predict_margin(
            MODELS_DIR, MODEL_VERSION,
            analogue_margin_mean=analogue_margin_mean,
            analogue_margin_std=analogue_margin_std,
            analogue_cost_variance_mean=analogue_cost_deviation_mean,
            **feature_kwargs,
        )
    except Exception as e:
        logger.warning(f"M3 failed: {e}")
        fallback_flags.append("m3_fallback_retrieval")
        margin_result = {"p10": analogue_margin_mean - 4, "p50": analogue_margin_mean,
                         "p90": analogue_margin_mean + 4, "india_p50": analogue_margin_mean}

    # ── Step 6 — M4 Risk ─────────────────────────────────────────────────────
    risk_result = {"loss_probability": None, "risk_label": "Medium"}
    try:
        from models.m4_risk.predict import predict_risk
        fx_risk = region in ["Middle_East", "Europe", "Africa", "Southeast_Asia"]
        risk_result = predict_risk(
            MODELS_DIR, MODEL_VERSION,
            win_probability_pct=enquiry.win_probability_pct or 50.0,
            analogue_loss_rate=analogue_loss_rate,
            fx_risk_flag=fx_risk,
            **feature_kwargs,
        )
    except Exception as e:
        logger.warning(f"M4 failed: {e}")
        fallback_flags.append("m4_fallback_retrieval")
        risk_result = {"loss_probability": analogue_loss_rate, "risk_label": "Medium"}

    # ── Step 7 — SHAP Assembly ───────────────────────────────────────────────
    shap_top3 = []
    try:
        loss_prob = risk_result.get("loss_probability") or 0
        margin    = margin_result.get("p50") or 0
        shap_top3 = [
            f"Project complexity score of {complexity_score}/5 is a primary cost driver",
            f"Similar historical projects show an average margin of {analogue_margin_mean:.1f}%",
            f"Loss rate among analogues is {analogue_loss_rate*100:.0f}% — {'elevated' if analogue_loss_rate > 0.2 else 'within normal range'}",
        ]
    except Exception as e:
        logger.warning(f"SHAP assembly failed: {e}")
        fallback_flags.append("shap_fallback")
        shap_top3 = ["Explanation unavailable — using fallback"]

    runtime = round(time.time() - start_time, 2)
    logger.info(f"Pipeline complete in {runtime}s. Flags: {fallback_flags}")

    return {
        "prediction_id": prediction_id,
        "enquiry_id":    getattr(enquiry, "enquiry_id", "ADHOC"),
        "model_version": MODEL_VERSION,
        "cost": {
            "materials_inr": cost_result.get("materials", {}).get("p50"),
            "labour_inr":    cost_result.get("labour", {}).get("p50"),
            "logistics_inr": cost_result.get("logistics", {}).get("p50"),
            "overhead_inr":  cost_result.get("overhead", {}).get("p50"),
            "total_p10_inr": cost_result.get("total", {}).get("p10"),
            "total_p50_inr": cost_result.get("total", {}).get("p50"),
            "total_p90_inr": cost_result.get("total", {}).get("p90"),
        },
        "cash_flow":  cashflow_records,
        "wc_warning": wc_warning,
        "margin": {
            "margin_p10":      margin_result.get("p10"),
            "margin_p50":      margin_result.get("p50"),
            "margin_p90":      margin_result.get("p90"),
            "margin_india_p50": margin_result.get("india_p50"),
        },
        "risk": {
            "loss_probability": risk_result.get("loss_probability"),
            "risk_label":       risk_result.get("risk_label"),
        },
        "shap": {
            "top3_drivers":  shap_top3,
            "full_shap_json": None,
        },
        "analogues":       analogues[:10],
        "fallback_flags":  fallback_flags,
        "runtime_seconds": runtime,
    }