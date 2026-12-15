"""Pipeline orchestration service: merge then convert."""

from enum import Enum
from pathlib import Path

from app.services.convert import DEFAULT_TITLE, ConvertService, PdfFormat
from app.services.merge import MergeError, MergeService


class PipelineStatus(Enum):
    """Lifecycle states for a pipeline run."""

    IDLE = "idle"
    PROCESSING = "processing"
    COMPLETE = "complete"
    ERROR = "error"


class PipelineService:
    """Orchestrates merge (qpdf) then format conversion (Ghostscript)."""

    def __init__(self, session_dir: Path) -> None:
        self._session_dir = session_dir
        self._status = PipelineStatus.IDLE
        self._error_message: str | None = None
        self._error_stderr: str | None = None
        self._merge_service = MergeService(session_dir=session_dir)
        self._convert_service = ConvertService(session_dir=session_dir)

    @property
    def status(self) -> PipelineStatus:
        return self._status

    @property
    def error_message(self) -> str | None:
        return self._error_message

    @property
    def error_stderr(self) -> str | None:
        return self._error_stderr

    def run(self, files: list[Path], fmt: PdfFormat, title: str = DEFAULT_TITLE) -> Path:
        """Merge *files* then convert to *fmt*.

        Args:
            files: Ordered list of PDF paths to merge.
            fmt: Target output format.
            title: Document title written to the PDF metadata.

        Returns:
            Path to the final output file.

        Raises:
            MergeError: If merging fails.
            ConvertError: If format conversion fails.
        """
        if not files:
            self._status = PipelineStatus.ERROR
            self._error_message = "No files provided for merging."
            raise MergeError("No files provided for merging.")

        self._status = PipelineStatus.PROCESSING
        self._error_message = None

        try:
            merged_path = self._merge_service.merge(files)
        except MergeError as exc:
            self._status = PipelineStatus.ERROR
            self._error_message = str(exc)
            self._error_stderr = getattr(exc, "stderr", "")
            raise

        try:
            output_path = self._convert_service.convert(
                merged_path, fmt=fmt, skip_if_pdf=True, title=title
            )
        except Exception as exc:
            self._status = PipelineStatus.ERROR
            self._error_message = str(exc)
            self._error_stderr = getattr(exc, "stderr", "")
            raise

        self._status = PipelineStatus.COMPLETE
        return output_path
