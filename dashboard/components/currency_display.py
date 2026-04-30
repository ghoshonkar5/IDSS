"""
currency_display.py
Renders monetary values in the IDSS dark theme.
INR primary (amber), original currency secondary (blue).
"""

import streamlit as st
from typing import Optional

# ── Formatters ────────────────────────────────────────────────────────────────

CURRENCY_SYMBOLS = {"INR": "₹", "USD": "$", "GBP": "£", "EUR": "€", "CNY": "¥"}


def format_inr(value: Optional[float]) -> str:
    """Format a rupee value into lakh/crore notation."""
    if value is None:
        return "—"
    abs_val = abs(value)
    sign = "-" if value < 0 else ""
    if abs_val >= 1_00_00_000:
        return f"{sign}₹{abs_val / 1_00_00_000:.2f} Cr"
    elif abs_val >= 1_00_000:
        return f"{sign}₹{abs_val / 1_00_000:.2f} L"
    else:
        return f"{sign}₹{abs_val:,.0f}"


def format_foreign(value: Optional[float], currency: str) -> str:
    """Format a value in its original currency."""
    if value is None:
        return "—"
    sym = CURRENCY_SYMBOLS.get(currency, currency + " ")
    abs_val = abs(value)
    sign = "-" if value < 0 else ""
    if abs_val >= 1_000_000:
        return f"{sign}{sym}{abs_val / 1_000_000:.2f}M"
    elif abs_val >= 1_000:
        return f"{sign}{sym}{abs_val / 1_000:.1f}K"
    else:
        return f"{sign}{sym}{abs_val:,.0f}"


# ── Components ────────────────────────────────────────────────────────────────

def show_dual_currency(
    label: str,
    inr_value: Optional[float],
    currency: str = "INR",
    fx_rate: float = 1.0,
    fx_snapshot_date=None,
    accent: bool = False,
):
    """
    Two-column card: INR (amber) left, original currency (blue) right.
    If currency == INR, only one card is shown.
    """
    border = "#F59E0B" if accent else "#30363D"
    inr_str = format_inr(inr_value)

    if currency == "INR" or not fx_rate:
        st.markdown(f"""
        <div style="
            background:#161B22; border:1px solid #1C2128;
            border-left:3px solid {border}; border-radius:8px;
            padding:0.85rem 1.1rem; margin-bottom:0.5rem;
        ">
            <div style="font-family:'DM Mono',monospace; font-size:0.68rem;
                text-transform:uppercase; letter-spacing:0.1em;
                color:#7D8590; margin-bottom:0.3rem;">{label}</div>
            <div style="font-family:'DM Mono',monospace; font-size:1.35rem;
                font-weight:500; color:#F59E0B;">{inr_str}</div>
        </div>
        """, unsafe_allow_html=True)
        return

    foreign_value = (inr_value / fx_rate) if inr_value is not None else None
    orig_str  = format_foreign(foreign_value, currency)
    date_str  = str(fx_snapshot_date) if fx_snapshot_date else "—"

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f"""
        <div style="
            background:#161B22; border:1px solid #1C2128;
            border-left:3px solid {border}; border-radius:8px;
            padding:0.85rem 1.1rem;
        ">
            <div style="font-family:'DM Mono',monospace; font-size:0.68rem;
                text-transform:uppercase; letter-spacing:0.1em;
                color:#7D8590; margin-bottom:0.3rem;">{label} (INR)</div>
            <div style="font-family:'DM Mono',monospace; font-size:1.35rem;
                font-weight:500; color:#F59E0B;">{inr_str}</div>
        </div>
        """, unsafe_allow_html=True)

    with col_b:
        st.markdown(f"""
        <div style="
            background:#161B22; border:1px solid #1C2128;
            border-left:3px solid #60A5FA; border-radius:8px;
            padding:0.85rem 1.1rem;
        ">
            <div style="font-family:'DM Mono',monospace; font-size:0.68rem;
                text-transform:uppercase; letter-spacing:0.1em;
                color:#7D8590; margin-bottom:0.3rem;">{label} ({currency})</div>
            <div style="font-family:'DM Mono',monospace; font-size:1.35rem;
                font-weight:500; color:#60A5FA;">{orig_str}</div>
            <div style="font-family:'DM Mono',monospace; font-size:0.64rem;
                color:#7D8590; margin-top:0.25rem;">
                1 {currency} = ₹{fx_rate:.2f} &nbsp;·&nbsp; {date_str}
            </div>
        </div>
        """, unsafe_allow_html=True)


def fx_snapshot_banner(fx_date: str, source: str = "xlsx_import"):
    """Thin strip showing FX snapshot date and source."""
    source_label = "Imported from xlsx" if source == "xlsx_import" else "Manually entered"
    st.markdown(f"""
    <div style="
        background:#0D1117; border:1px solid #1C2128; border-radius:6px;
        padding:0.35rem 0.9rem; margin-bottom:1rem;
        display:flex; align-items:center; gap:0.7rem;
    ">
        <span style="color:#60A5FA; font-size:0.72rem;">◈</span>
        <span style="font-family:'DM Mono',monospace; font-size:0.68rem; color:#7D8590;">
            FX rates as of
            <strong style="color:#E6EDF3;">{fx_date or '—'}</strong>
            &nbsp;·&nbsp; {source_label}
        </span>
    </div>
    """, unsafe_allow_html=True)