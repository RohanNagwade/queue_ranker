"""Export helpers for CSV, JSON, and WhatsApp-formatted lists."""

from __future__ import annotations

import json
from datetime import datetime
from io import StringIO
from typing import List

import pandas as pd

from models import Player, PlayerStatus


def players_to_csv(players: List[Player]) -> str:
    """Generate CSV content for the player list."""
    rows = [
        {
            "Queue": p.queue_number,
            "Name": p.name,
            "Status": p.status.value,
            "Joined Time": p.joined_at.isoformat(),
        }
        for p in players
    ]
    df = pd.DataFrame(rows)
    buffer = StringIO()
    df.to_csv(buffer, index=False)
    return buffer.getvalue()


def players_to_json(players: List[Player]) -> str:
    """Generate JSON content for the player list."""
    payload = [
        {
            "queue": p.queue_number,
            "name": p.name,
            "status": p.status.value,
            "joined_at": p.joined_at.isoformat(),
            "id": p.id,
        }
        for p in players
    ]
    return json.dumps(payload, indent=2)


def players_to_whatsapp(players: List[Player]) -> str:
    """Generate a WhatsApp-ready formatted player list."""
    confirmed = [
        p for p in players if p.status == PlayerStatus.CONFIRMED
    ]
    waiting = [p for p in players if p.status == PlayerStatus.WAITING]

    lines = ["Football Match Players", ""]

    lines.append("✅ Confirmed")
    if confirmed:
        for p in confirmed:
            lines.append(f"{p.queue_number}. {p.name}")
    else:
        lines.append("(none)")
    lines.append("")

    lines.append("Waiting List")
    if waiting:
        for p in waiting:
            lines.append(f"{p.queue_number}. {p.name}")
    else:
        lines.append("(none)")

    return "\n".join(lines)


def export_filename(prefix: str, extension: str) -> str:
    """Build a timestamped download filename."""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{stamp}.{extension}"
