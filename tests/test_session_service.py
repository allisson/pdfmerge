"""Tests for session service."""

import uuid
from pathlib import Path

import pytest

from app.services.session import SessionService


@pytest.fixture()
def data_dir(tmp_path: Path) -> Path:
    """Temporary data directory."""
    d = tmp_path / "data"
    d.mkdir()
    return d


@pytest.fixture()
def service(data_dir: Path) -> SessionService:
    """Session service instance with temp data dir."""
    return SessionService(data_dir=data_dir)


class TestCreateSession:
    def test_returns_uuidv7_string(self, service: SessionService) -> None:
        session_id = service.create_session()
        parsed = uuid.UUID(session_id)
        assert parsed.version == 7

    def test_creates_session_directory(self, service: SessionService, data_dir: Path) -> None:
        session_id = service.create_session()
        assert (data_dir / session_id).is_dir()

    def test_each_call_creates_unique_session(self, service: SessionService) -> None:
        id1 = service.create_session()
        id2 = service.create_session()
        assert id1 != id2


class TestValidateSession:
    def test_valid_session_returns_true(self, service: SessionService, data_dir: Path) -> None:
        session_id = service.create_session()
        assert service.validate_session(session_id) is True

    def test_nonexistent_session_returns_false(self, service: SessionService) -> None:
        fake_id = str(uuid.uuid7())
        assert service.validate_session(fake_id) is False

    def test_invalid_uuid_returns_false(self, service: SessionService) -> None:
        assert service.validate_session("not-a-uuid") is False

    def test_empty_string_returns_false(self, service: SessionService) -> None:
        assert service.validate_session("") is False

    def test_path_traversal_attempt_returns_false(self, service: SessionService) -> None:
        assert service.validate_session("../etc/passwd") is False


class TestGetSessionPath:
    def test_returns_correct_path(self, service: SessionService, data_dir: Path) -> None:
        session_id = service.create_session()
        path = service.get_session_path(session_id)
        assert path == data_dir / session_id

    def test_raises_for_invalid_session(self, service: SessionService) -> None:
        with pytest.raises(ValueError, match="Invalid session"):
            service.get_session_path("not-a-valid-session")
