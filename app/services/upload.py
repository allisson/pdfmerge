"""File upload service."""

import re
from pathlib import Path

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

    def validate_pdf(self, data: bytes, filename: str) -> None:
        """Validate that *data* looks like a PDF and is within size limits.

        Args:
            data: Raw file bytes.
            filename: Original filename (used in error messages only).

        Raises:
            UploadError: If validation fails.
        """
        if len(data) > self._max_bytes:
            raise UploadError(
                f"File '{filename}' exceeds maximum allowed size of "
                f"{self._max_bytes // (1024 * 1024)} MB."
            )
        if not data.startswith(_PDF_MAGIC):
            raise UploadError(f"File '{filename}' is not a valid PDF (bad magic bytes).")

    # ------------------------------------------------------------------
    # File operations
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

    def save_file(self, data: bytes, filename: str) -> Path:
        """Save *data* to the uploads directory.

        Args:
            data: Raw PDF bytes (must already be validated).
            filename: Desired filename (will be sanitized).

        Returns:
            Path to the saved file.
        """
        self._uploads_dir.mkdir(parents=True, exist_ok=True)
        safe_name = self._safe_filename(filename)
        dest = self._uploads_dir / safe_name
        dest.write_bytes(data)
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
