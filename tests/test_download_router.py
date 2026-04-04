"""Tests for download endpoint: GET /download."""

from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from app.dependencies import SessionContext, get_session
from app.main import app

PDF_MAGIC = b"%PDF-1.4 output content"


@pytest.fixture()
def session_dir(tmp_path: Path) -> Path:
    d = tmp_path / "test-session"
    d.mkdir()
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


class TestDownloadEndpoint:
    def test_download_returns_pdf_when_output_exists(
        self, client: TestClient, session_dir: Path
    ) -> None:
        (session_dir / "output.pdf").write_bytes(PDF_MAGIC)
        response = client.get("/download")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"

    def test_download_serves_correct_content(
        self, client: TestClient, session_dir: Path
    ) -> None:
        (session_dir / "output.pdf").write_bytes(PDF_MAGIC)
        response = client.get("/download")
        assert response.content == PDF_MAGIC

    def test_download_falls_back_to_merged_pdf(
        self, client: TestClient, session_dir: Path
    ) -> None:
        (session_dir / "merged.pdf").write_bytes(PDF_MAGIC)
        response = client.get("/download")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"

    def test_download_returns_404_when_no_file(self, client: TestClient) -> None:
        response = client.get("/download")
        assert response.status_code == 404

    def test_download_sets_content_disposition(
        self, client: TestClient, session_dir: Path
    ) -> None:
        (session_dir / "output.pdf").write_bytes(PDF_MAGIC)
        response = client.get("/download")
        assert "attachment" in response.headers.get("content-disposition", "")
        assert ".pdf" in response.headers.get("content-disposition", "")
