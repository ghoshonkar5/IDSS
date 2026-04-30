"""
05_override.py
Override prediction field values.
Requires minimum 20-character reason. Permanent — cannot be deleted.
"""

import streamlit as st
import httpx
import os

API_URL = os.getenv("IDSS_API_BASE_URL", "http://localhost:8000")

OVERRIDEABLE_FIELDS = [
    "m1_cost_inr_p50",
    "m1_cost_inr_p10",
    "m1_cost_inr_p90",
    "m3_margin_p50",
    "m3_margin_p10",
    "m3_margin_p90",
    "m4_loss_probability",
    "m4_risk_label",
    "m2_wc_warning",
]

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown("""
<div style="margin-bottom:1.5rem;">
    <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
        text-transform:uppercase; letter-spacing:0.15em;
        color:#F59E0B; margin-bottom:0.4rem;">⊘ Override</div>
    <div style="font-family:'Outfit',sans-serif; font-size:1.6rem;
        font-weight:700; color:#E6EDF3; letter-spacing:-0.02em;
        line-height:1.1;">Override Prediction</div>
    <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
        color:#7D8590; margin-top:0.4rem;">
        Analyst corrections are permanently recorded and feed into model improvement analysis.
    </div>
</div>
""", unsafe_allow_html=True)

# ── Permanent record notice ───────────────────────────────────────────────────
st.markdown("""
<div style="
    background:rgba(245,158,11,0.07); border:1px solid rgba(245,158,11,0.2);
    border-left:3px solid #F59E0B; border-radius:8px;
    padding:0.65rem 1rem; margin-bottom:1.4rem;
    font-family:'DM Mono',monospace; font-size:0.72rem; color:#F59E0B;
">⚠ Overrides are permanent and cannot be deleted. Minimum 20-character reason required.</div>
""", unsafe_allow_html=True)

# ── Fields ────────────────────────────────────────────────────────────────────
def field_label(text: str):
    st.markdown(f"""
    <div style="font-family:'DM Mono',monospace; font-size:0.68rem;
        text-transform:uppercase; letter-spacing:0.08em;
        color:#7D8590; margin-bottom:0.2rem;">{text}</div>
    """, unsafe_allow_html=True)


col1, col2 = st.columns(2)
with col1:
    field_label("Enquiry ID")
    enquiry_id = st.text_input("Enquiry ID", placeholder="ENQ-2025-0001", label_visibility="collapsed")

with col2:
    field_label("Prediction ID")
    prediction_id = st.text_input("Prediction ID", placeholder="PRD-2025-0001", label_visibility="collapsed")

st.markdown("<div style='margin-top:0.4rem;'></div>", unsafe_allow_html=True)

col3, col4 = st.columns(2)
with col3:
    field_label("Field to Override")
    field_name = st.selectbox("Field", OVERRIDEABLE_FIELDS, label_visibility="collapsed")

with col4:
    field_label("Override Value")
    override_value = st.text_input("Override Value", placeholder="e.g. 4800000 or High", label_visibility="collapsed")

st.markdown("<div style='margin-top:0.4rem;'></div>", unsafe_allow_html=True)

field_label("Your Name / ID")
overridden_by = st.text_input("Your Name", placeholder="e.g. A. Sharma / ENG-04", label_visibility="collapsed")

st.markdown("<div style='margin-top:0.4rem;'></div>", unsafe_allow_html=True)

field_label("Reason for Override")
reason_text = st.text_area(
    "Reason",
    height=100,
    placeholder="Explain why the model prediction is being overridden — minimum 20 characters...",
    label_visibility="collapsed",
)

# ── Character counter ─────────────────────────────────────────────────────────
char_count  = len(reason_text)
chars_needed = max(0, 20 - char_count)
counter_color = "#22C55E" if char_count >= 20 else "#F59E0B"
counter_text  = f"{char_count} / 20 minimum" if char_count < 20 else f"{char_count} chars ✓"

st.markdown(f"""
<div style="font-family:'DM Mono',monospace; font-size:0.68rem;
    color:{counter_color}; margin-top:0.25rem;">{counter_text}</div>
""", unsafe_allow_html=True)

# ── Submit ────────────────────────────────────────────────────────────────────
st.markdown("<div style='margin-top:1.2rem;'></div>", unsafe_allow_html=True)

can_submit = (
    bool(enquiry_id.strip())
    and bool(prediction_id.strip())
    and bool(override_value.strip())
    and bool(overridden_by.strip())
    and char_count >= 20
)

if not can_submit:
    missing = []
    if not enquiry_id.strip():        missing.append("Enquiry ID")
    if not prediction_id.strip():     missing.append("Prediction ID")
    if not override_value.strip():    missing.append("Override Value")
    if not overridden_by.strip():     missing.append("Your Name / ID")
    if char_count < 20:               missing.append(f"Reason ({chars_needed} more chars needed)")
    st.markdown(f"""
    <div style="
        background:#161B22; border:1px solid #1C2128; border-radius:6px;
        padding:0.5rem 0.9rem; margin-bottom:0.8rem;
        font-family:'DM Mono',monospace; font-size:0.68rem; color:#7D8590;
    ">Required: {', '.join(missing)}</div>
    """, unsafe_allow_html=True)

submit = st.button(
    "⊘  Submit Override",
    disabled=not can_submit,
    use_container_width=True,
)

if submit and can_submit:
    payload = {
        "enquiry_id":     enquiry_id.strip(),
        "prediction_id":  prediction_id.strip(),
        "field_name":     field_name,
        "override_value": override_value.strip(),
        "reason_text":    reason_text.strip(),
        "overridden_by":  overridden_by.strip(),
    }
    with st.spinner("Recording override..."):
        try:
            resp = httpx.post(f"{API_URL}/override", json=payload, timeout=10)
            if resp.status_code == 200:
                override_id = resp.json().get("override_id", "—")
                st.markdown(f"""
                <div style="
                    background:rgba(34,197,94,0.08); border:1px solid rgba(34,197,94,0.3);
                    border-left:3px solid #22C55E; border-radius:8px;
                    padding:0.7rem 1rem; margin-top:0.8rem;
                    font-family:'DM Mono',monospace; font-size:0.78rem; color:#22C55E;
                ">✓ Override recorded — ID: {override_id}</div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style="
                    background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.3);
                    border-left:3px solid #EF4444; border-radius:8px;
                    padding:0.7rem 1rem; margin-top:0.8rem;
                    font-family:'DM Mono',monospace; font-size:0.78rem; color:#EF4444;
                ">Error {resp.status_code}: {resp.text[:200]}</div>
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