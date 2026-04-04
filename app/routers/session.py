"""Session management routes."""

import shutil
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.dependencies import SessionContext, get_session
from app.routers.merge import cleanup_pipeline

_BASE_DIR = Path(__file__).parent.parent

router = APIRouter()
templates = Jinja2Templates(directory=str(_BASE_DIR / "templates"))


@router.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    session: Annotated[SessionContext, Depends(get_session)],
) -> HTMLResponse:
    """Serve the main page, creating or restoring a session."""
    html = templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "session_id": session.session_id,
            "is_new": session.is_new,
        },
    )
    html.set_cookie(
        key="session_id",
        value=session.session_id,
        httponly=True,
        samesite="lax",
    )
    return html


@router.post("/session/end")
async def end_session(
    session: Annotated[SessionContext, Depends(get_session)],
    action: Annotated[str, Form()] = "keep",
) -> Response:
    """End the current session, optionally deleting uploaded files.

    Args:
        session: Current session context.
        action: ``"delete"`` removes the session directory; ``"keep"`` leaves files in place.

    Returns:
        Redirect to the home page with the session cookie cleared.
    """
    if action == "delete" and session.session_path.exists():
        shutil.rmtree(session.session_path, ignore_errors=True)

    cleanup_pipeline(session.session_id)

    redirect = RedirectResponse(url="/", status_code=303)
    redirect.delete_cookie("session_id")
    return redirect
