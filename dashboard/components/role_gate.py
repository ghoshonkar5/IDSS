import streamlit as st

VALID_ROLES = {"sales", "engineering", "management", "admin"}

def get_role() -> str:
    return st.session_state.get("role", "sales")

def require_role(minimum_role: str) -> bool:
    hierarchy = {"sales": 0, "engineering": 1, "management": 2, "admin": 3}
    current = get_role()
    return hierarchy.get(current, 0) >= hierarchy.get(minimum_role, 0)