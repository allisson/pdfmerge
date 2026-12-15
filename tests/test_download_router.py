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

    def test_download_serves_correct_content(self, client: TestClient, session_dir: Path) -> None:
        (session_dir / "output.pdf").write_bytes(PDF_MAGIC)
        response = client.get("/download")
        assert response.content == PDF_MAGIC

    def test_download_falls_back_to_merged_pdf(self, client: TestClient, session_dir: Path) -> None:
        (session_dir / "merged.pdf").write_bytes(PDF_MAGIC)
        response = client.get("/download")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"

    def test_download_returns_404_when_no_file(self, client: TestClient) -> None:
        response = client.get("/download")
        assert response.status_code == 404

    def test_download_sets_content_disposition(self, client: TestClient, session_dir: Path) -> None:
        (session_dir / "output.pdf").write_bytes(PDF_MAGIC)
        response = client.get("/download")
        assert "attachment" in response.headers.get("content-disposition", "")
        assert ".pdf" in response.headers.get("content-disposition", "")

    def test_download_names_file_after_title(self, client: TestClient, session_dir: Path) -> None:
        (session_dir / "output.pdf").write_bytes(PDF_MAGIC)
        (session_dir / "title.txt").write_text("Infantil IV - vol 1")
        response = client.get("/download")
        assert (
            "filename*=utf-8''Infantil%20IV%20-%20vol%201.pdf"
            in response.headers["content-disposition"]
        )

    def test_download_without_title_is_merged_pdf(
        self, client: TestClient, session_dir: Path
    ) -> None:
        (session_dir / "output.pdf").write_bytes(PDF_MAGIC)
        response = client.get("/download")
        assert 'filename="merged.pdf"' in response.headers["content-disposition"]

    def test_download_encodes_quotes_in_title(self, client: TestClient, session_dir: Path) -> None:
        (session_dir / "output.pdf").write_bytes(PDF_MAGIC)
        (session_dir / "title.txt").write_text('Vol "1"')
        response = client.get("/download")
        assert "filename*=utf-8''Vol%20%221%22.pdf" in response.headers["content-disposition"]

    def test_download_encodes_non_ascii_title(self, client: TestClient, session_dir: Path) -> None:
        (session_dir / "output.pdf").write_bytes(PDF_MAGIC)
        (session_dir / "title.txt").write_text("Correção")
        response = client.get("/download")
        assert "filename*=utf-8''Corre%C3%A7%C3%A3o.pdf" in response.headers["content-disposition"]
