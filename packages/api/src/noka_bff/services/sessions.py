"""In-memory chat session store with bounded history.

Sufficient for single-process demo deployments; swap for a persistent store
for multi-replica production use.
"""

from collections import OrderedDict
from time import time
from uuid import uuid4

ROLE_USER = "user"
ROLE_ASSISTANT = "assistant"
PREVIEW_MAX_LENGTH = 60


class SessionStore:
    """Bounded store mapping session id -> message history."""

    def __init__(self, max_sessions: int, max_messages: int) -> None:
        self._max_sessions = max_sessions
        self._max_messages = max_messages
        # session id -> {"created_at": float, "messages": list[dict]}
        self._sessions: OrderedDict[str, dict] = OrderedDict()

    def create(self) -> str:
        session_id = uuid4().hex
        self._sessions[session_id] = {"created_at": time(), "messages": []}
        self._evict_oldest()
        return session_id

    def exists(self, session_id: str) -> bool:
        return session_id in self._sessions

    def _entry(self, session_id: str) -> dict:
        """Live entry for the id, creating (and evicting) unknown ids."""
        entry = self._sessions.get(session_id)
        if entry is None:
            entry = {"created_at": time(), "messages": []}
            self._sessions[session_id] = entry
            self._evict_oldest()
        self._sessions.move_to_end(session_id)
        return entry

    def history(self, session_id: str) -> list[dict]:
        """Return the stored history, re-creating unknown session ids."""
        return self._entry(session_id)["messages"]

    def append(self, session_id: str, message: dict) -> None:
        history = self.history(session_id)
        history.append(message)
        if len(history) > self._max_messages:
            del history[: len(history) - self._max_messages]

    def summary(self) -> list[dict]:
        """List sessions (oldest first) with id, preview, time, message count."""

        def preview(messages: list[dict]) -> str:
            first_user = next(
                (message["content"] for message in messages if message["role"] == ROLE_USER), ""
            )
            return first_user[:PREVIEW_MAX_LENGTH]

        return [
            {
                "id": session_id,
                "preview": preview(entry["messages"]),
                "created_at": entry["created_at"],
                "message_count": len(entry["messages"]),
            }
            for session_id, entry in self._sessions.items()
        ]

    def get(self, session_id: str) -> list[dict] | None:
        """Stored history copy, or None when the session id is unknown."""
        if session_id not in self._sessions:
            return None
        return list(self._entry(session_id)["messages"])

    def delete(self, session_id: str) -> bool:
        """Remove a session; False when the session id is unknown."""
        if session_id not in self._sessions:
            return False
        del self._sessions[session_id]
        return True

    def _evict_oldest(self) -> None:
        while len(self._sessions) > self._max_sessions:
            self._sessions.popitem(last=False)
