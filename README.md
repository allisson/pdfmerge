# 📄 pdfmerge

> [!WARNING]
> **This project is deprecated and no longer maintained.** Use [pdfmerge-js](https://github.com/allisson/pdfmerge-js) instead: it merges PDFs entirely in the browser, with no backend, and your files never leave your device. Try it at [pdfmerge.allisson.dev](https://pdfmerge.allisson.dev).

A self-hosted web application for merging multiple PDF files into a single document. Supports standard PDF, PDF/A (archival), PDF/X-1a, and PDF/X-3 (print-ready) output formats.

## ✨ Features

- 📁 Upload multiple PDF files and arrange them in merge order
- 🔀 Manual reordering of files before merging
- 🎛️ Output format selection: PDF, PDF/A, PDF/X-1a, PDF/X-3
- ⚡ Real-time processing status via Htmx (no page reload)
- 🔒 Session-based workflow — no accounts, no sign-up
- 📥 Download the merged PDF or end the session and optionally delete files
- 🏠 Runs entirely self-hosted via Docker; no external services required

## 🚀 Quick Start (Docker)

**Prerequisites:** Docker.

You can run the application directly using the published image:

```bash
docker run -d -p 8000:8000 -v pdfmerge_data:/data allisson/pdfmerge:latest
```

Alternatively, if you prefer using Docker Compose:

```bash
git clone https://github.com/allisson/pdfmerge.git
cd pdfmerge
docker compose up -d
```

The app is available at `http://localhost:8000`.

File storage is persisted in the `pdfmerge_data` Docker volume.

## 📋 Supported Output Formats

| Format | Description |
|---|---|
| PDF | Standard PDF output |
| PDF/A | ISO 19005 — long-term archival |
| PDF/X-1a | ISO 15930-1 — print-ready, CMYK/spot color |
| PDF/X-3 | ISO 15930-3 — print-ready, device-independent color |

Format conversion is performed by Ghostscript after qpdf merges the input files.

## ⚙️ Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATA_DIR` | `/data` | Directory for uploaded and merged files |
| `MAX_UPLOAD_SIZE_MB` | `100` | Maximum upload size per file, in megabytes |

These are set in `docker-compose.yml` and passed to the container at runtime.

## 🛠️ Local Development Setup

**Prerequisites:** Python 3.14, [uv](https://docs.astral.sh/uv/), qpdf, Ghostscript.

Install system dependencies (Debian/Ubuntu):

```bash
sudo apt-get install qpdf ghostscript
```

Install Python dependencies:

```bash
uv sync
```

Run the development server:

```bash
uv run uvicorn app.main:app --reload
```

The app is available at `http://localhost:8000`.

### 🔍 Linting and Formatting

```bash
uv run ruff check .
uv run ruff format .
```

### 🧪 Tests

```bash
uv run pytest
```

Test coverage is reported automatically via `pytest-cov`.

## 🗂️ Project Structure

```
pdfmerge/
├── app/
│   ├── routers/          # FastAPI route handlers (files, merge, download, session)
│   ├── services/         # Business logic (upload, merge, convert, pipeline, session)
│   ├── static/           # CSS and static assets
│   └── templates/        # Jinja2 HTML templates
├── tests/
├── docker-compose.yml
├── Dockerfile
└── pyproject.toml
```

## 🧱 Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.14 |
| Web framework | FastAPI + uvicorn |
| Templates | Jinja2 |
| Frontend | Htmx + DaisyUI (Tailwind CSS) |
| PDF merge | qpdf |
| PDF conversion | Ghostscript |
| Package manager | uv |
| Linter/formatter | ruff |
| Infrastructure | Docker |

## 🤝 Contributing

1. Fork the repository and create a branch for your change.
2. Follow the existing code style — run `ruff check .` and `ruff format .` before committing.
3. Add or update tests for any changed behavior — run `pytest` to verify.
4. Open a pull request with a clear description of the change and its motivation.

## 📜 License

MIT — see [LICENSE](./LICENSE).
