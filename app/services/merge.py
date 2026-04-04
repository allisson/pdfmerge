"""PDF merge service using qpdf."""

import subprocess
from pathlib import Path


class MergeError(Exception):
    """Raised when the qpdf merge operation fails."""

    def __init__(self, message: str, stderr: str = "") -> None:
        super().__init__(message)
        self.stderr = stderr


class MergeService:
    """Merges multiple PDF files using qpdf."""

    _MERGED_FILENAME = "merged.pdf"

    def __init__(self, session_dir: Path) -> None:
        """Initialize with the session directory.

        Args:
            session_dir: Root directory for this session.
        """
        self._session_dir = session_dir

    def output_path(self, session_dir: Path | None = None) -> Path:
        """Return the path where the merged PDF will be written.

        Args:
            session_dir: Override session directory (defaults to the one set at init).

        Returns:
            Full path to the merged output file.
        """
        base = session_dir if session_dir is not None else self._session_dir
        return base / self._MERGED_FILENAME

    def build_command(self, files: list[Path], output_path: Path) -> list[str]:
        """Build the qpdf command for merging *files* into *output_path*.

        Args:
            files: Ordered list of input PDF paths.
            output_path: Destination path for the merged PDF.

        Returns:
            Command list ready for :func:`subprocess.run`.

        Raises:
            MergeError: If *files* is empty.
        """
        if not files:
            raise MergeError("No files provided for merging.")

        cmd = ["qpdf", "--empty", "--pages"]
        for f in files:
            cmd.extend([str(f), "1-z"])
        cmd.extend(["--", str(output_path)])
        return cmd

    def merge(self, files: list[Path]) -> Path:
        """Execute the merge and return the path to the merged PDF.

        Args:
            files: Ordered list of input PDF paths.

        Returns:
            Path to the merged output file.

        Raises:
            MergeError: If qpdf is not found or returns a non-zero exit code.
        """
        output = self.output_path()
        cmd = self.build_command(files, output_path=output)

        try:
            result = subprocess.run(  # noqa: S603
                cmd,
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError as exc:
            raise MergeError(f"qpdf not found — is it installed? ({exc})") from exc

        if result.returncode != 0:
            raise MergeError(
                f"qpdf failed with exit code {result.returncode}",
                stderr=result.stderr or result.stdout,
            )

        return output
