"""Tests for session cleanup: file deletion and keep-files option."""

from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from app.dependencies import SessionContext, get_session
from app.main import app


@pytest.fixture()
def session_dir(tmp_path: Path) -> Path:
    d = tmp_path / "test-session"
    d.mkdir()
    uploads = d / "uploads"
    uploads.mkdir()
    (uploads / "a.pdf").write_bytes(b"%PDF-1.4 a")
    (d / "merged.pdf").write_bytes(b"%PDF-1.4 merged")
    (d / "output.pdf").write_bytes(b"%PDF-1.4 output")
    return d


@pytest.fixture()
def client(session_dir: Path) -> TestClient:
    async def override(request: Request) -> SessionContext:
        return SessionContext(
            session_id="test-session",
            session_path=session_dir,
            is_new=False,
        )

    app.dependency_overrides[get_session] = override
    yield TestClient(app, raise_server_exceptions=True)
    app.dependency_overrides.clear()


class TestSessionCleanup:
    def test_delete_action_removes_session_directory(
        self, client: TestClient, session_dir: Path
    ) -> None:
        assert session_dir.exists()
        client.post("/session/end", data={"action": "delete"})
        assert not session_dir.exists()

    def test_delete_action_removes_all_uploaded_files(
        self, client: TestClient, session_dir: Path
    ) -> None:
        uploads = session_dir / "uploads"
        assert any(uploads.iterdir())
        client.post("/session/end", data={"action": "delete"})
        assert not session_dir.exists()

    def test_keep_action_preserves_session_directory(
        self, client: TestClient, session_dir: Path
    ) -> None:
        client.post("/session/end", data={"action": "keep"})
        assert session_dir.exists()

    def test_keep_action_preserves_output_file(
        self, client: TestClient, session_dir: Path
    ) -> None:
        output = session_dir / "output.pdf"
        assert output.exists()
        client.post("/session/end", data={"action": "keep"})
        assert output.exists()

    def test_delete_redirects_to_fresh_session(
        self, client: TestClient, session_dir: Path
    ) -> None:
        response = client.post(
            "/session/end",
            data={"action": "delete"},
            follow_redirects=False,
        )
        assert response.status_code == 303
        assert response.headers.get("location") == "/"

    def test_keep_redirects_to_fresh_session(
        self, client: TestClient, session_dir: Path
    ) -> None:
        response = client.post(
            "/session/end",
            data={"action": "keep"},
            follow_redirects=False,
        )
        assert response.status_code == 303
        assert response.headers.get("location") == "/"
