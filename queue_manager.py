"""Thread-safe in-memory queue manager for player registration."""

from __future__ import annotations

import threading
import uuid
from datetime import datetime
from typing import List, Optional, Tuple

from models import Player, PlayerStatus


class QueueManager:
    """
    Manages player registration with strict FCFS ordering.

    All mutating operations acquire ``self._lock`` so concurrent
    ``register_player`` calls cannot assign duplicate or skipped
    queue numbers.
    """

    def __init__(self, capacity: int = 14) -> None:
        self._lock = threading.Lock()
        self._players: List[Player] = []
        self._capacity = capacity
        self._next_queue_number = 1
        self._registration_open = True
        self._session_id = str(uuid.uuid4())

    # ------------------------------------------------------------------
    # Properties (read-only snapshots; callers should not mutate)
    # ------------------------------------------------------------------

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def registration_open(self) -> bool:
        return self._registration_open

    @property
    def next_queue_number(self) -> int:
        return self._next_queue_number

    @property
    def session_id(self) -> str:
        """Unique id for the current match session; changes on admin reset."""
        return self._session_id

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    def register_player(self, name: str) -> Tuple[Optional[Player], Optional[str]]:
        """
        Atomically assign the next queue number and register a player.

        Returns ``(player, None)`` on success or ``(None, error_message)``.
        """
        cleaned = name.strip()
        if not cleaned:
            return None, "Please enter a name."

        with self._lock:
            if not self._registration_open:
                return None, "Registration is currently closed."

            # Prevent duplicate active registrations (case-insensitive).
            for existing in self._players:
                if (
                    existing.is_active()
                    and existing.name.lower() == cleaned.lower()
                ):
                    return None, f"'{cleaned}' is already registered."

            queue_number = self._next_queue_number
            self._next_queue_number += 1

            confirmed_count = self._count_confirmed_unlocked()
            status = (
                PlayerStatus.CONFIRMED
                if confirmed_count < self._capacity
                else PlayerStatus.WAITING
            )

            player = Player(
                name=cleaned,
                queue_number=queue_number,
                status=status,
                joined_at=datetime.now(),
            )
            self._players.append(player)
            return player, None

    # ------------------------------------------------------------------
    # Admin operations
    # ------------------------------------------------------------------

    def set_capacity(self, capacity: int) -> Optional[str]:
        """Update capacity; must be at least 1."""
        if capacity < 1:
            return "Capacity must be at least 1."
        with self._lock:
            self._capacity = capacity
            self._reconcile_statuses_unlocked()
        return None

    def open_registration(self) -> None:
        with self._lock:
            self._registration_open = True

    def close_registration(self) -> None:
        with self._lock:
            self._registration_open = False

    def remove_player(self, player_id: str) -> Optional[str]:
        """
        Mark a player as removed.

        If the removed player was Confirmed, the earliest Waiting player
        (lowest queue number) is promoted to Confirmed. Queue numbers
        never change.
        """
        with self._lock:
            player = self._find_by_id_unlocked(player_id)
            if player is None:
                return "Player not found."
            if player.status == PlayerStatus.REMOVED:
                return "Player is already removed."

            was_confirmed = player.status == PlayerStatus.CONFIRMED
            player.status = PlayerStatus.REMOVED

            if was_confirmed:
                self._promote_first_waiting_unlocked()
        return None

    def reset_session(self) -> None:
        """Clear all players and reset counters."""
        with self._lock:
            self._players.clear()
            self._next_queue_number = 1
            self._registration_open = True
            self._session_id = str(uuid.uuid4())

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def get_all_players(self, include_removed: bool = False) -> List[Player]:
        """Return a snapshot of players sorted by queue number."""
        with self._lock:
            players = list(self._players)
        players.sort(key=lambda p: p.queue_number)
        if not include_removed:
            players = [p for p in players if p.is_active()]
        return players

    def search_players(self, query: str) -> List[Player]:
        """Search active players by name (case-insensitive substring)."""
        query = query.strip().lower()
        if not query:
            return self.get_all_players()
        return [
            p
            for p in self.get_all_players()
            if query in p.name.lower()
        ]

    def get_statistics(self) -> dict:
        """Return live registration statistics."""
        with self._lock:
            active = [p for p in self._players if p.is_active()]
            confirmed = sum(1 for p in active if p.status == PlayerStatus.CONFIRMED)
            waiting = sum(1 for p in active if p.status == PlayerStatus.WAITING)
        return {
            "total": len(active),
            "confirmed": confirmed,
            "waiting": waiting,
            "capacity": self._capacity,
        }

    # ------------------------------------------------------------------
    # Internal helpers (must be called while holding ``self._lock``)
    # ------------------------------------------------------------------

    def _count_confirmed_unlocked(self) -> int:
        return sum(
            1
            for p in self._players
            if p.is_active() and p.status == PlayerStatus.CONFIRMED
        )

    def _find_by_id_unlocked(self, player_id: str) -> Optional[Player]:
        for player in self._players:
            if player.id == player_id:
                return player
        return None

    def _promote_first_waiting_unlocked(self) -> None:
        """Promote the waiting player with the lowest queue number."""
        waiting = [
            p
            for p in self._players
            if p.is_active() and p.status == PlayerStatus.WAITING
        ]
        if not waiting:
            return
        waiting.sort(key=lambda p: p.queue_number)
        waiting[0].status = PlayerStatus.CONFIRMED

    def _reconcile_statuses_unlocked(self) -> None:
        """
        Re-evaluate Confirmed vs Waiting after a capacity change.

        Active players are sorted by queue number. The first ``capacity``
        receive Confirmed; the rest receive Waiting.
        """
        active = sorted(
            (p for p in self._players if p.is_active()),
            key=lambda p: p.queue_number,
        )
        for index, player in enumerate(active):
            player.status = (
                PlayerStatus.CONFIRMED
                if index < self._capacity
                else PlayerStatus.WAITING
            )


# ------------------------------------------------------------------
# Process-wide singleton (shared across all Streamlit sessions)
# ------------------------------------------------------------------

_manager: Optional[QueueManager] = None
_singleton_lock = threading.Lock()


def get_queue_manager() -> QueueManager:
    """Return the shared QueueManager instance (lazy initialisation)."""
    global _manager
    if _manager is None:
        with _singleton_lock:
            if _manager is None:
                _manager = QueueManager()
    return _manager
