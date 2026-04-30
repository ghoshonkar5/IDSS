"""
cashflow_chart.py
P10/P50/P90 band chart for weekly cash flow projection.
Shows working capital warning banner when P50 dips below threshold.
"""

import streamlit as st
import pandas as pd
import json
from typing import Optional


# ── Helpers ───────────────────────────────────────────────────────────────────

def _parse(cashflow_json) -> Optional[pd.DataFrame]:
    if cashflow_json is None:
        return None
    try:
        data = json.loads(cashflow_json) if isinstance(cashflow_json, str) else cashflow_json
        df = pd.DataFrame(data)
        if not {"week", "net_cash_p10", "net_cash_p50", "net_cash_p90"}.issubset(df.columns):
            return None
        return df.sort_values("week").reset_index(drop=True)
    except Exception:
        return None


def _fmt_inr(value: float) -> str:
    abs_val = abs(value)
    sign = "-" if value < 0 else ""
    if abs_val >= 1_00_00_000:
        return f"{sign}₹{abs_val / 1_00_00_000:.1f}Cr"
    elif abs_val >= 1_00_000:
        return f"{sign}₹{abs_val / 1_00_000:.1f}L"
    else:
        return f"{sign}₹{abs_val:,.0f}"


# ── Public API ────────────────────────────────────────────────────────────────

def show_cashflow_chart(
    cashflow_json,
    wc_warning: bool = False,
    wc_threshold: float = -5_000_000,
    award_date_type: str = "likely",
):
    """
    Render the cash flow chart section.

    Parameters
    ----------
    cashflow_json : str | list[dict] | None
        JSON with keys: week, net_cash_p10, net_cash_p50, net_cash_p90
    wc_warning : bool
        Show working capital warning banner
    wc_threshold : float
        Threshold that triggered the warning (for display)
    award_date_type : str
        'po_confirmed' or 'likely'
    """

    # ── Section header ────────────────────────────────────────────────────────
    badge_color = "#22C55E" if award_date_type == "po_confirmed" else "#F59E0B"
    badge_label = "PO CONFIRMED" if award_date_type == "po_confirmed" else "LIKELY AWARD"

    st.markdown(f"""
    <div style="display:flex; align-items:center; gap:0.8rem; margin-bottom:0.8rem;">
        <span style="font-family:'Outfit',sans-serif; font-size:1rem;
            font-weight:600; color:#E6EDF3; letter-spacing:-0.01em;">
            Cash Flow Projection
        </span>
        <span style="
            background:#1C2128; border:1px solid #30363D;
            border-left:2px solid {badge_color};
            font-family:'DM Mono',monospace; font-size:0.65rem;
            color:{badge_color}; padding:0.15rem 0.55rem; border-radius:4px;
            letter-spacing:0.08em;
        ">{badge_label}</span>
    </div>
    """, unsafe_allow_html=True)

    # ── Working capital warning ───────────────────────────────────────────────
    if wc_warning:
        st.markdown(f"""
        <div style="
            background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.3);
            border-left:3px solid #EF4444; border-radius:8px;
            padding:0.7rem 1rem; margin-bottom:1rem;
            display:flex; align-items:center; gap:0.7rem;
        ">
            <span style="font-size:1rem;">⚠</span>
            <div>
                <div style="font-family:'Outfit',sans-serif; font-size:0.85rem;
                    font-weight:600; color:#EF4444;">Working Capital Warning</div>
                <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
                    color:#7D8590; margin-top:0.15rem;">
                    P50 cash flow dips below {_fmt_inr(wc_threshold)}.
                    Finance reserves required.
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ── Parse data ────────────────────────────────────────────────────────────
    df = _parse(cashflow_json)
    if df is None or df.empty:
        st.markdown("""
        <div style="
            background:#161B22; border:1px solid #1C2128; border-radius:8px;
            padding:2rem; text-align:center;
        ">
            <div style="font-family:'DM Mono',monospace; font-size:0.8rem;
                color:#7D8590;">No cash flow data available.</div>
        </div>
        """, unsafe_allow_html=True)
        return

    # ── Summary row ───────────────────────────────────────────────────────────
    peak_outflow = df["net_cash_p50"].min()
    peak_inflow  = df["net_cash_p50"].max()
    duration_wks = int(df["week"].max())

    c1, c2, c3 = st.columns(3)
    for col, label, value, color in [
        (c1, "Peak Outflow (P50)",  peak_outflow,  "#EF4444"),
        (c2, "Peak Inflow (P50)",   peak_inflow,   "#22C55E"),
        (c3, "Duration (weeks)",    duration_wks,  "#60A5FA"),
    ]:
        with col:
            display = _fmt_inr(value) if isinstance(value, float) else str(value)
            st.markdown(f"""
            <div style="
                background:#161B22; border:1px solid #1C2128;
                border-left:3px solid {color}; border-radius:8px;
                padding:0.7rem 1rem; margin-bottom:0.8rem;
            ">
                <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
                    text-transform:uppercase; letter-spacing:0.08em;
                    color:#7D8590; margin-bottom:0.25rem;">{label}</div>
                <div style="font-family:'DM Mono',monospace; font-size:1.1rem;
                    font-weight:500; color:{color};">{display}</div>
            </div>
            """, unsafe_allow_html=True)

    # ── Chart ─────────────────────────────────────────────────────────────────
    chart_df = pd.DataFrame({
        "P10 — Pessimistic": df["net_cash_p10"].values,
        "P50 — Most Likely": df["net_cash_p50"].values,
        "P90 — Optimistic":  df["net_cash_p90"].values,
    }, index=df["week"].values)

    st.line_chart(chart_df, color=["#EF4444", "#F59E0B", "#22C55E"])

    st.markdown("""
    <div style="font-family:'DM Mono',monospace; font-size:0.65rem;
        color:#7D8590; margin-top:0.3rem; letter-spacing:0.03em;">
        Weekly cumulative net cash flow (INR).
        Negative values indicate working capital requirement.
        P10 = pessimistic · P50 = most likely · P90 = optimistic.
    </div>
    """, unsafe_allow_html=True)