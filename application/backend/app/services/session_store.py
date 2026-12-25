from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from app.config import settings


class SessionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class Session:
    id: str
    status: SessionStatus
    image_path: Path
    progress: int = 0
    message: str = ""
    result: dict[str, Any] | None = None
    error: str | None = None
    created_at: float = field(default_factory=time.time)


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}

    def create(self, image_bytes: bytes, suffix: str = ".png") -> Session:
        session_id = uuid.uuid4().hex[:12]
        path = settings.upload_dir / f"{session_id}{suffix}"
        path.write_bytes(image_bytes)
        session = Session(id=session_id, status=SessionStatus.PENDING, image_path=path)
        self._sessions[session_id] = session
        return session

    def get(self, session_id: str) -> Session | None:
        session = self._sessions.get(session_id)
        if session and time.time() - session.created_at > settings.session_ttl_seconds:
            del self._sessions[session_id]
            return None
        return session

    def update(self, session: Session) -> None:
        self._sessions[session.id] = session


store = SessionStore()
