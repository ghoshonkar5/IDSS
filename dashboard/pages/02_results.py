"""
02_results.py
Analysis results dashboard.
Shows cost / margin / risk / cash flow / analogues gated by role.
"""

import streamlit as st
import pandas as pd
from dashboard.components.currency_display import format_inr, show_dual_currency
from dashboard.components.cashflow_chart import show_cashflow_chart
from dashboard.components.shap_display import show_shap
from dashboard.components.role_gate import get_role

role = get_role()

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown("""
<div style="margin-bottom:1.5rem;">
    <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
        text-transform:uppercase; letter-spacing:0.15em;
        color:#F59E0B; margin-bottom:0.4rem;">◈ Results</div>
    <div style="font-family:'Outfit',sans-serif; font-size:1.6rem;
        font-weight:700; color:#E6EDF3; letter-spacing:-0.02em;
        line-height:1.1;">Analysis Results</div>
</div>
""", unsafe_allow_html=True)

# ── Guard ─────────────────────────────────────────────────────────────────────
if "last_result" not in st.session_state:
    st.markdown("""
    <div style="
        background:#161B22; border:1px solid #1C2128;
        border-left:3px solid #60A5FA; border-radius:8px;
        padding:1.2rem 1.4rem; margin-top:1rem;
        font-family:'DM Mono',monospace; font-size:0.8rem; color:#7D8590;
    ">No results yet — submit an enquiry from the New Enquiry page.</div>
    """, unsafe_allow_html=True)
    st.stop()

r      = st.session_state["last_result"]
cost   = r.get("cost", {})
margin = r.get("margin", {})
risk   = r.get("risk", {})

# ── Meta strip ────────────────────────────────────────────────────────────────
pred_id  = r.get("prediction_id", "—")
model_v  = r.get("model_version", "—")
runtime  = r.get("runtime_seconds", 0)

st.markdown(f"""
<div style="
    background:#0D1117; border:1px solid #1C2128; border-radius:6px;
    padding:0.4rem 0.9rem; margin-bottom:0.8rem;
    display:flex; align-items:center; gap:1.5rem; flex-wrap:wrap;
">
    <span style="font-family:'DM Mono',monospace; font-size:0.68rem; color:#7D8590;">
        ID <strong style="color:#E6EDF3;">{pred_id}</strong>
    </span>
    <span style="font-family:'DM Mono',monospace; font-size:0.68rem; color:#7D8590;">
        Model <strong style="color:#E6EDF3;">{model_v}</strong>
    </span>
    <span style="font-family:'DM Mono',monospace; font-size:0.68rem; color:#7D8590;">
        Runtime <strong style="color:#F59E0B;">{runtime:.2f}s</strong>
    </span>
</div>
""", unsafe_allow_html=True)

# ── Fallback flags ────────────────────────────────────────────────────────────
if r.get("fallback_flags"):
    flags = ", ".join(r["fallback_flags"])
    st.markdown(f"""
    <div style="
        background:rgba(245,158,11,0.07); border:1px solid rgba(245,158,11,0.25);
        border-left:3px solid #F59E0B; border-radius:8px;
        padding:0.6rem 1rem; margin-bottom:1rem;
        font-family:'DM Mono',monospace; font-size:0.72rem; color:#F59E0B;
    ">⚠ Fallback flags active: {flags}</div>
    """, unsafe_allow_html=True)

# ── Cost / Margin / Risk ──────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)

# Cost -------------------------------------------------------------------------
with col1:
    st.markdown("""
    <div style="font-family:'Outfit',sans-serif; font-size:0.95rem;
        font-weight:600; color:#E6EDF3; margin-bottom:0.8rem;
        letter-spacing:-0.01em;">Cost Estimate</div>
    """, unsafe_allow_html=True)

    for label, key, accent in [
        ("P50 — Most Likely", "total_p50_inr", True),
        ("P10 — Optimistic",  "total_p10_inr", False),
        ("P90 — Pessimistic", "total_p90_inr", False),
    ]:
        border = "#F59E0B" if accent else "#30363D"
        value  = format_inr(cost.get(key))
        st.markdown(f"""
        <div style="
            background:#161B22; border:1px solid #1C2128;
            border-left:3px solid {border}; border-radius:8px;
            padding:0.7rem 1rem; margin-bottom:0.45rem;
        ">
            <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
                text-transform:uppercase; letter-spacing:0.08em;
                color:#7D8590; margin-bottom:0.2rem;">{label}</div>
            <div style="font-family:'DM Mono',monospace; font-size:1.2rem;
                font-weight:500; color:#F59E0B;">{value}</div>
        </div>
        """, unsafe_allow_html=True)

    if role in ("engineering", "admin"):
        st.markdown("""
        <div style="border-top:1px solid #1C2128; margin:0.8rem 0 0.6rem 0;">
            <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
                text-transform:uppercase; letter-spacing:0.1em;
                color:#7D8590; padding-top:0.6rem;">Component Breakdown</div>
        </div>
        """, unsafe_allow_html=True)
        for label, key in [
            ("Materials",  "materials_inr"),
            ("Labour",     "labour_inr"),
            ("Logistics",  "logistics_inr"),
            ("Overhead",   "overhead_inr"),
        ]:
            value = format_inr(cost.get(key))
            st.markdown(f"""
            <div style="
                background:#0D1117; border:1px solid #1C2128; border-radius:6px;
                padding:0.5rem 0.9rem; margin-bottom:0.35rem;
                display:flex; justify-content:space-between; align-items:center;
            ">
                <span style="font-family:'DM Mono',monospace; font-size:0.7rem;
                    color:#7D8590;">{label}</span>
                <span style="font-family:'DM Mono',monospace; font-size:0.8rem;
                    font-weight:500; color:#E6EDF3;">{value}</span>
            </div>
            """, unsafe_allow_html=True)

# Margin -----------------------------------------------------------------------
with col2:
    st.markdown("""
    <div style="font-family:'Outfit',sans-serif; font-size:0.95rem;
        font-weight:600; color:#E6EDF3; margin-bottom:0.8rem;
        letter-spacing:-0.01em;">Margin Forecast</div>
    """, unsafe_allow_html=True)

    for label, key, accent in [
        ("P50 — Most Likely", "margin_p50",       True),
        ("P10 — Optimistic",  "margin_p10",       False),
        ("P90 — Pessimistic", "margin_p90",       False),
        ("India P50",         "margin_india_p50", False),
    ]:
        border = "#F59E0B" if accent else "#30363D"
        value  = f"{margin.get(key, 0):.1f}%"
        st.markdown(f"""
        <div style="
            background:#161B22; border:1px solid #1C2128;
            border-left:3px solid {border}; border-radius:8px;
            padding:0.7rem 1rem; margin-bottom:0.45rem;
        ">
            <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
                text-transform:uppercase; letter-spacing:0.08em;
                color:#7D8590; margin-bottom:0.2rem;">{label}</div>
            <div style="font-family:'DM Mono',monospace; font-size:1.2rem;
                font-weight:500; color:#F59E0B;">{value}</div>
        </div>
        """, unsafe_allow_html=True)

# Risk / SHAP ------------------------------------------------------------------
with col3:
    show_shap(
        top3_drivers=r.get("shap", {}).get("top3_drivers"),
        full_shap_json=r.get("shap", {}).get("full_shap_json"),
        loss_probability=risk.get("loss_probability"),
        risk_label=risk.get("risk_label"),
    )

# ── Cash Flow ─────────────────────────────────────────────────────────────────
st.markdown("""
<div style="border-top:1px solid #1C2128; margin:1.5rem 0 1.2rem 0;"></div>
""", unsafe_allow_html=True)

show_cashflow_chart(
    cashflow_json=r.get("cash_flow"),
    wc_warning=r.get("wc_warning", False),
    award_date_type=r.get("award_date_type", "likely"),
)

# ── Analogues (engineering / admin only) ─────────────────────────────────────
if role in ("engineering", "admin") and r.get("analogues"):
    st.markdown("""
    <div style="border-top:1px solid #1C2128; margin:1.5rem 0 1rem 0;">
        <div style="font-family:'Outfit',sans-serif; font-size:0.95rem;
            font-weight:600; color:#E6EDF3; padding-top:1rem;
            letter-spacing:-0.01em;">Top Analogues Used</div>
    </div>
    """, unsafe_allow_html=True)

    df   = pd.DataFrame(r["analogues"])
    cols = [
        "enquiry_id", "product_category", "region",
        "actual_cost_inr", "actual_margin_pct",
        "project_outcome", "similarity_score",
    ]
    st.dataframe(
        df[[c for c in cols if c in df.columns]],
        use_container_width=True,
        hide_index=True,
    )