from sqlalchemy import (
    Column, String, Float, Integer, Text, Date, DateTime,
    Boolean, ForeignKey, create_engine, event
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.sql import func
import datetime

Base = declarative_base()


class Enquiry(Base):
    __tablename__ = "enquiries"

    enquiry_id = Column(String, primary_key=True)  # ENQ-YYYY-NNNN
    enquiry_date = Column(Date, nullable=False)
    client_name = Column(String, nullable=False)
    project_description = Column(Text, nullable=False)
    product_category = Column(String, nullable=False)
    region = Column(String, nullable=False)
    sales_stage = Column(String, nullable=False)
    channel = Column(String, nullable=True)
    quoted_value = Column(Float, nullable=False)
    quote_date = Column(Date, nullable=False)
    expected_decision_date = Column(Date, nullable=True)
    probability_tier = Column(String, nullable=False)  # High/Medium/Low
    win_probability_pct = Column(Float, nullable=False)  # 0-100

    # Financial fields
    total_sales_value_overall = Column(Float, nullable=True)
    currency_overall = Column(String, nullable=True)  # CNY/EUR/GBP/INR/USD
    total_sales_value_india = Column(Float, nullable=True)
    currency_india = Column(String, nullable=True)
    fx_rate_overall = Column(Float, nullable=True)
    india_share_pct = Column(Float, nullable=True)  # 0-100
    fx_rate_india = Column(Float, nullable=True)

    # Computed INR fields (derived on ingestion)
    total_sales_value_overall_inr = Column(Float, nullable=True)
    total_sales_value_india_inr = Column(Float, nullable=True)
    fx_snapshot_date = Column(Date, nullable=True)

    # Award date fields
    po_date = Column(Date, nullable=True)
    likely_award_date = Column(Date, nullable=True)
    probable_award_date = Column(Date, nullable=True)
    award_date_type = Column(String, nullable=True)  # po_confirmed / likely

    # Extended fields (columns U-AB, pending from Tasmay)
    extended_fields_json = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    predictions = relationship("Prediction", back_populates="enquiry")
    overrides = relationship("Override", back_populates="enquiry")
    flags = relationship("DataQualityFlag", back_populates="enquiry")


class Analogue(Base):
    __tablename__ = "analogues"

    enquiry_id = Column(String, primary_key=True)
    enquiry_date = Column(Date, nullable=True)
    client_name = Column(String, nullable=True)
    project_description = Column(Text, nullable=True)
    product_category = Column(String, nullable=True)
    region = Column(String, nullable=True)
    sales_stage = Column(String, nullable=True)
    channel = Column(String, nullable=True)
    quoted_value = Column(Float, nullable=True)
    quote_date = Column(Date, nullable=True)
    expected_decision_date = Column(Date, nullable=True)
    probability_tier = Column(String, nullable=True)
    win_probability_pct = Column(Float, nullable=True)

    # Financial
    total_sales_value_overall = Column(Float, nullable=True)
    currency_overall = Column(String, nullable=True)
    total_sales_value_india = Column(Float, nullable=True)
    currency_india = Column(String, nullable=True)
    fx_rate_overall = Column(Float, nullable=True)
    india_share_pct = Column(Float, nullable=True)
    fx_rate_india = Column(Float, nullable=True)
    total_sales_value_overall_inr = Column(Float, nullable=True)
    total_sales_value_india_inr = Column(Float, nullable=True)
    fx_snapshot_date = Column(Date, nullable=True)

    # Award date
    po_date = Column(Date, nullable=True)
    likely_award_date = Column(Date, nullable=True)
    probable_award_date = Column(Date, nullable=True)
    award_date_type = Column(String, nullable=True)

    # NLP features
    complexity_score = Column(Integer, nullable=True)  # 1-5
    scope_change_flag = Column(Boolean, default=False)
    sector = Column(String, nullable=True)
    client_type = Column(String, nullable=True)

    # Outcome fields (ground truth for training)
    actual_cost_inr = Column(Float, nullable=True)
    actual_margin_pct = Column(Float, nullable=True)
    project_outcome = Column(String, nullable=True)  # profit/loss/breakeven
    project_duration_days = Column(Integer, nullable=True)
    milestone_actuals_json = Column(Text, nullable=True)

    # FAISS embedding (stored as JSON list)
    embedding_json = Column(Text, nullable=True)

    created_at = Column(DateTime, default=func.now())


class Prediction(Base):
    __tablename__ = "predictions"

    prediction_id = Column(String, primary_key=True)  # PRD-YYYY-NNNN
    enquiry_id = Column(String, ForeignKey("enquiries.enquiry_id"), nullable=False)
    model_version = Column(String, nullable=False, default="v1")

    # M1 Cost outputs
    m1_cost_inr_p10 = Column(Float, nullable=True)
    m1_cost_inr_p50 = Column(Float, nullable=True)
    m1_cost_inr_p90 = Column(Float, nullable=True)
    m1_cost_materials_inr = Column(Float, nullable=True)
    m1_cost_labour_inr = Column(Float, nullable=True)
    m1_cost_logistics_inr = Column(Float, nullable=True)
    m1_cost_overhead_inr = Column(Float, nullable=True)

    # M2 Cash flow outputs
    m2_cashflow_json = Column(Text, nullable=True)
    m2_wc_warning = Column(Integer, default=0)  # 0 or 1
    m2_award_date_type = Column(String, nullable=True)

    # M3 Margin outputs
    m3_margin_p10 = Column(Float, nullable=True)
    m3_margin_p50 = Column(Float, nullable=True)
    m3_margin_p90 = Column(Float, nullable=True)
    m3_margin_india_p50 = Column(Float, nullable=True)

    # M4 Risk outputs
    m4_loss_probability = Column(Float, nullable=True)
    m4_risk_label = Column(String, nullable=True)  # Low/Medium/High

    # Explainability
    shap_top3_json = Column(Text, nullable=True)
    shap_full_json = Column(Text, nullable=True)

    # Pipeline metadata
    analogue_ids_json = Column(Text, nullable=True)
    fallback_flags_json = Column(Text, nullable=True)
    runtime_seconds = Column(Float, nullable=True)
    created_at = Column(DateTime, default=func.now())

    # Relationships
    enquiry = relationship("Enquiry", back_populates="predictions")
    overrides = relationship("Override", back_populates="prediction")


class Override(Base):
    __tablename__ = "overrides"

    override_id = Column(String, primary_key=True)
    enquiry_id = Column(String, ForeignKey("enquiries.enquiry_id"), nullable=False)
    prediction_id = Column(String, ForeignKey("predictions.prediction_id"), nullable=False)
    field_name = Column(String, nullable=False)
    original_value = Column(String, nullable=True)
    override_value = Column(String, nullable=False)
    reason_text = Column(Text, nullable=False)  # min 20 chars enforced in UI
    overridden_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=func.now())

    enquiry = relationship("Enquiry", back_populates="overrides")
    prediction = relationship("Prediction", back_populates="overrides")


class DataQualityFlag(Base):
    __tablename__ = "data_quality_flags"

    flag_id = Column(String, primary_key=True)
    enquiry_id = Column(String, ForeignKey("enquiries.enquiry_id"), nullable=False)
    flag_type = Column(String, nullable=False)
    # Types: india_share_mismatch, missing_quote_date, missing_decision_date,
    #        fx_rate_zero, award_date_unresolvable, win_prob_out_of_range,
    #        negative_quoted_value
    flag_detail = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())

    enquiry = relationship("Enquiry", back_populates="flags")


class ModelAlert(Base):
    __tablename__ = "model_alerts"

    alert_id = Column(String, primary_key=True)
    model_name = Column(String, nullable=False)  # m1_cost, m2_cashflow, etc.
    model_version = Column(String, nullable=False)
    alert_type = Column(String, nullable=False)  # mape_breach, auc_breach
    launch_metric = Column(Float, nullable=True)
    current_metric = Column(Float, nullable=True)
    threshold = Column(Float, nullable=True)
    resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())


class FxRate(Base):
    __tablename__ = "fx_rates"

    fx_rate_id = Column(String, primary_key=True)
    currency_from = Column(String, nullable=False)
    currency_to = Column(String, nullable=False, default="INR")
    rate = Column(Float, nullable=False)
    snapshot_date = Column(Date, nullable=False)
    source = Column(String, nullable=False)  # xlsx_import / manual
    created_at = Column(DateTime, default=func.now())


def get_engine(db_path: str = "data/idss.db"):
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False}
    )
    # Enable WAL mode for better concurrent read performance
    @event.listens_for(engine, "connect")
    def set_wal_mode(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    return engine


def get_session_factory(engine):
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)