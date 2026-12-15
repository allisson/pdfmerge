"""Merge endpoints: start merge pipeline and poll status."""

import contextlib
import json
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Form, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.dependencies import SessionContext, get_session
from app.services.convert import DEFAULT_TITLE, PdfFormat
from app.services.pipeline import PipelineService, PipelineStatus

_BASE_DIR = Path(__file__).parent.parent

router = APIRouter()
templates = Jinja2Templates(directory=str(_BASE_DIR / "templates"))

_ORDER_FILE = "order.json"
TITLE_FILE = "title.txt"

# Per-session pipeline state (keyed by session_id)
_pipelines: dict[str, PipelineService] = {}


def _get_pipeline(session: SessionContext) -> PipelineService:
    if session.session_id not in _pipelines:
        _pipelines[session.session_id] = PipelineService(session_dir=session.session_path)
    return _pipelines[session.session_id]


def _read_order(session_dir: Path) -> list[str]:
    order_path = session_dir / _ORDER_FILE
    if order_path.exists():
        try:
            return json.loads(order_path.read_text())
        except json.JSONDecodeError, OSError:
            pass
    return []


def cleanup_pipeline(session_id: str) -> None:
    """Remove session from memory to prevent leaks."""
    _pipelines.pop(session_id, None)


@router.post("/merge", response_class=HTMLResponse)
async def start_merge(
    request: Request,
    background_tasks: BackgroundTasks,
    session: Annotated[SessionContext, Depends(get_session)],
    format: Annotated[str, Form()] = "pdf",
    title: Annotated[str, Form()] = "",
) -> HTMLResponse:
    """Start the merge pipeline and return a status fragment."""
    try:
        fmt = PdfFormat(format)
    except ValueError:
        return templates.TemplateResponse(
            request=request,
            name="partials/merge_status.html",
            context={
                "status": PipelineStatus.ERROR,
                "error_message": f"Unknown format: {format!r}",
                "output_path": None,
            },
        )

    uploads_dir = session.session_path / "uploads"
    uploads_resolved = uploads_dir.resolve()
    order = _read_order(session.session_path)
    if order:
        files = [
            p
            for name in order
            if (p := uploads_dir / name).exists()
            and str(p.resolve()).startswith(str(uploads_resolved))
        ]
    else:
        files = sorted(uploads_dir.glob("*.pdf")) if uploads_dir.exists() else []

    pipeline = _get_pipeline(session)
    title = title.strip() or DEFAULT_TITLE

    if not files:
        return templates.TemplateResponse(
            request=request,
            name="partials/merge_status.html",
            context={
                "status": PipelineStatus.ERROR,
                "error_message": "No files provided for merging.",
                "error_stderr": "",
                "output_path": None,
            },
        )

    if pipeline.status != PipelineStatus.PROCESSING:
        # The download is named after the title, so it outlives this request.
        (session.session_path / TITLE_FILE).write_text(title, encoding="utf-8")

        def _run_pipeline() -> None:
            with contextlib.suppress(Exception):
                pipeline.run(files, fmt=fmt, title=title)

        background_tasks.add_task(run_in_threadpool, _run_pipeline)

        # We manually transition to processing so the immediate response is correct
        pipeline._status = PipelineStatus.PROCESSING

    return templates.TemplateResponse(
        request=request,
        name="partials/merge_status.html",
        context={
            "status": pipeline.status,
            "error_message": pipeline.error_message,
            "error_stderr": pipeline.error_stderr,
            "output_path": None,
        },
    )


@router.get("/merge/status", response_class=HTMLResponse)
async def merge_status(
    request: Request,
    session: Annotated[SessionContext, Depends(get_session)],
) -> HTMLResponse:
    """Return the current pipeline status as an HTML fragment."""
    pipeline = _get_pipeline(session)
    output_path = None
    if pipeline.status == PipelineStatus.COMPLETE:
        # Derive output path from session dir
        for candidate in ("output.pdf", "merged.pdf"):
            p = session.session_path / candidate
            if p.exists():
                output_path = str(p)
                break

    return templates.TemplateResponse(
        request=request,
        name="partials/merge_status.html",
        context={
            "status": pipeline.status,
            "error_message": pipeline.error_message,
            "error_stderr": pipeline.error_stderr,
            "output_path": output_path,
        },
    )
