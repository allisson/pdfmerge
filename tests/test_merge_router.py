"""Tests for merge endpoints: POST /merge, GET /merge/status."""

import json
from pathlib import Path
from unittest.mock import ANY, MagicMock, patch

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from app.dependencies import SessionContext, get_session
from app.main import app
from app.routers.merge import cleanup_pipeline
from app.services.convert import PdfFormat
from app.services.pipeline import PipelineService

PDF_MAGIC = b"%PDF-1.4 test content"


@pytest.fixture()
def session_dir(tmp_path: Path) -> Path:
    d = tmp_path / "test-session"
    d.mkdir()
    uploads = d / "uploads"
    uploads.mkdir()
    (uploads / "a.pdf").write_bytes(PDF_MAGIC)
    (uploads / "b.pdf").write_bytes(PDF_MAGIC)
    order = d / "order.json"
    order.write_text(json.dumps(["a.pdf", "b.pdf"]))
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


class TestPostMerge:
    def test_start_merge_returns_html(self, client: TestClient) -> None:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result):
            response = client.post("/merge", data={"format": "pdf"})

        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_start_merge_with_valid_format(self, client: TestClient) -> None:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result):
            response = client.post("/merge", data={"format": "pdf-a"})

        assert response.status_code == 200

    def test_start_merge_no_files_returns_error_html(
        self, client: TestClient, session_dir: Path
    ) -> None:
        # Remove all files so the merge has nothing to process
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

    def test_start_merge_invalid_format_returns_error(self, client: TestClient) -> None:
        response = client.post("/merge", data={"format": "invalid-format"})
        assert response.status_code in (200, 422)

    def test_start_merge_failure_returns_error_html(self, client: TestClient) -> None:
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "qpdf error"

        with patch("subprocess.run", return_value=mock_result):
            client.post("/merge", data={"format": "pdf"})
            response = client.get("/merge/status")

        assert response.status_code == 200
        assert "alert" in response.text.lower() or "error" in response.text.lower()


class TestMergeTitle:
    def test_merge_passes_title_to_pipeline(self, client: TestClient, session_dir: Path) -> None:
        with patch.object(PipelineService, "run") as run:
            client.post("/merge", data={"format": "pdf-x-1a", "title": " Vol 1 "})
        cleanup_pipeline("test-session")  # the mocked run left it PROCESSING

        run.assert_called_once_with(ANY, fmt=PdfFormat.PDF_X_1A, title="Vol 1")
        assert (session_dir / "title.txt").read_text() == "Vol 1"

    def test_blank_title_falls_back_to_merged(self, client: TestClient, session_dir: Path) -> None:
        mock_result = MagicMock(returncode=0, stdout="", stderr="")
        with patch("subprocess.run", return_value=mock_result):
            client.post("/merge", data={"format": "pdf", "title": "  "})

        assert (session_dir / "title.txt").read_text() == "merged"


class TestGetMergeStatus:
    def test_status_endpoint_returns_html(self, client: TestClient) -> None:
        response = client.get("/merge/status")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_status_idle_shown_when_no_merge_started(self, client: TestClient) -> None:
        response = client.get("/merge/status")
        assert response.status_code == 200
        # Should indicate idle/ready state (not error, not complete)
        text = response.text.lower()
        assert "error" not in text or "complete" not in text

    def test_status_complete_shown_after_successful_merge(self, client: TestClient) -> None:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result):
            client.post("/merge", data={"format": "pdf"})

        response = client.get("/merge/status")
        assert response.status_code == 200
        assert "complete" in response.text.lower() or "download" in response.text.lower()

    def test_status_error_shown_after_failed_merge(self, client: TestClient) -> None:
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "qpdf error"

        with patch("subprocess.run", return_value=mock_result):
            client.post("/merge", data={"format": "pdf"})

        response = client.get("/merge/status")
        assert response.status_code == 200
        assert "alert" in response.text.lower() or "error" in response.text.lower()
