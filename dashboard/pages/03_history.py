"""
03_history.py
Paginated enquiry history with filters.
"""

import streamlit as st
import httpx
import os
import pandas as pd

API_URL = os.getenv("IDSS_API_BASE_URL", "http://localhost:8000")

# ── Page header ───────────────────────────────────────────────────────────────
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
st.markdown("""
<div style="font-family:'DM Mono',monospace; font-size:0.68rem;
    text-transform:uppercase; letter-spacing:0.1em;
    color:#7D8590; margin-bottom:0.6rem;">Filters</div>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)
with col1:
    stage = st.selectbox(
        "Sales Stage",
        ["All", "Prospect", "Qualified", "Proposal", "Negotiation", "Closed"],
        label_visibility="collapsed",
    )
with col2:
    date_from = st.date_input("From", value=None, label_visibility="collapsed")
with col3:
    date_to = st.date_input("To", value=None, label_visibility="collapsed")

st.markdown("""
<div style="display:flex; gap:1rem; margin-bottom:0.5rem;">
    <span style="font-family:'DM Mono',monospace; font-size:0.65rem; color:#7D8590;">
        Stage filter &nbsp;·&nbsp; Date from &nbsp;·&nbsp; Date to
    </span>
</div>
""", unsafe_allow_html=True)

# ── Fetch ─────────────────────────────────────────────────────────────────────
params: dict = {"page": 1, "page_size": 50}
if stage != "All":
    params["sales_stage"] = stage
if date_from:
    params["date_from"] = str(date_from)
if date_to:
    params["date_to"] = str(date_to)

try:
    resp = httpx.get(f"{API_URL}/history", params=params, timeout=10)

    if resp.status_code != 200:
        st.markdown(f"""
        <div style="
            background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.3);
            border-left:3px solid #EF4444; border-radius:8px;
            padding:0.7rem 1rem;
            font-family:'DM Mono',monospace; font-size:0.78rem; color:#EF4444;
        ">API error {resp.status_code}</div>
        """, unsafe_allow_html=True)
        st.stop()

    data    = resp.json()
    total   = data.get("total", 0)
    records = data.get("records", [])

    # Record count badge
    st.markdown(f"""
    <div style="
        background:#0D1117; border:1px solid #1C2128; border-radius:6px;
        padding:0.35rem 0.9rem; margin-bottom:1rem;
        display:inline-flex; align-items:center; gap:0.6rem;
    ">
        <span style="font-family:'DM Mono',monospace; font-size:0.68rem; color:#7D8590;">
            Total records
        </span>
        <span style="font-family:'DM Mono',monospace; font-size:0.8rem;
            font-weight:500; color:#F59E0B;">{total}</span>
    </div>
    """, unsafe_allow_html=True)

    if not records:
        st.markdown("""
        <div style="
            background:#161B22; border:1px solid #1C2128; border-radius:8px;
            padding:2rem; text-align:center;
            font-family:'DM Mono',monospace; font-size:0.8rem; color:#7D8590;
        ">No records match the current filters.</div>
        """, unsafe_allow_html=True)
    else:
        df = pd.DataFrame(records)

        # Preferred column order — show what exists
        preferred = [
            "enquiry_id", "enquiry_date", "client_name",
            "product_category", "region", "sales_stage",
            "quoted_value", "currency_overall",
            "win_probability_pct", "probability_tier",
        ]
        display_cols = [c for c in preferred if c in df.columns]
        remaining    = [c for c in df.columns if c not in display_cols]
        df = df[display_cols + remaining]

        st.dataframe(df, use_container_width=True, hide_index=True)

except Exception as exc:
    st.markdown(f"""
    <div style="
        background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.3);
        border-left:3px solid #EF4444; border-radius:8px;
        padding:0.7rem 1rem;
        font-family:'DM Mono',monospace; font-size:0.78rem; color:#EF4444;
    ">Could not reach API: {exc}</div>
    """, unsafe_allow_html=True)