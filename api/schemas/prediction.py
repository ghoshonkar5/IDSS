from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class CostBreakdown(BaseModel):
    materials_inr: Optional[float] = None
    labour_inr: Optional[float] = None
    logistics_inr: Optional[float] = None
    overhead_inr: Optional[float] = None
    total_p10_inr: Optional[float] = None
    total_p50_inr: Optional[float] = None
    total_p90_inr: Optional[float] = None


class CashFlowWeek(BaseModel):
    week: int
    net_cash_p10: float
    net_cash_p50: float
    net_cash_p90: float


class MarginForecast(BaseModel):
    margin_p10: Optional[float] = None
    margin_p50: Optional[float] = None
    margin_p90: Optional[float] = None
    margin_india_p50: Optional[float] = None


class RiskAssessment(BaseModel):
    loss_probability: Optional[float] = None  # 0.0 to 1.0
    risk_label: Optional[str] = None          # Low / Medium / High


class ShapExplanation(BaseModel):
    top3_drivers: Optional[List[str]] = None
    full_shap_json: Optional[Dict[str, Any]] = None


class AnalogueReference(BaseModel):
    enquiry_id: str
    client_name: Optional[str] = None
    project_description: Optional[str] = None
    product_category: Optional[str] = None
    region: Optional[str] = None
    actual_cost_inr: Optional[float] = None
    actual_margin_pct: Optional[float] = None
    project_outcome: Optional[str] = None
    similarity_score: Optional[float] = None


class PredictionResponse(BaseModel):
    prediction_id: str
    enquiry_id: str
    model_version: str

    cost: CostBreakdown
    cash_flow: Optional[List[CashFlowWeek]] = None
    wc_warning: bool = False
    margin: MarginForecast
    risk: RiskAssessment
    shap: ShapExplanation
    analogues: Optional[List[AnalogueReference]] = None

    fallback_flags: Optional[List[str]] = None
    runtime_seconds: Optional[float] = None

    model_config = {"from_attributes": True}


class PredictionRequest(BaseModel):
    enquiry_id: Optional[str] = None
    # If enquiry_id provided, loads from DB
    # If not, the full EnquiryCreate fields are expected inline
    # Pipeline accepts either path