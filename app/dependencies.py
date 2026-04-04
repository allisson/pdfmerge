"""FastAPI dependencies for the PDF Merge application."""

import os
from dataclasses import dataclass
from pathlib import Path

from fastapi import Request

from app.services.session import SessionService

_default_data_dir = Path(os.environ.get("DATA_DIR", "/data"))
# Fall back to a local ./data directory when /data doesn't exist (local dev)
if not _default_data_dir.exists() and not os.environ.get("DATA_DIR"):
    _default_data_dir = Path(__file__).parent.parent / "data"
    _default_data_dir.mkdir(exist_ok=True)

DATA_DIR = _default_data_dir


@dataclass
class SessionContext:
    """Context object injected into route handlers."""

    session_id: str
    session_path: Path
    is_new: bool


async def get_session(request: Request) -> SessionContext:
    """FastAPI dependency that restores or creates a session.

    Reads the ``session_id`` cookie. If it refers to a valid existing
    session directory, restores that session. Otherwise creates a new one.

    Args:
        request: The incoming HTTP request.

    Returns:
        A :class:`SessionContext` with the active session details.
    """
    return await _resolve_session(request, DATA_DIR)


async def _resolve_session(request: Request, data_dir: Path) -> SessionContext:
    """Internal session resolution logic, injectable for testing."""
    service = SessionService(data_dir=data_dir)
    cookie_value = request.cookies.get("session_id", "")

    if cookie_value and service.validate_session(cookie_value):
        return SessionContext(
            session_id=cookie_value,
            session_path=service.get_session_path(cookie_value),
            is_new=False,
        )

    session_id = service.create_session()
    return SessionContext(
        session_id=session_id,
        session_path=service.get_session_path(session_id),
        is_new=True,
    )
