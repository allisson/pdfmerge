"""Tests for upload endpoint error handling and inline error display."""

from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from app.dependencies import SessionContext, get_session
from app.main import app

PDF_MAGIC = b"%PDF-1.4 test"


@pytest.fixture()
def session_dir(tmp_path: Path) -> Path:
    d = tmp_path / "session"
    d.mkdir()
    return d


@pytest.fixture()
def client(session_dir: Path) -> TestClient:
    async def override(request: Request) -> SessionContext:
        return SessionContext(
            session_id="test-session",
            session_path=session_dir,
            is_new=True,
        )

    app.dependency_overrides[get_session] = override
    yield TestClient(app, raise_server_exceptions=True)
    app.dependency_overrides.clear()


class TestNonPdfRejection:
    def test_non_pdf_returns_200_with_error_message(self, client: TestClient) -> None:
        response = client.post(
            "/files/upload",
            files={"files": ("bad.pdf", b"this is not a pdf", "application/pdf")},
        )
        assert response.status_code == 200
        assert "not a valid PDF" in response.text or "invalid" in response.text.lower()

    def test_non_pdf_does_not_appear_in_file_list(
        self, client: TestClient, session_dir: Path
    ) -> None:
        client.post(
            "/files/upload",
            files={"files": ("bad.pdf", b"this is not a pdf", "application/pdf")},
        )
        assert not (session_dir / "uploads" / "bad.pdf").exists()


class TestOversizedFileRejection:
    def test_oversized_file_raises_upload_error(self, tmp_path: Path) -> None:
        from app.services.upload import UploadError, UploadService

        service = UploadService(session_dir=tmp_path, max_upload_size_mb=0)
        with pytest.raises(UploadError, match="exceeds maximum"):
            service.validate_pdf(b"%PDF-" + b"x" * 10000, filename="big.pdf")


class TestEmptyUpload:
    def test_empty_file_returns_error_html(self, client: TestClient) -> None:
        response = client.post(
            "/files/upload",
            files={"files": ("empty.pdf", b"", "application/pdf")},
        )
        assert response.status_code == 200
        assert "not a valid PDF" in response.text or "invalid" in response.text.lower()

    def test_empty_upload_list_is_handled_gracefully(self, client: TestClient) -> None:
        # POST with no files should not crash
        response = client.post("/files/upload", files={})
        assert response.status_code in (200, 422)
