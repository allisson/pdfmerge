"""File upload service."""

import re
from pathlib import Path

from fastapi import UploadFile

_PDF_MAGIC = b"%PDF-"


class UploadError(Exception):
    """Raised for invalid upload attempts."""


class UploadService:
    """Manages PDF file uploads within a session directory."""

    def __init__(self, session_dir: Path, max_upload_size_mb: int = 100) -> None:
        """Initialize with the session directory and size limit.

        Args:
            session_dir: Root directory for this session.
            max_upload_size_mb: Maximum allowed file size in megabytes.
        """
        self._session_dir = session_dir
        self._uploads_dir = session_dir / "uploads"
        self._max_bytes = max_upload_size_mb * 1024 * 1024

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    @staticmethod
    def _safe_filename(filename: str) -> str:
        """Strip directory components and sanitize the filename.

        Args:
            filename: Raw filename from the upload.

        Returns:
            A safe, flat filename.
        """
        # Keep only the basename; replace unsafe characters
        name = Path(filename).name
        name = re.sub(r"[^\w\s\-.]", "_", name)
        return name or "upload.pdf"

    async def save_file_stream(self, upload_file: UploadFile, filename: str) -> Path:
        """Stream *upload_file* to disk, validating size and magic bytes on the fly.

        Args:
            upload_file: FastAPI UploadFile object.
            filename: Desired filename (will be sanitized).

        Raises:
            UploadError: If validation fails (bad magic, too large, empty).

        Returns:
            Path to the saved file.
        """
        self._uploads_dir.mkdir(parents=True, exist_ok=True)
        safe_name = self._safe_filename(filename)
        dest = self._uploads_dir / safe_name

        bytes_written = 0
        is_first_chunk = True

        try:
            with open(dest, "wb") as f:
                while chunk := await upload_file.read(65536):
                    if is_first_chunk:
                        if not chunk.startswith(_PDF_MAGIC):
                            raise UploadError(
                                f"File '{filename}' is not a valid PDF (bad magic bytes)."
                            )
                        is_first_chunk = False

                    bytes_written += len(chunk)
                    if bytes_written > self._max_bytes:
                        raise UploadError(
                            f"File '{filename}' exceeds maximum allowed size of "
                            f"{self._max_bytes // (1024 * 1024)} MB."
                        )

                    f.write(chunk)

            if is_first_chunk:
                raise UploadError(f"File '{filename}' is empty.")

        except Exception:
            dest.unlink(missing_ok=True)
            raise

        return dest

    def list_files(self) -> list[dict[str, object]]:
        """Return metadata for all uploaded files, sorted by name.

        Returns:
            List of dicts with ``name`` and ``size`` keys.
        """
        if not self._uploads_dir.exists():
            return []
        return sorted(
            [
                {"name": f.name, "size": f.stat().st_size}
                for f in self._uploads_dir.iterdir()
                if f.is_file()
            ],
            key=lambda x: str(x["name"]),
        )

    def delete_file(self, filename: str) -> None:
        """Delete an uploaded file by name.

        Args:
            filename: Name of the file to delete (must not contain path separators).

        Raises:
            UploadError: If the filename is invalid or the file does not exist.
        """
        if not filename or "/" in filename or "\\" in filename or ".." in filename:
            raise UploadError(f"Invalid filename: {filename!r}")

        target = self._uploads_dir / filename
        # Guard against path traversal even after the name check
        resolved = target.resolve()
        if not str(resolved).startswith(str(self._uploads_dir.resolve())):
            raise UploadError(f"Invalid filename: {filename!r}")

        if not target.exists():
            raise UploadError(f"File '{filename}' not found.")

        target.unlink()
