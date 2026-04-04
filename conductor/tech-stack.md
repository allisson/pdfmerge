# Tech Stack — PDF Merge

## Language & Runtime

- **Python 3.14** — Primary language
- **uv** — Package manager and virtual environment tool
- **ruff** — Linter and code formatter

## Backend

- **FastAPI** — Web framework (async, ASGI)
- **Jinja2** — Server-side HTML templating (integrated with FastAPI)
- **uvicorn** — ASGI server

## Frontend

- **Htmx** — Reactive UI via HTML attributes (no JavaScript framework)
- **DaisyUI** — Component library built on Tailwind CSS
- **Tailwind CSS** — Utility-first CSS framework (via DaisyUI)

## PDF Processing

- **qpdf** — PDF merge (subprocess)
- **Ghostscript** — PDF format conversion to PDF/A, PDF/X-1a, PDF/X-3 (subprocess)

## Infrastructure

- **Docker** — Containerized deployment
- **Volume mount:** `/data/` — Stores uploaded and merged files per session (`/data/<uuid>/`)

## Session Management

- **UUIDv7** — Session identifiers (time-sortable)
- **Cookies** — Session persistence and restoration
