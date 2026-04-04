# PDF Merge

## Vision

A self-hosted web application that enables users to merge multiple PDF files into a single document with precise control over output format — supporting PDF (standard), PDF/A (archival), PDF/X-1a, and PDF/X-3 (print-ready) standards.

## Target Users

- Professionals who need to combine PDF documents with specific compliance requirements (print production, archival, accessibility)
- Teams that handle document workflows and need a lightweight, self-hosted tool without third-party dependencies
- Users who need PDF/X output for print-ready files or PDF/A for long-term archival

## Core Goals

1. **Simple merge workflow** — Upload multiple PDFs, define the merge order, select the output format, and download the result
2. **Broad format support** — Support the PDF standards producible via Ghostscript: PDF (general), PDF/A (archival), PDF/X-1a, and PDF/X-3 (print-ready)
3. **Session-based workflow** — UUIDv7-based sessions with cookie persistence for session restoration; files stored in `/data/<uuid>/`
4. **Self-hosted & containerized** — Runs entirely via Docker with a mapped volume for file storage; no external services required

## Primary Features

- **PDF upload & ordering** — Upload multiple PDF files and arrange them in the desired merge order via drag-and-drop or manual reordering
- **Format selection** — Choose the target PDF standard before processing
- **Merge pipeline** — Two-stage processing: qpdf merges files in order, then Ghostscript converts to the chosen format
- **Real-time progress** — Processing status indicator (in progress / complete) via Htmx
- **Download & cleanup** — Download the final merged PDF; end the session with the option to keep or remove files from the server

## Architecture Overview

- **Backend:** Python 3.14 with FastAPI, Jinja2 templates
- **Frontend:** DaisyUI (Tailwind CSS) + Htmx for reactive UI without JavaScript frameworks
- **PDF tooling:** qpdf (merge) + Ghostscript (format conversion) via subprocess
- **Infrastructure:** Docker container with `/data/` volume mount
- **Package management:** uv (package manager), ruff (linter/formatter)
