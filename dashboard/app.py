import streamlit as st
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

st.set_page_config(
    page_title="IDSS — Intelligent Decision Support",
    page_icon="⚙",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=DM+Mono:wght@300;400;500&display=swap');

/* ── Reset & Base ── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
    background-color: #0D1117 !important;
    color: #E6EDF3 !important;
    font-family: 'Outfit', sans-serif !important;
}

[data-testid="stSidebarNav"] { display: none !important; }
[data-testid="stToolbar"]    { display: none !important; }
footer                       { display: none !important; }
#MainMenu                    { display: none !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #090D13 !important;
    border-right: 1px solid #1C2128 !important;
}
[data-testid="stSidebar"] * { font-family: 'Outfit', sans-serif !important; }

/* ── Main content ── */
[data-testid="stMainBlockContainer"] {
    padding: 2rem 2.5rem !important;
    max-width: 1400px !important;
}

/* ── Headings ── */
h1, h2, h3 {
    font-family: 'Outfit', sans-serif !important;
    font-weight: 600 !important;
    letter-spacing: -0.02em !important;
}

/* ── Metrics ── */
[data-testid="stMetric"] {
    background: #161B22 !important;
    border: 1px solid #1C2128 !important;
    border-left: 3px solid #F59E0B !important;
    border-radius: 8px !important;
    padding: 1rem 1.2rem !important;
}
[data-testid="stMetricLabel"] {
    font-family: 'DM Mono', monospace !important;
    font-size: 0.7rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
    color: #7D8590 !important;
}
[data-testid="stMetricValue"] {
    font-family: 'DM Mono', monospace !important;
    font-size: 1.5rem !important;
    font-weight: 500 !important;
    color: #F59E0B !important;
}

/* ── Action buttons (default — amber CTA) ── */
[data-testid="stButton"]:not(.nav-btn) button {
    background: #F59E0B !important;
    color: #0D1117 !important;
    border: none !important;
    border-radius: 6px !important;
    font-family: 'Outfit', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    letter-spacing: 0.04em !important;
    padding: 0.5rem 1.2rem !important;
    transition: all 0.2s !important;
}
[data-testid="stButton"]:not(.nav-btn) button:hover {
    background: #D97706 !important;
    transform: translateY(-1px) !important;
}

/* ── Nav buttons — ghost style, overrides the amber default ── */
.nav-btn button {
    background: transparent !important;
    color: #7D8590 !important;
    border: none !important;
    border-radius: 6px !important;
    font-family: 'Outfit', sans-serif !important;
    font-weight: 400 !important;
    font-size: 0.85rem !important;
    letter-spacing: 0.01em !important;
    padding: 0.45rem 0.9rem !important;
    text-align: left !important;
    width: 100% !important;
    transition: all 0.15s !important;
    box-shadow: none !important;
    transform: none !important;
}
.nav-btn button:hover {
    background: #161B22 !important;
    color: #E6EDF3 !important;
    transform: none !important;
}

/* ── Active nav button ── */
.nav-btn-active button {
    background: #161B22 !important;
    color: #F59E0B !important;
    border-left: 2px solid #F59E0B !important;
    font-weight: 600 !important;
}
.nav-btn-active button:hover {
    background: #1C2128 !important;
    color: #F59E0B !important;
}

/* ── Switch role button — ghost muted ── */
.switch-btn button {
    background: transparent !important;
    color: #7D8590 !important;
    border: 1px solid #30363D !important;
    border-radius: 6px !important;
    font-family: 'DM Mono', monospace !important;
    font-weight: 400 !important;
    font-size: 0.75rem !important;
    letter-spacing: 0.04em !important;
    padding: 0.4rem 0.9rem !important;
    width: 100% !important;
    transition: all 0.15s !important;
    transform: none !important;
    box-shadow: none !important;
}
.switch-btn button:hover {
    border-color: #F59E0B !important;
    color: #F59E0B !important;
    background: transparent !important;
    transform: none !important;
}

/* ── Inputs ── */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input {
    background: #161B22 !important;
    border: 1px solid #30363D !important;
    border-radius: 6px !important;
    color: #E6EDF3 !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.85rem !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: #F59E0B !important;
    box-shadow: 0 0 0 2px rgba(245,158,11,0.15) !important;
}

/* ── Selectbox ── */
[data-testid="stSelectbox"] > div > div {
    background: #161B22 !important;
    border: 1px solid #30363D !important;
    border-radius: 6px !important;
    color: #E6EDF3 !important;
}

/* ── Dataframe ── */
[data-testid="stDataFrame"] {
    border: 1px solid #1C2128 !important;
    border-radius: 8px !important;
    overflow: hidden !important;
}

/* ── Divider ── */
hr { border-color: #1C2128 !important; margin: 1.5rem 0 !important; }

/* ── Alerts ── */
[data-testid="stAlert"] {
    border-radius: 8px !important;
    border: none !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.8rem !important;
}

/* ── Form submit button ── */
[data-testid="stFormSubmitButton"] button {
    background: #F59E0B !important;
    color: #0D1117 !important;
    border: none !important;
    border-radius: 6px !important;
    font-family: 'Outfit', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    letter-spacing: 0.05em !important;
    padding: 0.6rem 2rem !important;
    width: 100% !important;
}

/* ── Spinner ── */
[data-testid="stSpinner"] { color: #F59E0B !important; }

/* ── Caption ── */
[data-testid="stCaptionContainer"] {
    font-family: 'DM Mono', monospace !important;
    font-size: 0.72rem !important;
    color: #7D8590 !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: #0D1117; }
::-webkit-scrollbar-thumb { background: #30363D; border-radius: 2px; }
::-webkit-scrollbar-thumb:hover { background: #F59E0B; }

/* ── Hide sidebar on login screen ── */
body[data-login="true"] [data-testid="stSidebar"] { display: none !important; }
</style>
""", unsafe_allow_html=True)

from dashboard.components.role_gate import get_role

# ── Role selector ─────────────────────────────────────────────────────────────
if "role" not in st.session_state:
    # Hide sidebar on login screen
    st.markdown("""
    <style>
        [data-testid="stSidebar"] { display: none !important; }
    </style>
    """, unsafe_allow_html=True)

    params   = st.query_params
    url_role = params.get("role", "").lower()
    if url_role in {"sales", "engineering", "management", "admin"}:
        st.session_state["role"] = url_role
        st.rerun()
    else:
        st.markdown("""
        <div style="
            display:flex; flex-direction:column; align-items:center;
            justify-content:center; min-height:80vh; gap:2rem;
        ">
            <div style="text-align:center;">
                <div style="
                    font-family:'DM Mono',monospace; font-size:0.75rem;
                    letter-spacing:0.2em; color:#F59E0B; text-transform:uppercase;
                    margin-bottom:0.5rem;
                ">⚙ IDSS v1.0</div>
                <div style="
                    font-family:'Outfit',sans-serif; font-size:2.8rem;
                    font-weight:700; color:#E6EDF3; letter-spacing:-0.03em;
                    line-height:1;
                ">Intelligent Decision<br>Support System</div>
                <div style="
                    font-family:'DM Mono',monospace; font-size:0.8rem;
                    color:#7D8590; margin-top:1rem; letter-spacing:0.05em;
                ">SELECT YOUR ROLE TO CONTINUE</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        col1, col2, col3, col4 = st.columns([1, 1, 1, 1])

        ROLE_CARDS = [
            (col1, "sales",       "Sales",       "Submit enquiries\nView predictions"),
            (col2, "engineering", "Engineering", "Full SHAP analysis\nAll model outputs"),
            (col3, "management",  "Management",  "Top-level insights\nRead-only access"),
            (col4, "admin",       "Admin",       "Full system access\nModel monitoring"),
        ]

        for col, role_key, role_label, role_desc in ROLE_CARDS:
            with col:
                st.markdown(f"""
                <div style="
                    background:#161B22; border:1px solid #1C2128;
                    border-top:3px solid #F59E0B; border-radius:10px;
                    padding:1.5rem 1rem; text-align:center; margin-bottom:0.5rem;
                ">
                    <div style="font-family:'Outfit',sans-serif; font-size:1.1rem;
                        font-weight:600; color:#E6EDF3; margin-bottom:0.4rem;">
                        {role_label}
                    </div>
                    <div style="font-family:'DM Mono',monospace; font-size:0.7rem;
                        color:#7D8590; white-space:pre-line; line-height:1.6;">
                        {role_desc}
                    </div>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"Enter as {role_label}", key=f"role_{role_key}"):
                    st.session_state["role"] = role_key
                    st.rerun()
        st.stop()

role = st.session_state["role"]

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"""
    <div style="padding:1rem 0 1.5rem 0;">
        <div style="
            font-family:'DM Mono',monospace; font-size:0.65rem;
            letter-spacing:0.2em; color:#F59E0B; text-transform:uppercase;
            margin-bottom:0.3rem;
        ">⚙ INTELLIGENT DECISION SUPPORT</div>
        <div style="
            font-family:'Outfit',sans-serif; font-size:1.6rem;
            font-weight:700; color:#E6EDF3; letter-spacing:-0.02em;
            line-height:1;
        ">IDSS</div>
        <div style="margin-top:0.8rem;">
            <span style="
                background:#1C2128; border:1px solid #30363D;
                border-left:2px solid #F59E0B;
                font-family:'DM Mono',monospace; font-size:0.68rem;
                color:#F59E0B; padding:0.2rem 0.6rem; border-radius:4px;
                text-transform:uppercase; letter-spacing:0.08em;
            ">{role}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    pages = {
        "New Enquiry": "dashboard/pages/01_new_enquiry.py",
        "Results":     "dashboard/pages/02_results.py",
        "History":     "dashboard/pages/03_history.py",
        "Analogues":   "dashboard/pages/04_analogues.py",
        "Override":    "dashboard/pages/05_override.py",
        "Audit Log":   "dashboard/pages/06_audit_log.py",
    }
    if role == "admin":
        pages["Admin"] = "dashboard/pages/07_admin.py"

    PAGE_ICONS = {
        "New Enquiry": "○",
        "Results":     "◈",
        "History":     "≡",
        "Analogues":   "◎",
        "Override":    "⊘",
        "Audit Log":   "⊞",
        "Admin":       "⚙",
    }

    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "New Enquiry"

    current_page = st.session_state["current_page"]

    for page_name in pages:
        is_active  = current_page == page_name
        css_class  = "nav-btn nav-btn-active" if is_active else "nav-btn"
        icon       = PAGE_ICONS.get(page_name, "○")

        # Inject per-button class via a wrapper div keyed to the button key
        st.markdown(
            f'<div class="{css_class}" id="wrap-nav-{page_name.replace(" ","-")}">',
            unsafe_allow_html=True,
        )
        clicked = st.button(
            f"{icon}  {page_name}",
            key=f"nav_{page_name}",
            use_container_width=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        if clicked:
            st.session_state["current_page"] = page_name
            st.rerun()

    st.divider()

    # Switch role — muted ghost button
    st.markdown('<div class="switch-btn">', unsafe_allow_html=True)
    if st.button("⇠  Switch Role", use_container_width=True, key="switch_role"):
        del st.session_state["role"]
        st.session_state["current_page"] = "New Enquiry"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("""
    <div style="
        position:fixed; bottom:1.5rem;
        font-family:'DM Mono',monospace; font-size:0.65rem;
        color:#30363D; letter-spacing:0.05em;
    ">v1.0 — INTERNAL USE ONLY</div>
    """, unsafe_allow_html=True)

# ── Page routing ──────────────────────────────────────────────────────────────
import importlib.util

current   = st.session_state.get("current_page", "New Enquiry")
page_file = pages.get(current)
if page_file:
    spec = importlib.util.spec_from_file_location("page", page_file)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)