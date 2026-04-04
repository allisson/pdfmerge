"""PDF Merge web application entry point."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).parent

app = FastAPI(title="PDF Merge", version="0.1.0")

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/health")
async def health() -> JSONResponse:
    """Health check endpoint."""
    return JSONResponse({"status": "ok"})


# Register routers — imported after app to avoid circular imports
from app.routers import download as _download_router  # noqa: E402
from app.routers import files as _files_router  # noqa: E402
from app.routers import merge as _merge_router  # noqa: E402
from app.routers import session as _session_router  # noqa: E402

app.include_router(_session_router.router)
app.include_router(_files_router.router)
app.include_router(_merge_router.router)
app.include_router(_download_router.router)
