"""Integration tests: full upload → merge → download workflow."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi import Request
from httpx import ASGITransport, AsyncClient

from app.dependencies import SessionContext, get_session
from app.main import app

PDF_MAGIC = b"%PDF-1.4 integration test content"


@pytest.fixture()
def session_dir(tmp_path: Path) -> Path:
    d = tmp_path / "integration-session"
    d.mkdir()
    return d


@pytest.fixture()
def override_session(session_dir: Path):
    async def override(request: Request) -> SessionContext:
        return SessionContext(
            session_id="integration-session",
            session_path=session_dir,
            is_new=True,
        )

    app.dependency_overrides[get_session] = override
    yield session_dir
    app.dependency_overrides.clear()


@pytest.fixture()
async def async_client(override_session: Path) -> AsyncClient:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


class TestFullWorkflow:
    async def test_upload_then_merge_then_download(
        self, async_client: AsyncClient, session_dir: Path
    ) -> None:
        # Step 1: Upload a PDF
        response = await async_client.post(
            "/files/upload",
            files={"files": ("doc.pdf", PDF_MAGIC, "application/pdf")},
        )
        assert response.status_code == 200
        assert "doc.pdf" in response.text

        # Step 2: List files
        response = await async_client.get("/files")
        assert response.status_code == 200
        assert "doc.pdf" in response.text

        # Step 3: Merge (mock subprocess)
        mock_result = MagicMock(returncode=0, stdout="", stderr="")
        with patch("subprocess.run", return_value=mock_result):
            response = await async_client.post("/merge", data={"format": "pdf"})
        assert response.status_code == 200
        assert "alert-error" not in response.text

        # Step 4: Download — place a fake output file since subprocess was mocked
        (session_dir / "output.pdf").write_bytes(PDF_MAGIC)
        response = await async_client.get("/download")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert response.content == PDF_MAGIC

    async def test_upload_multiple_files_and_merge(
        self, async_client: AsyncClient, session_dir: Path
    ) -> None:
        # Upload two files
        response = await async_client.post(
            "/files/upload",
            files=[
                ("files", ("a.pdf", PDF_MAGIC, "application/pdf")),
                ("files", ("b.pdf", PDF_MAGIC, "application/pdf")),
            ],
        )
        assert response.status_code == 200
        assert "a.pdf" in response.text
        assert "b.pdf" in response.text

        # Set explicit order
        (session_dir / "order.json").write_text(json.dumps(["a.pdf", "b.pdf"]))

        # Merge
        mock_result = MagicMock(returncode=0, stdout="", stderr="")
        with patch("subprocess.run", return_value=mock_result):
            response = await async_client.post("/merge", data={"format": "pdf"})
        assert response.status_code == 200

    async def test_invalid_upload_rejected_in_workflow(
        self, async_client: AsyncClient
    ) -> None:
        response = await async_client.post(
            "/files/upload",
            files={"files": ("bad.pdf", b"not a pdf", "application/pdf")},
        )
        assert response.status_code == 200
        assert "error" in response.text.lower() or "invalid" in response.text.lower()

    async def test_download_404_before_merge(self, async_client: AsyncClient) -> None:
        response = await async_client.get("/download")
        assert response.status_code == 404

    async def test_merge_status_idle_before_merge(
        self, async_client: AsyncClient
    ) -> None:
        response = await async_client.get("/merge/status")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
