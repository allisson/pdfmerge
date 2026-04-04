"""Tests for merge service (qpdf-based PDF merging)."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.services.merge import MergeError, MergeService


@pytest.fixture()
def session_dir(tmp_path: Path) -> Path:
    d = tmp_path / "session"
    d.mkdir()
    uploads = d / "uploads"
    uploads.mkdir()
    # Create fake PDF files
    (uploads / "a.pdf").write_bytes(b"%PDF-1.4 a")
    (uploads / "b.pdf").write_bytes(b"%PDF-1.4 b")
    return d


@pytest.fixture()
def service(session_dir: Path) -> MergeService:
    return MergeService(session_dir=session_dir)


class TestBuildCommand:
    def test_command_starts_with_qpdf(self, service: MergeService, session_dir: Path) -> None:
        files = [session_dir / "uploads" / "a.pdf", session_dir / "uploads" / "b.pdf"]
        cmd = service.build_command(files, output_path=session_dir / "merged.pdf")
        assert cmd[0] == "qpdf"

    def test_command_contains_merge_flag(self, service: MergeService, session_dir: Path) -> None:
        files = [session_dir / "uploads" / "a.pdf", session_dir / "uploads" / "b.pdf"]
        cmd = service.build_command(files, output_path=session_dir / "merged.pdf")
        assert "--merge" in cmd or "--empty" in cmd

    def test_command_includes_all_input_files(
        self, service: MergeService, session_dir: Path
    ) -> None:
        files = [session_dir / "uploads" / "a.pdf", session_dir / "uploads" / "b.pdf"]
        cmd = service.build_command(files, output_path=session_dir / "merged.pdf")
        assert str(session_dir / "uploads" / "a.pdf") in cmd
        assert str(session_dir / "uploads" / "b.pdf") in cmd

    def test_command_includes_output_path(self, service: MergeService, session_dir: Path) -> None:
        output = session_dir / "merged.pdf"
        files = [session_dir / "uploads" / "a.pdf"]
        cmd = service.build_command(files, output_path=output)
        assert str(output) in cmd

    def test_raises_for_empty_file_list(self, service: MergeService, session_dir: Path) -> None:
        with pytest.raises(MergeError, match="No files"):
            service.build_command([], output_path=session_dir / "merged.pdf")


class TestMerge:
    def test_merge_calls_subprocess(self, service: MergeService, session_dir: Path) -> None:
        files = [session_dir / "uploads" / "a.pdf", session_dir / "uploads" / "b.pdf"]
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result) as mock_run:
            output = service.merge(files)
            mock_run.assert_called_once()
            assert output.exists() or output == service.output_path(session_dir)

    def test_merge_raises_on_subprocess_failure(
        self, service: MergeService, session_dir: Path
    ) -> None:
        files = [session_dir / "uploads" / "a.pdf"]
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "qpdf error: bad input"

        with patch("subprocess.run", return_value=mock_result):
            with pytest.raises(MergeError, match="qpdf"):
                service.merge(files)

    def test_merge_raises_on_subprocess_not_found(
        self, service: MergeService, session_dir: Path
    ) -> None:
        files = [session_dir / "uploads" / "a.pdf"]
        with patch("subprocess.run", side_effect=FileNotFoundError("qpdf not found")):
            with pytest.raises(MergeError, match="qpdf"):
                service.merge(files)

    def test_output_path_is_in_session_dir(self, service: MergeService, session_dir: Path) -> None:
        path = service.output_path(session_dir)
        assert str(path).startswith(str(session_dir))


class TestFileOrdering:
    def test_merge_preserves_file_order(self, service: MergeService, session_dir: Path) -> None:
        files = [
            session_dir / "uploads" / "b.pdf",
            session_dir / "uploads" / "a.pdf",
        ]
        captured_cmd: list[list[str]] = []

        def capture_run(cmd: list[str], **kwargs: object) -> MagicMock:
            captured_cmd.append(cmd)
            result = MagicMock()
            result.returncode = 0
            result.stdout = ""
            result.stderr = ""
            return result

        with patch("subprocess.run", side_effect=capture_run):
            service.merge(files)

        cmd_str = " ".join(captured_cmd[0])
        b_pos = cmd_str.find("b.pdf")
        a_pos = cmd_str.find("a.pdf")
        assert b_pos < a_pos  # b.pdf should come before a.pdf
