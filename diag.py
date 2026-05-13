import sys
sys.path.insert(0, 'D:\\idss')

from types import SimpleNamespace
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

engine = create_engine('sqlite:///data/idss.db')
Session = sessionmaker(bind=engine)
db = Session()

enquiry = SimpleNamespace(
    project_description="Design, supply and installation of high-voltage electrical distribution system for underground mining facility in Jharkhand. High complexity scope with ATEX certification required. Includes scope change for additional substations identified during site survey. Compliance with IEC 60079 mandatory. INR billing. Delivery 26 weeks.",
    product_category="Cat_E_Electrical",
    region="East_India",
    sales_stage="Proposal",
    channel="Direct",
    quoted_value=18000000,
    quote_date=date.today(),
    enquiry_date=date.today(),
    probability_tier="High",
    win_probability_pct=68.0,
    currency_overall="INR",
    currency_india="INR",
    total_sales_value_overall=18000000,
    total_sales_value_india=18000000,
    total_sales_value_overall_inr=18000000,
    total_sales_value_india_inr=18000000,
    fx_rate_overall=1.0,
    fx_rate_india=1.0,
    india_share_pct=100.0,
    po_date=None,
    likely_award_date=None,
    expected_decision_date=None,
)

from pipeline.run import run_pipeline
result = run_pipeline(enquiry=enquiry, db=db)

print("=== COST ===")
print(result['cost'])
print("=== MARGIN ===")
print(result['margin'])
print("=== RISK ===")
print(result['risk'])
print("=== FLAGS ===")
print(result['fallback_flags'])