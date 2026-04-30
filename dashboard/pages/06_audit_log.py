"""
06_audit_log.py
Permanent audit log of every override ever made.
Reads directly from SQLite via SQLAlchemy — no API call needed.
"""

import streamlit as st
import pandas as pd
import os
from dotenv import load_dotenv
from data.models import get_engine, get_session_factory, Override

load_dotenv()

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown("""
<div style="margin-bottom:1.5rem;">
    <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
        text-transform:uppercase; letter-spacing:0.15em;
        color:#F59E0B; margin-bottom:0.4rem;">⊞ Audit Log</div>
    <div style="font-family:'Outfit',sans-serif; font-size:1.6rem;
        font-weight:700; color:#E6EDF3; letter-spacing:-0.02em;
        line-height:1.1;">Override Audit Log</div>
    <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
        color:#7D8590; margin-top:0.4rem;">
        Permanent record of all analyst overrides. Cannot be deleted.
    </div>
</div>
""", unsafe_allow_html=True)

# ── Load data ─────────────────────────────────────────────────────────────────
try:
    engine    = get_engine(os.getenv("DB_PATH", "data/idss.db"))
    db        = get_session_factory(engine)()
    overrides = db.query(Override).order_by(Override.created_at.desc()).all()
    db.close()
except Exception as exc:
    st.markdown(f"""
    <div style="
        background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.3);
        border-left:3px solid #EF4444; border-radius:8px;
        padding:0.7rem 1rem;
        font-family:'DM Mono',monospace; font-size:0.78rem; color:#EF4444;
    ">Database error: {exc}</div>
    """, unsafe_allow_html=True)
    st.stop()

# ── Empty state ───────────────────────────────────────────────────────────────
if not overrides:
    st.markdown("""
    <div style="
        background:#161B22; border:1px solid #1C2128; border-radius:8px;
        padding:2.5rem; text-align:center;
    ">
        <div style="font-family:'DM Mono',monospace; font-size:0.8rem;
            color:#7D8590;">No overrides recorded yet.</div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ── Count badge ───────────────────────────────────────────────────────────────
st.markdown(f"""
<div style="
    background:#0D1117; border:1px solid #1C2128; border-radius:6px;
    padding:0.35rem 0.9rem; margin-bottom:1rem;
    display:inline-flex; align-items:center; gap:0.6rem;
">
    <span style="font-family:'DM Mono',monospace; font-size:0.68rem; color:#7D8590;">
        Total overrides
    </span>
    <span style="font-family:'DM Mono',monospace; font-size:0.8rem;
        font-weight:500; color:#F59E0B;">{len(overrides)}</span>
</div>
""", unsafe_allow_html=True)

# ── Table ─────────────────────────────────────────────────────────────────────
rows = [
    {
        "Override ID":   o.override_id,
        "Enquiry ID":    o.enquiry_id,
        "Prediction ID": o.prediction_id,
        "Field":         o.field_name,
        "Original":      o.original_value,
        "Override":      o.override_value,
        "Reason":        o.reason_text,
        "By":            o.overridden_by,
        "At":            str(o.created_at),
    }
    for o in overrides
]

df = pd.DataFrame(rows)
st.dataframe(df, use_container_width=True, hide_index=True)

# ── Per-analyst summary ───────────────────────────────────────────────────────
if len(overrides) >= 3:
    st.markdown("""
    <div style="border-top:1px solid #1C2128; margin:1.4rem 0 1rem 0;">
        <div style="font-family:'Outfit',sans-serif; font-size:0.9rem;
            font-weight:600; color:#E6EDF3; padding-top:1rem;
            letter-spacing:-0.01em;">By Analyst</div>
    </div>
    """, unsafe_allow_html=True)

    summary = (
        df.groupby("By")
          .agg(Count=("Override ID", "count"))
          .sort_values("Count", ascending=False)
          .reset_index()
    )

    col_w = min(4, len(summary))
    cols  = st.columns(col_w)
    for i, row in summary.iterrows():
        with cols[i % col_w]:
            st.markdown(f"""
            <div style="
                background:#161B22; border:1px solid #1C2128;
                border-left:3px solid #60A5FA; border-radius:8px;
                padding:0.7rem 1rem; margin-bottom:0.5rem;
            ">
                <div style="font-family:'DM Mono',monospace; font-size:0.68rem;
                    color:#7D8590; margin-bottom:0.2rem; text-transform:uppercase;
                    letter-spacing:0.06em;">{row['By'] or '—'}</div>
                <div style="font-family:'DM Mono',monospace; font-size:1.1rem;
                    font-weight:500; color:#60A5FA;">{row['Count']}</div>
            </div>
            """, unsafe_allow_html=True)