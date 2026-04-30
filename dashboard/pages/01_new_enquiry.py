"""
01_new_enquiry.py
New enquiry submission form.
Styled in the IDSS industrial dark theme.
Submits to POST /analyse and stores result in session_state.
"""

import streamlit as st
import httpx
import os
from datetime import date

API_URL = os.getenv("IDSS_API_BASE_URL", "http://localhost:8000")

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown("""
<div style="margin-bottom:1.5rem;">
    <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
        text-transform:uppercase; letter-spacing:0.15em;
        color:#F59E0B; margin-bottom:0.4rem;">○ New Enquiry</div>
    <div style="font-family:'Outfit',sans-serif; font-size:1.6rem;
        font-weight:700; color:#E6EDF3; letter-spacing:-0.02em;
        line-height:1.1;">Submit Project for Analysis</div>
    <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
        color:#7D8590; margin-top:0.4rem;">
        AI-powered cost, margin and risk estimation in under 6 seconds.
    </div>
</div>
""", unsafe_allow_html=True)


# ── Section label helper ──────────────────────────────────────────────────────
def section(title: str, subtitle: str = ""):
    sub = f"<div style='font-family:\"DM Mono\",monospace; font-size:0.68rem; color:#7D8590; margin-top:0.2rem;'>{subtitle}</div>" if subtitle else ""
    st.markdown(f"""
    <div style="
        border-top:1px solid #1C2128; padding-top:1.2rem; margin:1.5rem 0 1rem 0;
    ">
        <div style="font-family:'Outfit',sans-serif; font-size:1rem;
            font-weight:600; color:#E6EDF3; letter-spacing:-0.01em;">{title}</div>
        {sub}
    </div>
    """, unsafe_allow_html=True)


# ── Form ──────────────────────────────────────────────────────────────────────
with st.form("enquiry_form", border=False):

    # Project Details ──────────────────────────────────────────────────────────
    section("Project Details", "Core identification and classification fields")

    col1, col2 = st.columns(2)
    with col1:
        client_name = st.text_input(
            "Client Name *",
            placeholder="e.g. Reliance Industries Ltd",
        )
        product_category = st.selectbox("Product Category *", [
            "Cat_A_Valves", "Cat_B_Flanges", "Cat_C_Pipework",
            "Cat_D_Control_Systems", "Cat_E_Electrical",
            "Cat_F_Instrumentation", "Cat_G_Structural", "Cat_H_Mechanical",
        ])
        region = st.selectbox("Region *", [
            "North_India", "South_India", "East_India", "West_India",
            "Middle_East", "Southeast_Asia", "Europe", "Africa",
        ])
        sales_stage = st.selectbox("Sales Stage *", [
            "Prospect", "Qualified", "Proposal", "Negotiation", "Closed",
        ])
        channel = st.selectbox("Channel", [
            "Direct", "Agent", "Tender", "Framework", "Referral",
        ])

    with col2:
        enquiry_date           = st.date_input("Enquiry Date *", value=date.today())
        quote_date             = st.date_input("Quote Date *", value=date.today())
        expected_decision_date = st.date_input("Expected Decision Date", value=None)
        probability_tier       = st.selectbox("Probability Tier *", ["High", "Medium", "Low"])
        win_probability_pct    = st.slider("Win Probability %", 0, 100, 50)

    project_description = st.text_area(
        "Project Description *",
        height=130,
        placeholder=(
            "Describe the project scope, materials, quantities, region, "
            "applicable standards (ISO / ASME / BIS), deadlines and delivery terms..."
        ),
    )

    # Financial Details ────────────────────────────────────────────────────────
    section("Financial Details", "All monetary values — FX rates at time of enquiry")

    col3, col4 = st.columns(2)
    with col3:
        quoted_value              = st.number_input("Quoted Value *", min_value=0.0, value=1_000_000.0, step=50_000.0, format="%.0f")
        currency_overall          = st.selectbox("Currency (Overall)", ["INR", "USD", "EUR", "GBP", "CNY"])
        total_sales_value_overall = st.number_input("Total Sales Value (Overall)", min_value=0.0, value=1_000_000.0, step=50_000.0, format="%.0f")
        fx_rate_overall           = st.number_input("FX Rate (Overall → INR)", min_value=0.01, value=1.0, format="%.4f")

    with col4:
        currency_india          = st.selectbox("Currency (India)", ["INR", "USD", "EUR", "GBP", "CNY"])
        total_sales_value_india = st.number_input("Total Sales Value (India)", min_value=0.0, value=1_000_000.0, step=50_000.0, format="%.0f")
        fx_rate_india           = st.number_input("FX Rate (India → INR)", min_value=0.01, value=1.0, format="%.4f")
        india_share_pct         = st.slider("India Share %", 0, 100, 100)

    # Award Date ───────────────────────────────────────────────────────────────
    section("Award Date", "Provide PO date if confirmed, or likely award date for pipeline projects")

    col5, col6 = st.columns(2)
    with col5:
        po_date           = st.date_input("PO Date (if confirmed)", value=None)
    with col6:
        likely_award_date = st.date_input("Likely Award Date", value=None)

    # Submit ───────────────────────────────────────────────────────────────────
    st.markdown("<div style='margin-top:1.5rem;'></div>", unsafe_allow_html=True)
    submitted = st.form_submit_button("⚙  Analyse Project", use_container_width=True)


# ── Submission logic ──────────────────────────────────────────────────────────
if submitted:
    errors = []
    if not client_name.strip():
        errors.append("Client Name is required.")
    if not project_description.strip():
        errors.append("Project Description is required.")

    if errors:
        for e in errors:
            st.markdown(f"""
            <div style="
                background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.3);
                border-left:3px solid #EF4444; border-radius:8px;
                padding:0.6rem 1rem; margin-bottom:0.4rem;
                font-family:'DM Mono',monospace; font-size:0.78rem; color:#EF4444;
            ">⚠ {e}</div>
            """, unsafe_allow_html=True)
    else:
        payload = {
            "enquiry_date":              str(enquiry_date),
            "client_name":               client_name.strip(),
            "project_description":       project_description.strip(),
            "product_category":          product_category,
            "region":                    region,
            "sales_stage":               sales_stage,
            "channel":                   channel,
            "quoted_value":              quoted_value,
            "quote_date":                str(quote_date),
            "probability_tier":          probability_tier,
            "win_probability_pct":       win_probability_pct,
            "currency_overall":          currency_overall,
            "total_sales_value_overall": total_sales_value_overall,
            "fx_rate_overall":           fx_rate_overall,
            "currency_india":            currency_india,
            "total_sales_value_india":   total_sales_value_india,
            "fx_rate_india":             fx_rate_india,
            "india_share_pct":           india_share_pct,
        }
        if expected_decision_date:
            payload["expected_decision_date"] = str(expected_decision_date)
        if po_date:
            payload["po_date"] = str(po_date)
        if likely_award_date:
            payload["likely_award_date"] = str(likely_award_date)

        with st.spinner("Running analysis pipeline..."):
            try:
                resp = httpx.post(f"{API_URL}/analyse", json=payload, timeout=30)
                if resp.status_code == 200:
                    st.session_state["last_result"]  = resp.json()
                    st.session_state["last_payload"] = payload
                    st.markdown("""
                    <div style="
                        background:rgba(34,197,94,0.08); border:1px solid rgba(34,197,94,0.3);
                        border-left:3px solid #22C55E; border-radius:8px;
                        padding:0.7rem 1rem; margin-top:0.8rem;
                        font-family:'DM Mono',monospace; font-size:0.78rem; color:#22C55E;
                    ">✓ Analysis complete — navigate to Results to view predictions.</div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style="
                        background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.3);
                        border-left:3px solid #EF4444; border-radius:8px;
                        padding:0.7rem 1rem; margin-top:0.8rem;
                        font-family:'DM Mono',monospace; font-size:0.78rem; color:#EF4444;
                    ">API error {resp.status_code}: {resp.text[:200]}</div>
                    """, unsafe_allow_html=True)
            except Exception as exc:
                st.markdown(f"""
                <div style="
                    background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.3);
                    border-left:3px solid #EF4444; border-radius:8px;
                    padding:0.7rem 1rem; margin-top:0.8rem;
                    font-family:'DM Mono',monospace; font-size:0.78rem; color:#EF4444;
                ">Could not reach API: {exc}</div>
                """, unsafe_allow_html=True)