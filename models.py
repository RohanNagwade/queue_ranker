"""Data models for the football match registration queue."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
import uuid


class PlayerStatus(str, Enum):
    """Possible states for a registered player."""

    CONFIRMED = "Confirmed"
    WAITING = "Waiting"
    REMOVED = "Removed"


@dataclass
class Player:
    """A player registered in the queue."""

    name: str
    queue_number: int
    status: PlayerStatus
    joined_at: datetime
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def is_active(self) -> bool:
        """Return True if the player is still in the queue (not removed)."""
        return self.status != PlayerStatus.REMOVED

    def status_label(self) -> str:
        """Human-readable status with emoji badge."""
        if self.status == PlayerStatus.CONFIRMED:
            return "🟢 Confirmed"
        if self.status == PlayerStatus.WAITING:
            return "🟡 Waiting"
        return "🔴 Removed"
