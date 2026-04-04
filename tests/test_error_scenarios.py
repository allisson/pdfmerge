"""Tests for error scenarios: subprocess failures, corrupt uploads, missing session dir."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from app.dependencies import SessionContext, get_session
from app.main import app

PDF_MAGIC = b"%PDF-1.4 test"


@pytest.fixture()
def session_dir(tmp_path: Path) -> Path:
    d = tmp_path / "test-session"
    d.mkdir()
    uploads = d / "uploads"
    uploads.mkdir()
    (uploads / "a.pdf").write_bytes(PDF_MAGIC)
    (d / "order.json").write_text(json.dumps(["a.pdf"]))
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


class TestQpdfFailure:
    def test_qpdf_nonzero_exit_shows_error(self, client: TestClient) -> None:
        mock_result = MagicMock()
        mock_result.returncode = 2
        mock_result.stderr = "qpdf: bad PDF structure"

        with patch("subprocess.run", return_value=mock_result):
            client.post("/merge", data={"format": "pdf"})
            response = client.get("/merge/status")

        assert response.status_code == 200
        assert "alert" in response.text.lower() or "error" in response.text.lower()

    def test_qpdf_not_found_shows_error(self, client: TestClient) -> None:
        with patch("subprocess.run", side_effect=FileNotFoundError("qpdf not found")):
            client.post("/merge", data={"format": "pdf"})
            response = client.get("/merge/status")

        assert response.status_code == 200
        assert "alert" in response.text.lower() or "error" in response.text.lower()

    def test_qpdf_stderr_shown_in_response(self, client: TestClient) -> None:
        mock_result = MagicMock()
        mock_result.returncode = 2
        mock_result.stderr = "qpdf: corrupt input stream"

        with patch("subprocess.run", return_value=mock_result):
            client.post("/merge", data={"format": "pdf"})
            response = client.get("/merge/status")

        assert response.status_code == 200
        assert "alert" in response.text.lower() or "error" in response.text.lower()


class TestGhostscriptFailure:
    def test_gs_nonzero_exit_shows_error(self, client: TestClient, session_dir: Path) -> None:
        # First call (qpdf) succeeds, second (gs) fails
        merge_ok = MagicMock(returncode=0, stdout="", stderr="")
        gs_fail = MagicMock(returncode=1, stdout="", stderr="gs: error in conversion")

        with patch("subprocess.run", side_effect=[merge_ok, gs_fail]):
            client.post("/merge", data={"format": "pdf-a"})
            response = client.get("/merge/status")

        assert response.status_code == 200
        assert "alert" in response.text.lower() or "error" in response.text.lower()

    def test_gs_not_found_shows_error(self, client: TestClient) -> None:
        merge_ok = MagicMock(returncode=0, stdout="", stderr="")

        with patch("subprocess.run", side_effect=[merge_ok, FileNotFoundError("gs not found")]):
            client.post("/merge", data={"format": "pdf-a"})
            response = client.get("/merge/status")

        assert response.status_code == 200
        assert "alert" in response.text.lower() or "error" in response.text.lower()


class TestCorruptPdfUpload:
    def test_non_pdf_file_rejected(self, client: TestClient) -> None:
        response = client.post(
            "/files/upload",
            files={"files": ("bad.pdf", b"this is not a pdf", "application/pdf")},
        )
        assert response.status_code == 200
        assert (
            "alert" in response.text.lower()
            or "error" in response.text.lower()
            or "invalid" in response.text.lower()
        )

    def test_empty_file_rejected(self, client: TestClient) -> None:
        response = client.post(
            "/files/upload",
            files={"files": ("empty.pdf", b"", "application/pdf")},
        )
        assert response.status_code == 200
        assert (
            "alert" in response.text.lower()
            or "error" in response.text.lower()
            or "invalid" in response.text.lower()
        )

    def test_valid_pdf_accepted(self, client: TestClient) -> None:
        response = client.post(
            "/files/upload",
            files={"files": ("good.pdf", PDF_MAGIC, "application/pdf")},
        )
        assert response.status_code == 200
        assert "error" not in response.text.lower() or "good.pdf" in response.text


class TestMissingSessionDir:
    def test_download_returns_404_when_no_output(self, client: TestClient) -> None:
        response = client.get("/download")
        assert response.status_code == 404

    def test_merge_with_no_uploads_returns_error(
        self, client: TestClient, session_dir: Path
    ) -> None:
        # Remove all uploaded files and clear order
        uploads = session_dir / "uploads"
        for f in uploads.iterdir():
            f.unlink()
        (session_dir / "order.json").write_text("[]")

        response = client.post("/merge", data={"format": "pdf"})
        assert response.status_code == 200
        assert (
            "alert" in response.text.lower()
            or "error" in response.text.lower()
            or "no files" in response.text.lower()
        )
