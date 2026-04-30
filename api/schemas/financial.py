from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import date


VALID_CURRENCIES = {"CNY", "EUR", "GBP", "INR", "USD"}


class MultiCurrencyValue(BaseModel):
    amount: float = Field(..., description="Value in original currency")
    currency: str = Field(..., description="One of CNY, EUR, GBP, INR, USD")
    fx_rate_to_inr: float = Field(..., gt=0)
    amount_inr: Optional[float] = None

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v):
        if v not in VALID_CURRENCIES:
            raise ValueError(f"Invalid currency: {v}")
        return v

    def compute_inr(self) -> float:
        self.amount_inr = self.amount * self.fx_rate_to_inr
        return self.amount_inr


class FxSnapshot(BaseModel):
    currency_from: str
    currency_to: str = "INR"
    rate: float = Field(..., gt=0)
    snapshot_date: date
    source: str = "manual"

    @field_validator("currency_from", "currency_to")
    @classmethod
    def validate_currency(cls, v):
        if v not in VALID_CURRENCIES:
            raise ValueError(f"Invalid currency: {v}")
        return v


class IndiaShareValidation(BaseModel):
    total_sales_value_overall_inr: float
    total_sales_value_india_inr: float
    stored_india_share_pct: float

    def computed_share(self) -> float:
        if self.total_sales_value_overall_inr == 0:
            return 0.0
        return (self.total_sales_value_india_inr / self.total_sales_value_overall_inr) * 100

    def has_mismatch(self, tolerance: float = 1.0) -> bool:
        return abs(self.computed_share() - self.stored_india_share_pct) > tolerance