"""Download endpoint: serve the merged/converted PDF."""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse, Response

from app.dependencies import SessionContext, get_session

router = APIRouter()

_OUTPUT_CANDIDATES = ("output.pdf", "merged.pdf")


@router.get("/download")
async def download(
    session: Annotated[SessionContext, Depends(get_session)],
) -> Response:
    """Serve the final merged PDF for download."""
    output_path: Path | None = None
    for candidate in _OUTPUT_CANDIDATES:
        p = session.session_path / candidate
        if p.exists():
            output_path = p
            break

    if output_path is None:
        return Response(status_code=404, content="No merged file available.")

    return FileResponse(
        path=output_path,
        media_type="application/pdf",
        filename="merged.pdf",
        headers={"Content-Disposition": 'attachment; filename="merged.pdf"'},
    )
