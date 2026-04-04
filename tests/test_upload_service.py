"""Tests for upload service."""

import asyncio
from pathlib import Path

import pytest

from app.services.upload import UploadError, UploadService

PDF_MAGIC = b"%PDF-1.4 "
NOT_PDF = b"This is not a PDF file"


class MockUploadFile:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    async def read(self, size: int = -1) -> bytes:
        if self.pos >= len(self.data):
            return b""
        if size == -1:
            chunk = self.data[self.pos :]
            self.pos = len(self.data)
        else:
            chunk = self.data[self.pos : self.pos + size]
            self.pos += size
        return chunk


@pytest.fixture()
def session_dir(tmp_path: Path) -> Path:
    """A temporary session directory."""
    d = tmp_path / "session"
    d.mkdir()
    return d


@pytest.fixture()
def service(session_dir: Path) -> UploadService:
    """Upload service with tmp session directory."""
    return UploadService(session_dir=session_dir, max_upload_size_mb=10)


def save_file_sync(service: UploadService, data: bytes, filename: str) -> Path:
    """Helper to synchronously save file using the async stream."""
    return asyncio.run(service.save_file_stream(MockUploadFile(data), filename=filename))  # type: ignore[arg-type]


class TestValidatePdfAndSave:
    def test_valid_pdf_magic_bytes_passes(self, service: UploadService) -> None:
        path = save_file_sync(service, PDF_MAGIC, filename="test.pdf")
        assert path.exists()

    def test_non_pdf_magic_bytes_raises(self, service: UploadService) -> None:
        with pytest.raises(UploadError, match="not a valid PDF"):
            save_file_sync(service, NOT_PDF, filename="fake.pdf")

    def test_empty_bytes_raises(self, service: UploadService) -> None:
        with pytest.raises(UploadError, match="is empty"):
            save_file_sync(service, b"", filename="empty.pdf")

    def test_oversized_file_raises(self, service: UploadService) -> None:
        large_data = PDF_MAGIC + b"x" * (11 * 1024 * 1024)  # 11 MB > 10 MB limit
        with pytest.raises(UploadError, match="exceeds maximum"):
            save_file_sync(service, large_data, filename="large.pdf")


class TestSaveFile:
    def test_saves_file_to_uploads_directory(
        self, service: UploadService, session_dir: Path
    ) -> None:
        path = save_file_sync(service, PDF_MAGIC, filename="test.pdf")
        assert path.exists()
        assert path.parent == session_dir / "uploads"
        assert path.read_bytes() == PDF_MAGIC

    def test_creates_uploads_directory_if_missing(
        self, service: UploadService, session_dir: Path
    ) -> None:
        save_file_sync(service, PDF_MAGIC, filename="test.pdf")
        assert (session_dir / "uploads").is_dir()

    def test_sanitizes_filename(self, service: UploadService, session_dir: Path) -> None:
        path = save_file_sync(service, PDF_MAGIC, filename="../../../etc/passwd.pdf")
        assert path.parent == session_dir / "uploads"
        assert ".." not in path.name


class TestListFiles:
    def test_returns_empty_list_when_no_uploads(self, service: UploadService) -> None:
        assert service.list_files() == []

    def test_returns_uploaded_files(self, service: UploadService, session_dir: Path) -> None:
        save_file_sync(service, PDF_MAGIC, filename="a.pdf")
        save_file_sync(service, PDF_MAGIC, filename="b.pdf")
        files = service.list_files()
        names = [f["name"] for f in files]
        assert "a.pdf" in names
        assert "b.pdf" in names

    def test_file_info_includes_size(self, service: UploadService) -> None:
        save_file_sync(service, PDF_MAGIC, filename="test.pdf")
        files = service.list_files()
        assert files[0]["size"] == len(PDF_MAGIC)


class TestDeleteFile:
    def test_deletes_existing_file(self, service: UploadService, session_dir: Path) -> None:
        save_file_sync(service, PDF_MAGIC, filename="del.pdf")
        service.delete_file("del.pdf")
        assert not (session_dir / "uploads" / "del.pdf").exists()

    def test_raises_for_nonexistent_file(self, service: UploadService) -> None:
        with pytest.raises(UploadError, match="not found"):
            service.delete_file("ghost.pdf")

    def test_raises_for_path_traversal(self, service: UploadService) -> None:
        with pytest.raises(UploadError, match="Invalid filename"):
            service.delete_file("../../etc/passwd")
