from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime


OVERRIDEABLE_FIELDS = {
    "m1_cost_inr_p50",
    "m1_cost_inr_p10",
    "m1_cost_inr_p90",
    "m3_margin_p50",
    "m3_margin_p10",
    "m3_margin_p90",
    "m4_loss_probability",
    "m4_risk_label",
    "m2_wc_warning",
}


class OverrideCreate(BaseModel):
    enquiry_id: str
    prediction_id: str
    field_name: str
    override_value: str
    reason_text: str = Field(..., min_length=20)
    overridden_by: Optional[str] = None

    @field_validator("field_name")
    @classmethod
    def validate_field(cls, v):
        if v not in OVERRIDEABLE_FIELDS:
            raise ValueError(f"Field '{v}' is not overrideable. Valid fields: {OVERRIDEABLE_FIELDS}")
        return v


class OverrideResponse(BaseModel):
    override_id: str
    enquiry_id: str
    prediction_id: str
    field_name: str
    original_value: Optional[str] = None
    override_value: str
    reason_text: str
    overridden_by: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}