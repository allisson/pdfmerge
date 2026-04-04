"""Tests for FastAPI session dependency."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi import Request

from app.dependencies import SessionContext
from app.dependencies import _resolve_session as get_session


@pytest.fixture()
def data_dir(tmp_path: Path) -> Path:
    """Temporary data directory."""
    d = tmp_path / "data"
    d.mkdir()
    return d


def make_request(cookies: dict[str, str] | None = None) -> Request:
    """Create a mock Request with given cookies."""
    req = MagicMock(spec=Request)
    req.cookies = cookies or {}
    return req


class TestGetSession:
    async def test_creates_new_session_when_no_cookie(self, data_dir: Path) -> None:
        request = make_request()
        ctx = await get_session(request, data_dir=data_dir)
        assert isinstance(ctx, SessionContext)
        assert ctx.session_id
        assert ctx.is_new is True

    async def test_restores_existing_session_from_cookie(self, data_dir: Path) -> None:
        # Create a session first
        ctx1 = await get_session(make_request(), data_dir=data_dir)
        session_id = ctx1.session_id

        # Restore it via cookie
        request = make_request(cookies={"session_id": session_id})
        ctx2 = await get_session(request, data_dir=data_dir)
        assert ctx2.session_id == session_id
        assert ctx2.is_new is False

    async def test_creates_new_session_for_invalid_cookie(self, data_dir: Path) -> None:
        request = make_request(cookies={"session_id": "invalid-uuid"})
        ctx = await get_session(request, data_dir=data_dir)
        assert ctx.is_new is True
        assert ctx.session_id != "invalid-uuid"

    async def test_creates_new_session_for_nonexistent_cookie(self, data_dir: Path) -> None:
        import uuid

        fake_id = str(uuid.uuid7())
        request = make_request(cookies={"session_id": fake_id})
        ctx = await get_session(request, data_dir=data_dir)
        assert ctx.is_new is True

    async def test_session_path_is_valid_directory(self, data_dir: Path) -> None:
        ctx = await get_session(make_request(), data_dir=data_dir)
        assert ctx.session_path.is_dir()


class TestSessionContext:
    def test_session_context_attributes(self, data_dir: Path) -> None:
        session_path = data_dir / "test-session"
        session_path.mkdir()
        ctx = SessionContext(
            session_id="test-session",
            session_path=session_path,
            is_new=True,
        )
        assert ctx.session_id == "test-session"
        assert ctx.session_path == session_path
        assert ctx.is_new is True
