"""
07_admin.py
Admin panel — API health, model alerts, data quality flags, FAISS rebuild.
Admin role only (enforced in app.py nav — display gate only).
"""

import streamlit as st
import pandas as pd
import httpx
import os
import subprocess
from dotenv import load_dotenv
from data.models import get_engine, get_session_factory, ModelAlert, DataQualityFlag

load_dotenv()

API_URL = os.getenv("IDSS_API_BASE_URL", "http://localhost:8000")

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown("""
<div style="margin-bottom:1.5rem;">
    <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
        text-transform:uppercase; letter-spacing:0.15em;
        color:#F59E0B; margin-bottom:0.4rem;">⚙ Admin</div>
    <div style="font-family:'Outfit',sans-serif; font-size:1.6rem;
        font-weight:700; color:#E6EDF3; letter-spacing:-0.02em;
        line-height:1.1;">Admin Panel</div>
    <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
        color:#7D8590; margin-top:0.4rem;">
        System health · Model alerts · Data quality · Index management
    </div>
</div>
""", unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────
def section_header(title: str):
    st.markdown(f"""
    <div style="border-top:1px solid #1C2128; padding-top:1.1rem; margin:1.4rem 0 0.9rem 0;">
        <div style="font-family:'Outfit',sans-serif; font-size:0.95rem;
            font-weight:600; color:#E6EDF3; letter-spacing:-0.01em;">{title}</div>
    </div>
    """, unsafe_allow_html=True)


def status_card(label: str, value: str, color: str = "#F59E0B"):
    st.markdown(f"""
    <div style="
        background:#161B22; border:1px solid #1C2128;
        border-left:3px solid {color}; border-radius:8px;
        padding:0.8rem 1rem;
    ">
        <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
            text-transform:uppercase; letter-spacing:0.08em;
            color:#7D8590; margin-bottom:0.3rem;">{label}</div>
        <div style="font-family:'DM Mono',monospace; font-size:1.15rem;
            font-weight:500; color:{color};">{value}</div>
    </div>
    """, unsafe_allow_html=True)


def ok_strip(text: str):
    st.markdown(f"""
    <div style="
        background:rgba(34,197,94,0.08); border:1px solid rgba(34,197,94,0.25);
        border-left:3px solid #22C55E; border-radius:8px;
        padding:0.55rem 1rem;
        font-family:'DM Mono',monospace; font-size:0.75rem; color:#22C55E;
    ">✓ {text}</div>
    """, unsafe_allow_html=True)


def err_strip(text: str):
    st.markdown(f"""
    <div style="
        background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.25);
        border-left:3px solid #EF4444; border-radius:8px;
        padding:0.55rem 1rem;
        font-family:'DM Mono',monospace; font-size:0.75rem; color:#EF4444;
    ">⚠ {text}</div>
    """, unsafe_allow_html=True)


# ── DB connection ─────────────────────────────────────────────────────────────
try:
    engine = get_engine(os.getenv("DB_PATH", "data/idss.db"))
    db     = get_session_factory(engine)()
except Exception as exc:
    err_strip(f"Database connection failed: {exc}")
    st.stop()


# ── 1. API Health ─────────────────────────────────────────────────────────────
section_header("API Health")

try:
    resp = httpx.get(f"{API_URL}/health", timeout=5)
    h    = resp.json()

    status      = h.get("status", "unknown").upper()
    model_ver   = h.get("model_version", "—")
    faiss_size  = h.get("faiss_index_size", 0)
    status_color = "#22C55E" if status == "OK" else "#EF4444"

    c1, c2, c3 = st.columns(3)
    with c1: status_card("API Status",    status,           status_color)
    with c2: status_card("Model Version", model_ver,        "#60A5FA")
    with c3: status_card("FAISS Vectors", str(faiss_size),  "#F59E0B")

except Exception as exc:
    err_strip(f"Cannot reach API — {exc}")


# ── 2. Model Alerts ───────────────────────────────────────────────────────────
section_header("Model Alerts")

try:
    alerts = db.query(ModelAlert).filter(ModelAlert.resolved == False).all()

    if not alerts:
        ok_strip("No active model alerts.")
    else:
        st.markdown(f"""
        <div style="
            background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.25);
            border-left:3px solid #EF4444; border-radius:8px;
            padding:0.55rem 1rem; margin-bottom:0.8rem;
            font-family:'DM Mono',monospace; font-size:0.72rem; color:#EF4444;
        ">⚠ {len(alerts)} active alert{'s' if len(alerts) > 1 else ''} — model accuracy below threshold</div>
        """, unsafe_allow_html=True)

        rows = [
            {
                "Model":     a.model_name,
                "Type":      a.alert_type,
                "Current":   a.current_metric,
                "Threshold": a.threshold,
                "Created":   str(a.created_at),
            }
            for a in alerts
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

except Exception as exc:
    err_strip(f"Could not load model alerts: {exc}")


# ── 3. Data Quality Flags ─────────────────────────────────────────────────────
section_header("Data Quality Flags")

try:
    flags = (
        db.query(DataQualityFlag)
          .order_by(DataQualityFlag.created_at.desc())
          .limit(50)
          .all()
    )

    if not flags:
        ok_strip("No data quality flags.")
    else:
        st.markdown(f"""
        <div style="
            background:#0D1117; border:1px solid #1C2128; border-radius:6px;
            padding:0.35rem 0.9rem; margin-bottom:0.8rem;
            display:inline-flex; align-items:center; gap:0.6rem;
        ">
            <span style="font-family:'DM Mono',monospace; font-size:0.68rem; color:#7D8590;">
                Showing latest
            </span>
            <span style="font-family:'DM Mono',monospace; font-size:0.8rem;
                font-weight:500; color:#F59E0B;">{len(flags)}</span>
        </div>
        """, unsafe_allow_html=True)

        # Flag type summary
        from collections import Counter
        flag_counts = Counter(f.flag_type for f in flags)
        parts = " &nbsp;·&nbsp; ".join(
            f'<span style="color:#F59E0B;">{ft}</span> {cnt}'
            for ft, cnt in flag_counts.most_common()
        )
        st.markdown(f"""
        <div style="font-family:'DM Mono',monospace; font-size:0.68rem;
            color:#7D8590; margin-bottom:0.8rem;">{parts}</div>
        """, unsafe_allow_html=True)

        rows = [
            {
                "Enquiry ID": f.enquiry_id,
                "Flag Type":  f.flag_type,
                "Detail":     f.flag_detail,
                "Created":    str(f.created_at),
            }
            for f in flags
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

except Exception as exc:
    err_strip(f"Could not load data quality flags: {exc}")


# ── 4. FAISS Index Rebuild ────────────────────────────────────────────────────
section_header("FAISS Index")

model_version = os.getenv("CURRENT_MODEL_VERSION", "v1")

st.markdown(f"""
<div style="
    background:#161B22; border:1px solid #1C2128; border-radius:8px;
    padding:0.9rem 1.1rem; margin-bottom:1rem;
    display:flex; justify-content:space-between; align-items:center;
">
    <div>
        <div style="font-family:'DM Mono',monospace; font-size:0.68rem;
            text-transform:uppercase; letter-spacing:0.08em;
            color:#7D8590; margin-bottom:0.2rem;">Active model version</div>
        <div style="font-family:'DM Mono',monospace; font-size:1rem;
            font-weight:500; color:#60A5FA;">{model_version}</div>
    </div>
    <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
        color:#7D8590; text-align:right;">
        Scheduled rebuild: 02:00 daily<br>
        Script: scripts/rebuild_index.py
    </div>
</div>
""", unsafe_allow_html=True)

if st.button("⚙  Rebuild FAISS Index Now", use_container_width=True):
    with st.spinner("Rebuilding index — this may take a moment..."):
        result = subprocess.run(
            ["python", "scripts/rebuild_index.py", "--version", model_version],
            capture_output=True,
            text=True,
        )
    if result.returncode == 0:
        ok_strip("Index rebuilt successfully.")
        if result.stdout.strip():
            with st.expander("Build output", expanded=False):
                st.code(result.stdout, language=None)
    else:
        err_strip("Rebuild failed — see output below.")
        if result.stderr.strip():
            with st.expander("Error output", expanded=True):
                st.code(result.stderr, language=None)


# ── Cleanup ───────────────────────────────────────────────────────────────────
db.close()