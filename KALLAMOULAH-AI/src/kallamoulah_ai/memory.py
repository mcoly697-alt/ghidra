"""Bounded, in-process conversation memory."""

from __future__ import annotations

import threading
import time
from collections import OrderedDict

Message = dict[str, str]


class ConversationMemory:
    """Ephemeral opt-in memory limited by session count and exchange count."""

    def __init__(
        self,
        enabled: bool,
        max_sessions: int = 100,
        max_exchanges: int = 6,
        ttl_seconds: int = 3600,
    ) -> None:
        self.enabled = enabled
        self.max_sessions = max_sessions
        self.max_messages = max_exchanges * 2
        self.ttl_seconds = ttl_seconds
        self._sessions: OrderedDict[str, tuple[float, list[Message]]] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, session_id: str) -> list[Message]:
        if not self.enabled:
            return []
        now = time.monotonic()
        with self._lock:
            self._remove_expired(now)
            entry = self._sessions.pop(session_id, None)
            if entry is None:
                return []
            self._sessions[session_id] = (now, entry[1])
            return [message.copy() for message in entry[1]]

    def add_exchange(
        self, session_id: str, user_message: str, assistant_message: str
    ) -> None:
        if not self.enabled:
            return
        now = time.monotonic()
        with self._lock:
            self._remove_expired(now)
            entry = self._sessions.pop(session_id, None)
            messages = entry[1] if entry else []
            messages.extend(
                (
                    {"role": "user", "content": user_message},
                    {"role": "assistant", "content": assistant_message},
                )
            )
            messages = messages[-self.max_messages :]
            self._sessions[session_id] = (now, messages)
            while len(self._sessions) > self.max_sessions:
                self._sessions.popitem(last=False)

    def _remove_expired(self, now: float) -> None:
        expired = [
            session_id
            for session_id, (last_used, _) in self._sessions.items()
            if now - last_used > self.ttl_seconds
        ]
        for session_id in expired:
            del self._sessions[session_id]
