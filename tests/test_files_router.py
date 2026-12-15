"""Tests for file upload/listing/deletion router."""

from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from app.dependencies import SessionContext, get_session
from app.main import app

PDF_MAGIC = b"%PDF-1.4 test content"


@pytest.fixture()
def data_dir(tmp_path: Path) -> Path:
    d = tmp_path / "data"
    d.mkdir()
    return d


@pytest.fixture()
def session_dir(data_dir: Path) -> Path:
    d = data_dir / "test-session"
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


class TestTitlePrefill:
    def test_file_list_exposes_first_file_name_as_title(self, client: TestClient) -> None:
        response = client.post(
            "/files/upload",
            files=[
                ("files", ("Vol 1.pdf", PDF_MAGIC, "application/pdf")),
                ("files", ("Vol 2.pdf", PDF_MAGIC, "application/pdf")),
            ],
        )
        assert 'data-first-title="Vol 1"' in response.text


class TestUploadEndpoint:
    def test_upload_valid_pdf_returns_html(self, client: TestClient) -> None:
        response = client.post(
            "/files/upload",
            files={"files": ("test.pdf", PDF_MAGIC, "application/pdf")},
        )
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_upload_invalid_file_returns_error_html(self, client: TestClient) -> None:
        response = client.post(
            "/files/upload",
            files={"files": ("bad.pdf", b"not a pdf", "application/pdf")},
        )
        assert response.status_code == 200
        assert "error" in response.text.lower() or "invalid" in response.text.lower()

    def test_upload_multiple_files(self, client: TestClient) -> None:
        response = client.post(
            "/files/upload",
            files=[
                ("files", ("a.pdf", PDF_MAGIC, "application/pdf")),
                ("files", ("b.pdf", PDF_MAGIC, "application/pdf")),
            ],
        )
        assert response.status_code == 200


class TestListFilesEndpoint:
    def test_returns_html_fragment(self, client: TestClient) -> None:
        response = client.get("/files")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_shows_uploaded_files(self, client: TestClient) -> None:
        client.post(
            "/files/upload",
            files={"files": ("listed.pdf", PDF_MAGIC, "application/pdf")},
        )
        response = client.get("/files")
        assert "listed.pdf" in response.text


class TestDeleteFileEndpoint:
    def test_delete_existing_file(self, client: TestClient, session_dir: Path) -> None:
        client.post(
            "/files/upload",
            files={"files": ("todelete.pdf", PDF_MAGIC, "application/pdf")},
        )
        response = client.delete("/files/todelete.pdf")
        assert response.status_code == 200
        assert not (session_dir / "uploads" / "todelete.pdf").exists()

    def test_delete_nonexistent_returns_error(self, client: TestClient) -> None:
        response = client.delete("/files/ghost.pdf")
        assert response.status_code == 200
        assert "error" in response.text.lower() or "not found" in response.text.lower()


class TestMoveEndpoint:
    def test_move_up_returns_html(self, client: TestClient) -> None:
        client.post(
            "/files/upload",
            files=[
                ("files", ("a.pdf", PDF_MAGIC, "application/pdf")),
                ("files", ("b.pdf", PDF_MAGIC, "application/pdf")),
            ],
        )
        response = client.post(
            "/files/move",
            data={"filename": "b.pdf", "direction": "up"},
        )
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_move_up_changes_order(self, client: TestClient) -> None:
        client.post(
            "/files/upload",
            files=[
                ("files", ("a.pdf", PDF_MAGIC, "application/pdf")),
                ("files", ("b.pdf", PDF_MAGIC, "application/pdf")),
            ],
        )
        client.post("/files/move", data={"filename": "b.pdf", "direction": "up"})
        response = client.get("/files")
        b_pos = response.text.find("b.pdf")
        a_pos = response.text.find("a.pdf")
        assert b_pos < a_pos  # b.pdf should appear before a.pdf after moving up


class TestReorderEndpoint:
    def test_reorder_returns_html(self, client: TestClient) -> None:
        client.post(
            "/files/upload",
            files=[
                ("files", ("a.pdf", PDF_MAGIC, "application/pdf")),
                ("files", ("b.pdf", PDF_MAGIC, "application/pdf")),
            ],
        )
        response = client.post(
            "/files/reorder",
            json=["b.pdf", "a.pdf"],
        )
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
