"""
shap_display.py
Role-gated SHAP and risk rendering.

Sales:       Low / Medium / High label with colour pill only
Management:  Loss probability + top-3 plain-language drivers
Engineering: Full driver list + loss probability gauge
Admin:       Everything + raw SHAP JSON expander
"""

import streamlit as st
import json
from typing import Optional
from dashboard.components.role_gate import get_role


# ── Helpers ───────────────────────────────────────────────────────────────────

RISK_COLORS = {
    "Low":    "#22C55E",
    "Medium": "#F59E0B",
    "High":   "#EF4444",
}

RISK_BG = {
    "Low":    "rgba(34,197,94,0.08)",
    "Medium": "rgba(245,158,11,0.08)",
    "High":   "rgba(239,68,68,0.08)",
}

RISK_BORDER = {
    "Low":    "rgba(34,197,94,0.3)",
    "Medium": "rgba(245,158,11,0.3)",
    "High":   "rgba(239,68,68,0.3)",
}


def _risk_pill(risk_label: Optional[str]) -> str:
    label  = risk_label or "Unknown"
    color  = RISK_COLORS.get(label, "#7D8590")
    bg     = RISK_BG.get(label, "rgba(125,133,144,0.08)")
    border = RISK_BORDER.get(label, "rgba(125,133,144,0.3)")
    return f"""
    <span style="
        background:{bg}; border:1px solid {border};
        border-left:3px solid {color};
        font-family:'DM Mono',monospace; font-size:0.75rem;
        font-weight:500; color:{color};
        padding:0.3rem 0.8rem; border-radius:4px;
        letter-spacing:0.06em; text-transform:uppercase;
    ">{label}</span>
    """


def _prob_gauge(loss_prob: Optional[float]) -> str:
    """Simple horizontal bar showing loss probability."""
    pct   = (loss_prob or 0) * 100
    color = "#22C55E" if pct < 30 else ("#F59E0B" if pct < 60 else "#EF4444")
    return f"""
    <div style="margin:0.6rem 0 0.4rem 0;">
        <div style="font-family:'DM Mono',monospace; font-size:0.68rem;
            text-transform:uppercase; letter-spacing:0.08em;
            color:#7D8590; margin-bottom:0.35rem;">Loss Probability</div>
        <div style="display:flex; align-items:center; gap:0.8rem;">
            <div style="flex:1; background:#1C2128; border-radius:3px; height:6px; overflow:hidden;">
                <div style="width:{pct:.1f}%; background:{color};
                    height:100%; border-radius:3px;
                    transition:width 0.4s ease;"></div>
            </div>
            <span style="font-family:'DM Mono',monospace; font-size:1rem;
                font-weight:500; color:{color}; min-width:3.5rem;
                text-align:right;">{pct:.1f}%</span>
        </div>
    </div>
    """


def _section_header(text: str):
    st.markdown(f"""
    <div style="font-family:'Outfit',sans-serif; font-size:1rem;
        font-weight:600; color:#E6EDF3; letter-spacing:-0.01em;
        margin-bottom:0.8rem;">{text}</div>
    """, unsafe_allow_html=True)


def _driver_card(text: str, index: int):
    """Single plain-language driver card."""
    st.markdown(f"""
    <div style="
        background:#161B22; border:1px solid #1C2128;
        border-left:3px solid #F59E0B; border-radius:8px;
        padding:0.75rem 1rem; margin-bottom:0.45rem;
        display:flex; align-items:flex-start; gap:0.75rem;
    ">
        <span style="font-family:'DM Mono',monospace; font-size:0.7rem;
            color:#F59E0B; min-width:1.2rem; margin-top:0.05rem;">
            {index:02d}
        </span>
        <span style="font-family:'Outfit',sans-serif; font-size:0.85rem;
            color:#E6EDF3; line-height:1.5;">{text}</span>
    </div>
    """, unsafe_allow_html=True)


# ── Public API ────────────────────────────────────────────────────────────────

def show_shap(
    top3_drivers: Optional[list],
    full_shap_json=None,
    loss_probability: Optional[float] = None,
    risk_label: Optional[str] = None,
):
    """
    Role-gated risk and explanation panel.

    Parameters
    ----------
    top3_drivers : list[str] | None
        Plain-language top-3 SHAP driver sentences
    full_shap_json : dict | str | None
        Full SHAP values — shown to engineering and admin only
    loss_probability : float | None
        0.0–1.0 probability of financial loss
    risk_label : str | None
        'Low' / 'Medium' / 'High'
    """

    role = get_role()
    _section_header("Risk & Explanation")

    # ── Sales: label pill only ────────────────────────────────────────────────
    if role == "sales":
        st.markdown(f"""
        <div style="
            background:#161B22; border:1px solid #1C2128; border-radius:8px;
            padding:1.2rem 1.4rem;
            display:flex; align-items:center; gap:1rem;
        ">
            <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
                text-transform:uppercase; letter-spacing:0.08em;
                color:#7D8590;">Risk Level</div>
            {_risk_pill(risk_label)}
        </div>
        """, unsafe_allow_html=True)
        return

    # ── Management: probability + top-3 ──────────────────────────────────────
    if role == "management":
        col_a, col_b = st.columns([1, 2])
        with col_a:
            st.markdown(f"""
            <div style="
                background:#161B22; border:1px solid #1C2128; border-radius:8px;
                padding:1rem 1.2rem;
            ">
                {_prob_gauge(loss_probability)}
                <div style="margin-top:0.7rem; display:flex; align-items:center; gap:0.6rem;">
                    <div style="font-family:'DM Mono',monospace; font-size:0.68rem;
                        text-transform:uppercase; letter-spacing:0.08em;
                        color:#7D8590;">Risk Label</div>
                    {_risk_pill(risk_label)}
                </div>
            </div>
            """, unsafe_allow_html=True)

        with col_b:
            if top3_drivers:
                for i, driver in enumerate(top3_drivers[:3], 1):
                    _driver_card(driver, i)
            else:
                st.markdown("""
                <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
                    color:#7D8590; padding:1rem;">No driver data available.</div>
                """, unsafe_allow_html=True)
        return

    # ── Engineering / Admin: full view ────────────────────────────────────────
    col_a, col_b = st.columns([1, 2])
    with col_a:
        st.markdown(f"""
        <div style="
            background:#161B22; border:1px solid #1C2128; border-radius:8px;
            padding:1rem 1.2rem;
        ">
            {_prob_gauge(loss_probability)}
            <div style="margin-top:0.7rem; display:flex; align-items:center; gap:0.6rem;">
                <div style="font-family:'DM Mono',monospace; font-size:0.68rem;
                    text-transform:uppercase; letter-spacing:0.08em;
                    color:#7D8590;">Risk Label</div>
                {_risk_pill(risk_label)}
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_b:
        if top3_drivers:
            for i, driver in enumerate(top3_drivers, 1):
                _driver_card(driver, i)
        else:
            st.markdown("""
            <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
                color:#7D8590; padding:1rem;">No driver data available.</div>
            """, unsafe_allow_html=True)

    # Admin: raw SHAP expander
    if role == "admin" and full_shap_json:
        st.markdown("<div style='margin-top:0.8rem;'></div>", unsafe_allow_html=True)
        with st.expander("⚙ Raw SHAP Values", expanded=False):
            if isinstance(full_shap_json, str):
                try:
                    full_shap_json = json.loads(full_shap_json)
                except Exception:
                    pass
            st.json(full_shap_json)