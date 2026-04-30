from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import date


class EnquiryCreate(BaseModel):
    enquiry_date: date
    client_name: str = Field(..., min_length=1)
    project_description: str = Field(..., min_length=10)
    product_category: str
    region: str
    sales_stage: str
    channel: Optional[str] = None
    quoted_value: float = Field(..., gt=0)
    quote_date: date
    expected_decision_date: Optional[date] = None
    probability_tier: str  # High / Medium / Low
    win_probability_pct: float = Field(..., ge=0, le=100)

    total_sales_value_overall: Optional[float] = None
    currency_overall: Optional[str] = None
    total_sales_value_india: Optional[float] = None
    currency_india: Optional[str] = None
    fx_rate_overall: Optional[float] = Field(default=None, gt=0)
    india_share_pct: Optional[float] = Field(default=None, ge=0, le=100)
    fx_rate_india: Optional[float] = Field(default=None, gt=0)

    po_date: Optional[date] = None
    likely_award_date: Optional[date] = None

    @field_validator("currency_overall", "currency_india")
    @classmethod
    def validate_currency(cls, v):
        if v is not None and v not in {"CNY", "EUR", "GBP", "INR", "USD"}:
            raise ValueError(f"Currency must be one of CNY, EUR, GBP, INR, USD. Got: {v}")
        return v

    @field_validator("probability_tier")
    @classmethod
    def validate_tier(cls, v):
        if v not in {"High", "Medium", "Low"}:
            raise ValueError("probability_tier must be High, Medium, or Low")
        return v

    @field_validator("sales_stage")
    @classmethod
    def validate_stage(cls, v):
        valid = {"Prospect", "Qualified", "Proposal", "Negotiation", "Closed"}
        if v not in valid:
            raise ValueError(f"sales_stage must be one of {valid}")
        return v


class EnquiryResponse(EnquiryCreate):
    enquiry_id: str
    total_sales_value_overall_inr: Optional[float] = None
    total_sales_value_india_inr: Optional[float] = None
    fx_snapshot_date: Optional[date] = None
    probable_award_date: Optional[date] = None
    award_date_type: Optional[str] = None

    model_config = {"from_attributes": True}