"""File upload, listing, deletion, and reordering routes."""

import json
import os
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.dependencies import SessionContext, get_session
from app.services.upload import UploadError, UploadService

_BASE_DIR = Path(__file__).parent.parent
_MAX_UPLOAD_SIZE_MB = int(os.environ.get("MAX_UPLOAD_SIZE_MB", "100"))

router = APIRouter(prefix="/files")
templates = Jinja2Templates(directory=str(_BASE_DIR / "templates"))

_ORDER_FILE = "order.json"


def _get_service(session: SessionContext) -> UploadService:
    return UploadService(session_dir=session.session_path, max_upload_size_mb=_MAX_UPLOAD_SIZE_MB)


def _read_order(session_dir: Path) -> list[str]:
    order_path = session_dir / _ORDER_FILE
    if order_path.exists():
        try:
            return json.loads(order_path.read_text())
        except json.JSONDecodeError, OSError:
            pass
    return []


def _write_order(session_dir: Path, order: list[str]) -> None:
    (session_dir / _ORDER_FILE).write_text(json.dumps(order))


def _ordered_files(session: SessionContext) -> list[dict[str, object]]:
    """Return files in the user-defined order, falling back to alphabetical."""
    service = _get_service(session)
    all_files = {f["name"]: f for f in service.list_files()}
    saved_order = _read_order(session.session_path)
    ordered = [all_files[n] for n in saved_order if n in all_files]
    remaining = [f for f in all_files.values() if f["name"] not in [x["name"] for x in ordered]]
    return ordered + remaining


def _file_list_response(
    request: Request,
    session: SessionContext,
    errors: list[str] | None = None,
) -> HTMLResponse:
    ordered = _ordered_files(session)
    response = templates.TemplateResponse(
        request=request,
        name="partials/file_list.html",
        context={"files": ordered, "errors": errors or []},
    )
    response.headers["HX-Trigger"] = json.dumps({
        "filesUpdated": {"count": len(ordered)}
    })
    return response


@router.post("/upload", response_class=HTMLResponse)
async def upload_files(
    request: Request,
    session: Annotated[SessionContext, Depends(get_session)],
    files: list[UploadFile],
) -> HTMLResponse:
    """Accept one or more PDF file uploads."""
    service = _get_service(session)
    errors: list[str] = []

    for upload in files:
        data = await upload.read()
        try:
            service.validate_pdf(data, filename=upload.filename or "upload.pdf")
            service.save_file(data, filename=upload.filename or "upload.pdf")
        except UploadError as exc:
            errors.append(str(exc))

    return _file_list_response(request, session, errors)


@router.get("", response_class=HTMLResponse)
async def list_files(
    request: Request,
    session: Annotated[SessionContext, Depends(get_session)],
) -> HTMLResponse:
    """Return the file list HTML fragment."""
    return _file_list_response(request, session)


@router.delete("/{filename}", response_class=HTMLResponse)
async def delete_file(
    request: Request,
    filename: str,
    session: Annotated[SessionContext, Depends(get_session)],
) -> HTMLResponse:
    """Delete a single uploaded file."""
    service = _get_service(session)
    errors: list[str] = []
    try:
        service.delete_file(filename)
        order = _read_order(session.session_path)
        order = [n for n in order if n != filename]
        _write_order(session.session_path, order)
    except UploadError as exc:
        errors.append(str(exc))

    return _file_list_response(request, session, errors)


@router.post("/move", response_class=HTMLResponse)
async def move_file(
    request: Request,
    session: Annotated[SessionContext, Depends(get_session)],
    filename: Annotated[str, Form()],
    direction: Annotated[str, Form()],
) -> HTMLResponse:
    """Move a file one position up or down in the order.

    Args:
        request: Incoming HTTP request.
        session: Current session context.
        filename: The name of the file to move.
        direction: ``"up"`` or ``"down"``.
    """
    service = _get_service(session)
    all_names = [f["name"] for f in service.list_files()]
    saved = _read_order(session.session_path)

    # Build ordered list from saved order + any new files
    ordered = [n for n in saved if n in all_names]
    ordered += [n for n in all_names if n not in ordered]

    if filename in ordered:
        idx = ordered.index(filename)
        if direction == "up" and idx > 0:
            ordered[idx - 1], ordered[idx] = ordered[idx], ordered[idx - 1]
        elif direction == "down" and idx < len(ordered) - 1:
            ordered[idx], ordered[idx + 1] = ordered[idx + 1], ordered[idx]

    _write_order(session.session_path, ordered)
    return _file_list_response(request, session)


@router.post("/reorder", response_class=HTMLResponse)
async def reorder_files(
    request: Request,
    session: Annotated[SessionContext, Depends(get_session)],
    order: list[str],
) -> HTMLResponse:
    """Accept a new file order as a JSON array of filenames."""
    _write_order(session.session_path, order)
    return _file_list_response(request, session)
