"""UI and formatting utilities."""

from __future__ import annotations

from datetime import datetime
from typing import List

import pandas as pd

from models import Player, PlayerStatus


def format_joined_time(dt: datetime) -> str:
    """Format a datetime for display in the queue table."""
    return dt.strftime("%H:%M:%S")


def players_to_dataframe(players: List[Player]) -> pd.DataFrame:
    """Convert a list of players to a display DataFrame."""
    if not players:
        return pd.DataFrame(
            columns=["Queue", "Name", "Status", "Joined Time"]
        )
    rows = [
        {
            "Queue": f"#{p.queue_number}",
            "Name": p.name,
            "Status": p.status_label(),
            "Joined Time": format_joined_time(p.joined_at),
            "_id": p.id,
            "_raw_status": p.status.value,
        }
        for p in players
    ]
    return pd.DataFrame(rows)


def registration_status_badge(is_open: bool) -> str:
    """Return HTML badge for registration open/closed state."""
    if is_open:
        return (
            '<span style="background:#1b4332;color:#95d5b2;padding:6px 14px;'
            'border-radius:20px;font-weight:600;font-size:0.95rem;">'
            "🟢 Registration Open</span>"
        )
    return (
        '<span style="background:#5c1a1a;color:#ffb4b4;padding:6px 14px;'
        'border-radius:20px;font-weight:600;font-size:0.95rem;">'
        "🔴 Registration Closed</span>"
    )


def success_message(player: Player) -> str:
    """Build the post-registration success message."""
    badge = (
        "🟢 Confirmed"
        if player.status == PlayerStatus.CONFIRMED
        else "🟡 Waiting"
    )
    return (
        f"✅ **Registration Successful!**\n\n"
        f"**Queue Number:** #{player.queue_number}\n\n"
        f"**Status:** {badge}"
    )
