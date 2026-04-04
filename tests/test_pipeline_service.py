"""Tests for the pipeline orchestration service."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from app.services.pipeline import PipelineService, PipelineStatus

from app.services.convert import PdfFormat
from app.services.merge import MergeError


@pytest.fixture()
def session_dir(tmp_path: Path) -> Path:
    d = tmp_path / "session"
    d.mkdir()
    uploads = d / "uploads"
    uploads.mkdir()
    (uploads / "a.pdf").write_bytes(b"%PDF-1.4 a")
    return d


@pytest.fixture()
def service(session_dir: Path) -> PipelineService:
    return PipelineService(session_dir=session_dir)


class TestPipelineStatus:
    def test_initial_status_is_idle(self, service: PipelineService) -> None:
        assert service.status == PipelineStatus.IDLE

    def test_status_transitions_to_processing(
        self, service: PipelineService, session_dir: Path
    ) -> None:
        files = [session_dir / "uploads" / "a.pdf"]
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result):
            service.run(files, fmt=PdfFormat.PDF)

        assert service.status == PipelineStatus.COMPLETE

    def test_status_is_error_on_merge_failure(
        self, service: PipelineService, session_dir: Path
    ) -> None:
        files = [session_dir / "uploads" / "a.pdf"]
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "qpdf error"

        with patch("subprocess.run", return_value=mock_result):
            with pytest.raises(MergeError):
                service.run(files, fmt=PdfFormat.PDF)

        assert service.status == PipelineStatus.ERROR

    def test_error_message_captured_on_failure(
        self, service: PipelineService, session_dir: Path
    ) -> None:
        files = [session_dir / "uploads" / "a.pdf"]
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "qpdf error: bad input"

        with patch("subprocess.run", return_value=mock_result):
            with pytest.raises(MergeError):
                service.run(files, fmt=PdfFormat.PDF)

        assert service.error_message is not None
        assert "qpdf" in service.error_message.lower() or "error" in service.error_message.lower()


class TestPipelineRun:
    def test_run_returns_output_path(self, service: PipelineService, session_dir: Path) -> None:
        files = [session_dir / "uploads" / "a.pdf"]
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result):
            output = service.run(files, fmt=PdfFormat.PDF)

        assert isinstance(output, Path)

    def test_run_raises_merge_error_on_qpdf_failure(
        self, service: PipelineService, session_dir: Path
    ) -> None:
        files = [session_dir / "uploads" / "a.pdf"]
        with patch("subprocess.run", side_effect=FileNotFoundError("qpdf not found")):
            with pytest.raises(MergeError):
                service.run(files, fmt=PdfFormat.PDF)

    def test_run_raises_on_empty_file_list(self, service: PipelineService) -> None:
        with pytest.raises(MergeError, match="No files"):
            service.run([], fmt=PdfFormat.PDF)
