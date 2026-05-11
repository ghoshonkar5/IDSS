"""
03_history.py
Paginated enquiry history with View Results option.
"""

import streamlit as st
import httpx
import os
import pandas as pd
from sqlalchemy.orm import Session
from data.models import get_engine, get_session_factory, Prediction
from dotenv import load_dotenv
load_dotenv()

API_URL = os.getenv("IDSS_API_BASE_URL", "http://localhost:8000")

st.markdown("""
<div style="margin-bottom:1.5rem;">
    <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
        text-transform:uppercase; letter-spacing:0.15em;
        color:#F59E0B; margin-bottom:0.4rem;">≡ History</div>
    <div style="font-family:'Outfit',sans-serif; font-size:1.6rem;
        font-weight:700; color:#E6EDF3; letter-spacing:-0.02em;
        line-height:1.1;">Enquiry History</div>
    <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
        color:#7D8590; margin-top:0.4rem;">All past submissions with outcomes and predictions.</div>
</div>
""", unsafe_allow_html=True)

# ── Filters ───────────────────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)
with col1:
    stage = st.selectbox("Sales Stage",
        ["All","Prospect","Qualified","Proposal","Negotiation","Closed"],
        label_visibility="collapsed")
with col2:
    date_from = st.date_input("From", value=None, label_visibility="collapsed")
with col3:
    date_to = st.date_input("To", value=None, label_visibility="collapsed")

# ── Fetch history ─────────────────────────────────────────────────────────────
params = {"page": 1, "page_size": 50}
if stage != "All":       params["sales_stage"] = stage
if date_from:            params["date_from"] = str(date_from)
if date_to:              params["date_to"] = str(date_to)

try:
    resp = httpx.get(f"{API_URL}/history", params=params, timeout=10)
    if resp.status_code != 200:
        st.error(f"API error {resp.status_code}")
        st.stop()

    data    = resp.json()
    total   = data.get("total", 0)
    records = data.get("records", [])

    st.markdown(f"""
    <div style="background:#0D1117; border:1px solid #1C2128; border-radius:6px;
        padding:0.35rem 0.9rem; margin-bottom:1rem; display:inline-flex;
        align-items:center; gap:0.6rem;">
        <span style="font-family:'DM Mono',monospace; font-size:0.68rem; color:#7D8590;">
            Total records</span>
        <span style="font-family:'DM Mono',monospace; font-size:0.8rem;
            font-weight:500; color:#F59E0B;">{total}</span>
    </div>
    """, unsafe_allow_html=True)

    if not records:
        st.markdown("""
        <div style="background:#161B22; border:1px solid #1C2128; border-radius:8px;
            padding:2rem; text-align:center;
            font-family:'DM Mono',monospace; font-size:0.8rem; color:#7D8590;">
            No records found. Submit an enquiry from the New Enquiry page.</div>
        """, unsafe_allow_html=True)
    else:
        # Load predictions from DB for all enquiry IDs
        engine = get_engine(os.getenv("DB_PATH", "data/idss.db"))
        db     = get_session_factory(engine)()
        enq_ids = [r["enquiry_id"] for r in records]
        preds   = db.query(Prediction).filter(
            Prediction.enquiry_id.in_(enq_ids)
        ).all()
        pred_map = {p.enquiry_id: p for p in preds}
        db.close()

        # Render each record as a card with View Results button
        for rec in records:
            eid  = rec["enquiry_id"]
            pred = pred_map.get(eid)

            col_a, col_b, col_c, col_d, col_e = st.columns([2, 2, 2, 2, 1])
            with col_a:
                st.markdown(f"""
                <div style="font-family:'DM Mono',monospace; font-size:0.72rem;
                    color:#F59E0B;">{eid}</div>
                <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
                    color:#7D8590;">{rec.get('client_name','—')}</div>
                """, unsafe_allow_html=True)
            with col_b:
                st.markdown(f"""
                <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
                    color:#E6EDF3;">{rec.get('sales_stage','—')}</div>
                <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
                    color:#7D8590;">{rec.get('enquiry_date','—')}</div>
                """, unsafe_allow_html=True)
            with col_c:
                quoted = rec.get('quoted_value')
                quoted_str = f"₹{quoted:,.0f}" if quoted else "—"
                st.markdown(f"""
                <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
                    color:#E6EDF3;">{quoted_str}</div>
                <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
                    color:#7D8590;">Quoted value</div>
                """, unsafe_allow_html=True)
            with col_d:
                if pred:
                    p50 = pred.m1_cost_inr_p50
                    m50 = pred.m3_margin_p50
                    risk = pred.m4_risk_label or "—"
                    p50_str = f"₹{p50:,.0f}" if p50 else "—"
                    m50_str = f"{m50:.1f}%" if m50 else "—"
                    st.markdown(f"""
                    <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
                        color:#60A5FA;">Cost P50: {p50_str}</div>
                    <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
                        color:#7D8590;">Margin: {m50_str} · Risk: {risk}</div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown("""
                    <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
                        color:#7D8590;">No prediction saved</div>
                    """, unsafe_allow_html=True)
            with col_e:
                if pred and st.button("View", key=f"view_{eid}"):
                    # Reconstruct result dict from saved prediction
                    import json as _json
                    def safe_list(s):
                        try: return _json.loads(s.replace("'", '"'))
                        except: return []

                    st.session_state["last_result"] = {
                        "prediction_id": pred.prediction_id,
                        "enquiry_id":    eid,
                        "model_version": pred.model_version,
                        "cost": {
                            "total_p10_inr":  pred.m1_cost_inr_p10,
                            "total_p50_inr":  pred.m1_cost_inr_p50,
                            "total_p90_inr":  pred.m1_cost_inr_p90,
                            "materials_inr":  pred.m1_cost_materials_inr,
                            "labour_inr":     pred.m1_cost_labour_inr,
                            "logistics_inr":  pred.m1_cost_logistics_inr,
                            "overhead_inr":   pred.m1_cost_overhead_inr,
                        },
                        "cash_flow": (lambda s: __import__('ast').literal_eval(s) if s and len(s) > 2 else [])(pred.m2_cashflow_json or "[]"),
                        "wc_warning": bool(pred.m2_wc_warning),
                        "margin": {
                            "margin_p10":       pred.m3_margin_p10,
                            "margin_p50":       pred.m3_margin_p50,
                            "margin_p90":       pred.m3_margin_p90,
                            "margin_india_p50": pred.m3_margin_india_p50,
                        },
                        "risk": {
                            "loss_probability": pred.m4_loss_probability,
                            "risk_label":       pred.m4_risk_label,
                        },
                        "shap": {
                            "top3_drivers":  safe_list(pred.shap_top3_json or "[]"),
                            "full_shap_json": None,
                        },
                        "analogues":      [],
                        "fallback_flags": safe_list(pred.fallback_flags_json or "[]"),
                        "runtime_seconds": pred.runtime_seconds,
                    }
                    st.session_state["current_page"] = "Results"
                    st.rerun()



            st.markdown("""
            <div style="border-top:1px solid #1C2128; margin:0.4rem 0;"></div>
            """, unsafe_allow_html=True)

except Exception as exc:
    st.error(f"Could not reach API: {exc}")