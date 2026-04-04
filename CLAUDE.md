# PDF Merge

This project uses **Conductor** — a Context-Driven Development workflow for Claude Code.

## Behavioral Directives (CRITICAL)

- **Measure twice, code once.** Always read the relevant files in `conductor/` (index, product, tech-stack, etc.) before writing any code.
- **Plan-First Development.** If a user asks to implement a feature, fix a bug, or perform a refactor, first check `conductor/tracks.md` and the active track's `plan.md`. If no active track matches the request, **suggest running `/conductor:new-track`** before proceeding.
- **Single Source of Truth.** The `conductor/` directory is the authoritative record of project state. Never bypass the workflow defined in `conductor/workflow.md`.

## Available Commands

| Command | Description |
|---|---|
| `/conductor:setup` | Initialize project context (run once) |
| `/conductor:new-track` | Start a new feature or bug fix track |
| `/conductor:implement` | Execute the current track's plan |
| `/conductor:status` | View progress of all tracks |
| `/conductor:review` | Review completed work against guidelines |
| `/conductor:revert` | Revert a track, phase, or task |
| `/conductor:checkpoint` | Create a checkpoint commit for the current phase |

## Project Context Files

- `conductor/product.md` — What we're building and for whom
- `conductor/product-guidelines.md` — Design and content standards
- `conductor/tech-stack.md` — Languages, frameworks, and tools
- `conductor/workflow.md` — Development process and commit strategy
- `conductor/tracks.md` — All active and completed tracks
- `conductor/tracks/<id>/spec.md` — Requirements for a specific track
- `conductor/tracks/<id>/plan.md` — Task checklist for a specific track
