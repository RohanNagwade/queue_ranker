"""Admin authentication for the Streamlit sidebar."""

from __future__ import annotations

import hmac
import os
from typing import Optional

import streamlit as st

ADMIN_SESSION_KEY = "admin_authenticated"


def get_admin_password() -> Optional[str]:
    """
    Load the admin password from Streamlit secrets or the environment.

    Priority:
    1. st.secrets["admin"]["password"]  (local + Streamlit Cloud)
    2. ADMIN_PASSWORD environment variable
    """
    try:
        password = st.secrets.get("admin", {}).get("password")
        if password:
            return str(password)
    except (FileNotFoundError, KeyError, AttributeError):
        pass

    env_password = os.environ.get("ADMIN_PASSWORD")
    return env_password if env_password else None


def is_admin_authenticated() -> bool:
    """Return True if this browser session has unlocked the admin panel."""
    return bool(st.session_state.get(ADMIN_SESSION_KEY))


def login_admin(password: str) -> bool:
    """Validate password and mark the session as admin-authenticated."""
    expected = get_admin_password()
    if not expected:
        return False
    if hmac.compare_digest(password, expected):
        st.session_state[ADMIN_SESSION_KEY] = True
        return True
    return False


def logout_admin() -> None:
    """Clear admin authentication for this browser session."""
    st.session_state[ADMIN_SESSION_KEY] = False


def render_admin_gate() -> bool:
    """
    Show login UI or confirm the user is already authenticated.

    Returns True when admin controls may be shown.
    """
    if is_admin_authenticated():
        return True

    st.sidebar.header("🔒 Admin Login")

    if not get_admin_password():
        st.sidebar.warning(
            "Admin password is not configured yet. "
            "Add it to `.streamlit/secrets.toml` or set `ADMIN_PASSWORD`."
        )
        st.sidebar.code(
            "[admin]\n"
            'password = "choose-a-strong-password"',
            language="toml",
        )
        return False

    with st.sidebar.form("admin_login_form"):
        entered = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Unlock Admin", use_container_width=True)

    if submitted:
        if login_admin(entered):
            st.toast("Admin access granted", icon="🔓")
            st.rerun()
        st.sidebar.error("Incorrect password.")

    return False
