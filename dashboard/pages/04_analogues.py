"""
04_analogues.py
Similar historical projects — searchable by any past enquiry or free text.
"""

import streamlit as st
import httpx
import os

API_URL = os.getenv("IDSS_API_BASE_URL", "http://localhost:8000")

st.markdown("""
<div style="margin-bottom:1.5rem;">
    <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
        text-transform:uppercase; letter-spacing:0.15em;
        color:#F59E0B; margin-bottom:0.4rem;">◎ Analogues</div>
    <div style="font-family:'Outfit',sans-serif; font-size:1.6rem;
        font-weight:700; color:#E6EDF3; letter-spacing:-0.02em;
        line-height:1.1;">Similar Historical Projects</div>
    <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
        color:#7D8590; margin-top:0.4rem;">
        Find the most similar completed projects for any enquiry or description.
    </div>
</div>
""", unsafe_allow_html=True)

# ── Source selector ───────────────────────────────────────────────────────────
st.markdown("""
<div style="font-family:'DM Mono',monospace; font-size:0.68rem;
    text-transform:uppercase; letter-spacing:0.1em;
    color:#7D8590; margin-bottom:0.6rem;">Search By</div>
""", unsafe_allow_html=True)

source = st.radio(
    "Search by",
    ["Last analysis result", "Select a past enquiry", "Enter description manually"],
    horizontal=True,
    label_visibility="collapsed",
)

analogues    = []
search_label = ""

# ── Option 1 — Last result ────────────────────────────────────────────────────
if source == "Last analysis result":
    if "last_result" not in st.session_state or not st.session_state["last_result"].get("analogues"):
        st.markdown("""
        <div style="background:#161B22; border:1px solid #1C2128;
            border-left:3px solid #60A5FA; border-radius:8px;
            padding:1.2rem 1.4rem; margin-top:1rem;
            font-family:'DM Mono',monospace; font-size:0.8rem; color:#7D8590;">
            No recent analysis — submit an enquiry from New Enquiry first.</div>
        """, unsafe_allow_html=True)
        st.stop()
    analogues    = st.session_state["last_result"]["analogues"]
    search_label = st.session_state["last_result"].get("enquiry_id", "Last result")

# ── Option 2 — Pick past enquiry ─────────────────────────────────────────────
elif source == "Select a past enquiry":
    try:
        resp    = httpx.get(f"{API_URL}/history", params={"page": 1, "page_size": 100}, timeout=10)
        records = resp.json().get("records", []) if resp.status_code == 200 else []
    except Exception:
        records = []

    if not records:
        st.markdown("""
        <div style="background:#161B22; border:1px solid #1C2128;
            border-left:3px solid #60A5FA; border-radius:8px;
            padding:1.2rem 1.4rem;
            font-family:'DM Mono',monospace; font-size:0.8rem; color:#7D8590;">
            No past enquiries found.</div>
        """, unsafe_allow_html=True)
        st.stop()

    options = {
        f"{r['enquiry_id']} — {r['client_name']}": r['enquiry_id']
        for r in records
    }
    selected_label = st.selectbox(
        "Select enquiry",
        list(options.keys()),
        label_visibility="collapsed",
    )
    selected_id = options[selected_label]

    if st.button("Find Similar Projects", use_container_width=False):
        with st.spinner("Searching..."):
            try:
                resp = httpx.get(
                    f"{API_URL}/similar",
                    params={"enquiry_id": selected_id, "top_k": 10},
                    timeout=30,
                )
                if resp.status_code == 200:
                    analogues    = resp.json().get("analogues", [])
                    search_label = selected_id
                    st.session_state["analogues_cache"]       = analogues
                    st.session_state["analogues_cache_label"] = search_label
                else:
                    st.error(f"API error {resp.status_code}")
            except Exception as exc:
                st.error(f"Could not reach API: {exc}")

    # Use cached results if button not clicked yet
    if not analogues and "analogues_cache" in st.session_state:
        analogues    = st.session_state["analogues_cache"]
        search_label = st.session_state.get("analogues_cache_label", "")

# ── Option 3 — Free text ──────────────────────────────────────────────────────
elif source == "Enter description manually":
    description = st.text_area(
        "Project description",
        height=120,
        placeholder="Describe the project to find similar historical projects...",
        label_visibility="collapsed",
    )
    if st.button("Find Similar Projects", use_container_width=False):
        if description.strip():
            with st.spinner("Searching..."):
                try:
                    resp = httpx.get(
                        f"{API_URL}/similar",
                        params={"description": description.strip(), "top_k": 10},
                        timeout=30,
                    )
                    if resp.status_code == 200:
                        analogues    = resp.json().get("analogues", [])
                        search_label = "Manual search"
                        st.session_state["analogues_cache"]       = analogues
                        st.session_state["analogues_cache_label"] = search_label
                    else:
                        st.error(f"API error {resp.status_code}")
                except Exception as exc:
                    st.error(f"Could not reach API: {exc}")
        else:
            st.warning("Please enter a description first.")

    if not analogues and "analogues_cache" in st.session_state:
        analogues    = st.session_state["analogues_cache"]
        search_label = st.session_state.get("analogues_cache_label", "")

# ── Results ───────────────────────────────────────────────────────────────────
if not analogues:
    st.stop()

st.markdown(f"""
<div style="font-family:'DM Mono',monospace; font-size:0.68rem;
    color:#7D8590; margin:1rem 0 0.8rem 0;">
    Showing {len(analogues)} analogues for
    <span style="color:#F59E0B;">{search_label}</span>
</div>
""", unsafe_allow_html=True)

for i, a in enumerate(analogues, 1):
    outcome       = a.get("project_outcome", "unknown")
    outcome_color = {"profit": "#22C55E", "loss": "#EF4444", "breakeven": "#F59E0B"}.get(outcome, "#7D8590")
    sim           = a.get("similarity_score")
    sim_str       = f"{sim:.3f}" if sim else "—"
    cost          = a.get("actual_cost_inr")
    cost_str      = f"₹{cost/100000:.2f} L" if cost else "—"
    margin        = a.get("actual_margin_pct")
    margin_str    = f"{margin:.1f}%" if margin is not None else "—"
    desc          = a.get("project_description") or ""

    st.markdown(f"""
    <div style="background:#161B22; border:1px solid #1C2128;
        border-left:3px solid {outcome_color}; border-radius:8px;
        padding:0.9rem 1.2rem; margin-bottom:0.6rem;">
        <div style="display:flex; justify-content:space-between;
            align-items:flex-start; flex-wrap:wrap; gap:0.5rem;">
            <div>
                <span style="font-family:'DM Mono',monospace; font-size:0.68rem;
                    color:#7D8590;">#{i:02d} &nbsp;</span>
                <span style="font-family:'DM Mono',monospace; font-size:0.78rem;
                    color:#F59E0B;">{a.get('enquiry_id','—')}</span>
                <div style="font-family:'Outfit',sans-serif; font-size:0.82rem;
                    color:#E6EDF3; margin-top:0.3rem; line-height:1.4;">
                    {desc[:120]}{'...' if len(desc) > 120 else ''}
                </div>
            </div>
            <span style="font-family:'DM Mono',monospace; font-size:0.72rem;
                font-weight:600; color:{outcome_color};
                text-transform:uppercase; letter-spacing:0.06em;">{outcome}</span>
        </div>
        <div style="display:flex; gap:1.5rem; margin-top:0.7rem; flex-wrap:wrap;">
            <div>
                <div style="font-family:'DM Mono',monospace; font-size:0.62rem;
                    color:#7D8590; text-transform:uppercase;">Region</div>
                <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
                    color:#E6EDF3;">{a.get('region','—')}</div>
            </div>
            <div>
                <div style="font-family:'DM Mono',monospace; font-size:0.62rem;
                    color:#7D8590; text-transform:uppercase;">Actual Cost</div>
                <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
                    color:#E6EDF3;">{cost_str}</div>
            </div>
            <div>
                <div style="font-family:'DM Mono',monospace; font-size:0.62rem;
                    color:#7D8590; text-transform:uppercase;">Margin</div>
                <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
                    color:#E6EDF3;">{margin_str}</div>
            </div>
            <div>
                <div style="font-family:'DM Mono',monospace; font-size:0.62rem;
                    color:#7D8590; text-transform:uppercase;">Similarity</div>
                <div style="font-family:'DM Mono',monospace; font-size:0.75rem;
                    color:#60A5FA;">{sim_str}</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)