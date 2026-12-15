"""Tests for session router endpoints."""

import uuid
from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from app.dependencies import SessionContext, get_session
from app.main import app


@pytest.fixture()
def data_dir(tmp_path: Path) -> Path:
    """Temporary data directory."""
    d = tmp_path / "data"
    d.mkdir()
    return d


@pytest.fixture()
def client(data_dir: Path) -> TestClient:
    """Test client with session dependency overridden to use tmp data dir."""

    async def override_get_session(request: Request) -> SessionContext:  # type: ignore[override]
        from app.services.session import SessionService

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

    app.dependency_overrides[get_session] = override_get_session
    yield TestClient(app, raise_server_exceptions=True)
    app.dependency_overrides.clear()


class TestIndexEndpoint:
    def test_returns_200(self, client: TestClient) -> None:
        response = client.get("/")
        assert response.status_code == 200

    def test_merge_form_has_title_field(self, client: TestClient) -> None:
        response = client.get("/")
        assert 'name="title"' in response.text

    def test_sets_session_cookie(self, client: TestClient) -> None:
        response = client.get("/")
        assert "session_id" in response.cookies

    def test_session_cookie_is_valid_uuid7(self, client: TestClient) -> None:
        response = client.get("/")
        cookie_value = response.cookies.get("session_id")
        assert cookie_value is not None
        parsed = uuid.UUID(cookie_value)
        assert parsed.version == 7

    def test_returns_html(self, client: TestClient) -> None:
        response = client.get("/")
        assert "text/html" in response.headers["content-type"]


class TestSessionEndEndpoint:
    def test_end_session_delete_removes_directory(self, client: TestClient, data_dir: Path) -> None:
        # Get a session
        response = client.get("/")
        session_id = response.cookies.get("session_id")
        assert session_id is not None
        session_path = data_dir / session_id
        assert session_path.is_dir()

        # End session with delete
        response = client.post("/session/end", data={"action": "delete"})
        assert response.status_code in (200, 303)
        assert not session_path.exists()

    def test_end_session_keep_preserves_directory(self, client: TestClient, data_dir: Path) -> None:
        response = client.get("/")
        session_id = response.cookies.get("session_id")
        assert session_id is not None
        session_path = data_dir / session_id

        response = client.post("/session/end", data={"action": "keep"})
        assert response.status_code in (200, 303)
        assert session_path.is_dir()

    def test_end_session_clears_cookie(self, client: TestClient) -> None:
        client.get("/")
        # Don't follow the redirect so we can inspect the delete_cookie header
        response = client.post(
            "/session/end",
            data={"action": "delete"},
            follow_redirects=False,
        )
        assert response.status_code == 303
        # The Set-Cookie header should expire/delete the session_id cookie
        set_cookie = response.headers.get("set-cookie", "")
        assert "session_id" in set_cookie
        is_expired = (
            "Max-Age=0" in set_cookie
            or 'session_id=""' in set_cookie
            or "expires=" in set_cookie.lower()
        )
        assert is_expired
