"""
Football Match Queue Registration — Streamlit application.

Run with: streamlit run app.py
"""

from __future__ import annotations

from datetime import timedelta
from typing import Optional

import streamlit as st
import streamlit.components.v1 as components

from admin_auth import logout_admin, render_admin_gate
from export import (
    export_filename,
    players_to_csv,
    players_to_json,
    players_to_whatsapp,
)
from models import Player
from queue_manager import QueueManager, get_queue_manager
from utils import (
    players_to_dataframe,
    registration_status_badge,
    success_message,
)

REGISTERED_MATCH_SESSION_KEY = "registered_match_session_id"
LAST_REGISTERED_PLAYER_KEY = "last_registered"

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Football Match Registration",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Global styles (dark-mode friendly)
# ---------------------------------------------------------------------------

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; max-width: 1100px; }
    .stat-card {
        background: rgba(128,128,128,0.12);
        border: 1px solid rgba(128,128,128,0.25);
        border-radius: 12px;
        padding: 1rem 1.25rem;
        text-align: center;
    }
    .stat-card .value {
        font-size: 2rem;
        font-weight: 700;
        line-height: 1.2;
    }
    .stat-card .label {
        font-size: 0.85rem;
        opacity: 0.75;
        margin-top: 0.25rem;
    }
    .capacity-card {
        background: rgba(46,125,50,0.15);
        border: 1px solid rgba(46,125,50,0.35);
        border-radius: 12px;
        padding: 1rem 1.25rem;
    }
    .success-box {
        background: rgba(46,125,50,0.18);
        border: 1px solid rgba(46,125,50,0.45);
        border-radius: 12px;
        padding: 1.25rem;
        margin: 1rem 0;
    }
    div[data-testid="stForm"] {
        border: 1px solid rgba(128,128,128,0.25);
        border-radius: 12px;
        padding: 1rem;
    }
    @media (max-width: 768px) {
        .stat-card .value { font-size: 1.5rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

manager = get_queue_manager()


def browser_has_registered_this_match() -> bool:
    """True if this browser already joined during the current admin session."""
    return (
        st.session_state.get(REGISTERED_MATCH_SESSION_KEY) == manager.session_id
    )


def get_browser_registered_player() -> Optional[Player]:
    """Return the player this browser registered, if still in the queue."""
    if not browser_has_registered_this_match():
        return None
    player_id = st.session_state.get(LAST_REGISTERED_PLAYER_KEY)
    if not player_id:
        return None
    return next(
        (p for p in manager.get_all_players() if p.id == player_id),
        None,
    )


def mark_browser_registered(player_id: str, queue_manager: QueueManager) -> None:
    """Lock this browser to one registration until admin resets the session."""
    st.session_state[REGISTERED_MATCH_SESSION_KEY] = queue_manager.session_id
    st.session_state[LAST_REGISTERED_PLAYER_KEY] = player_id


# ---------------------------------------------------------------------------
# Sidebar — Admin panel
# ---------------------------------------------------------------------------


def render_admin_panel() -> None:
    """Render admin controls in the sidebar (requires prior authentication)."""
    st.sidebar.header("⚙️ Admin Panel")

    stats = manager.get_statistics()

    # Capacity
    st.sidebar.subheader("Capacity")
    new_capacity = st.sidebar.number_input(
        "Player capacity",
        min_value=1,
        max_value=100,
        value=stats["capacity"],
        step=1,
        help="Maximum number of confirmed players.",
    )
    if st.sidebar.button("Update Capacity", use_container_width=True):
        error = manager.set_capacity(int(new_capacity))
        if error:
            st.sidebar.error(error)
        else:
            st.sidebar.success(f"Capacity set to {int(new_capacity)}.")
            st.rerun()

    st.sidebar.divider()

    # Registration toggle
    st.sidebar.subheader("Registration")
    col_open, col_close = st.sidebar.columns(2)
    with col_open:
        if st.sidebar.button("Open", use_container_width=True, key="admin_open"):
            manager.open_registration()
            st.toast("Registration opened!", icon="🟢")
            st.rerun()
    with col_close:
        if st.sidebar.button("Close", use_container_width=True, key="admin_close"):
            manager.close_registration()
            st.toast("Registration closed!", icon="🔴")
            st.rerun()

    st.sidebar.divider()

    # Remove players
    st.sidebar.subheader("Remove Player")
    active_players = manager.get_all_players()
    if active_players:
        remove_options = {
            f"#{p.queue_number} — {p.name}": p.id for p in active_players
        }
        selected = st.sidebar.selectbox(
            "Select player",
            options=list(remove_options.keys()),
            key="remove_select",
        )
        if st.sidebar.button("Remove Player", use_container_width=True):
            player_id = remove_options[selected]
            error = manager.remove_player(player_id)
            if error:
                st.sidebar.error(error)
            else:
                st.toast(f"Removed {selected.split(' — ', 1)[1]}", icon="🗑️")
                st.rerun()
    else:
        st.sidebar.info("No players to remove.")

    st.sidebar.divider()

    # Reset
    st.sidebar.subheader("Session")
    if st.sidebar.button(
        "Reset Session",
        type="primary",
        use_container_width=True,
        help="Clears all registrations and resets the queue.",
    ):
        manager.reset_session()
        st.toast("Session reset!", icon="🔄")
        st.rerun()

    st.sidebar.divider()

    # Exports
    st.sidebar.subheader("Export")
    export_players = manager.get_all_players()

    st.sidebar.download_button(
        label="📥 Download CSV",
        data=players_to_csv(export_players),
        file_name=export_filename("football_players", "csv"),
        mime="text/csv",
        use_container_width=True,
    )
    st.sidebar.download_button(
        label="📥 Download JSON",
        data=players_to_json(export_players),
        file_name=export_filename("football_players", "json"),
        mime="application/json",
        use_container_width=True,
    )

    whatsapp_text = players_to_whatsapp(export_players)
    st.sidebar.download_button(
        label="📥 Download WhatsApp List",
        data=whatsapp_text,
        file_name=export_filename("football_players", "txt"),
        mime="text/plain",
        use_container_width=True,
    )

    st.sidebar.text_area(
        "WhatsApp Preview",
        value=whatsapp_text,
        height=200,
        disabled=True,
    )

    # Copy to clipboard button (client-side JS)
    components.html(
        f"""
        <button id="copyBtn" style="
            width:100%;padding:0.5rem 1rem;border-radius:0.5rem;
            border:1px solid rgba(128,128,128,0.4);cursor:pointer;
            background:rgba(128,128,128,0.15);font-size:0.9rem;">
            📋 Copy WhatsApp List
        </button>
        <p id="copyMsg" style="text-align:center;font-size:0.8rem;margin-top:0.4rem;"></p>
        <script>
        const text = {whatsapp_text!r};
        document.getElementById('copyBtn').addEventListener('click', () => {{
            navigator.clipboard.writeText(text).then(() => {{
                document.getElementById('copyMsg').textContent = '✅ Copied!';
                setTimeout(() => document.getElementById('copyMsg').textContent = '', 2000);
            }});
        }});
        </script>
        """,
        height=80,
    )


if render_admin_gate():
    render_admin_panel()
    if st.sidebar.button("Logout", use_container_width=True):
        logout_admin()
        st.toast("Logged out", icon="🔒")
        st.rerun()


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.title("⚽ Football Match Registration")
st.markdown(
    registration_status_badge(manager.registration_open),
    unsafe_allow_html=True,
)
st.markdown("")


@st.fragment(run_every=timedelta(seconds=3))
def live_stats() -> None:
    """Auto-refreshing live statistics."""
    stats = manager.get_statistics()
    c1, c2, c3, c4 = st.columns(4)
    cards = [
        (c1, stats["total"], "Total Registered"),
        (c2, stats["confirmed"], "Confirmed"),
        (c3, stats["waiting"], "Waiting"),
        (c4, stats["capacity"], "Capacity"),
    ]
    for col, value, label in cards:
        with col:
            st.markdown(
                f'<div class="stat-card">'
                f'<div class="value">{value}</div>'
                f'<div class="label">{label}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown(
        f'<div class="capacity-card">'
        f"<strong>Confirmed:</strong> {stats['confirmed']} / {stats['capacity']} "
        f"&nbsp;|&nbsp; <strong>Waiting:</strong> {stats['waiting']} Players"
        f"</div>",
        unsafe_allow_html=True,
    )


live_stats()
st.markdown("")


# ---------------------------------------------------------------------------
# Registration form (one join per browser per match session)
# ---------------------------------------------------------------------------

registered_player = get_browser_registered_player()

if registered_player:
    st.success(success_message(registered_player))
    st.info(
        "You are already registered for this session. "
        "The registration form is hidden on this browser."
    )
elif browser_has_registered_this_match():
    st.warning(
        "You already registered from this browser for this session. "
        "You cannot join again until the admin starts a new session."
    )
else:
    with st.form("registration_form", clear_on_submit=True):
        player_name = st.text_input(
            "Name",
            placeholder="Enter your name",
            max_chars=80,
        )
        submitted = st.form_submit_button(
            "Join Queue",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        if browser_has_registered_this_match():
            st.error(
                "You have already registered from this browser for this session."
            )
        else:
            player, error = manager.register_player(player_name)
            if error:
                st.error(error)
            else:
                mark_browser_registered(player.id, manager)
                st.balloons()
                st.toast(
                    f"Welcome, {player.name}! Queue #{player.queue_number}",
                    icon="✅",
                )
                st.rerun()

st.markdown("")


# ---------------------------------------------------------------------------
# Live queue table (auto-refreshes every 3 seconds)
# ---------------------------------------------------------------------------


@st.fragment(run_every=timedelta(seconds=3))
def live_queue() -> None:
    """Auto-refreshing queue display with search."""
    search_query = st.text_input(
        "🔍 Search by name",
        placeholder="Type a name to filter…",
        key="search_box",
    )

    players = manager.search_players(search_query)
    df = players_to_dataframe(players)

    st.subheader("Player Queue")
    if df.empty:
        st.info("No players registered yet. Be the first to join!")
    else:
        display_df = df[["Queue", "Name", "Status", "Joined Time"]]
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            height=min(50 + len(display_df) * 38, 500),
        )

    st.caption("🔄 Queue refreshes automatically every 3 seconds")


live_queue()
