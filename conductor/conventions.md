# Conventions

## Commit Format

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <description>
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

Conductor-specific prefixes:
- `conductor(plan):` — Plan file updates
- `conductor(checkpoint):` — Phase checkpoint commits

## Error Handling

- Use Python's built-in exception hierarchy
- Raise specific exceptions, never bare `raise` or `except:`
- Subprocess errors (qpdf, Ghostscript) should be caught and wrapped with context
- HTTP endpoints should return appropriate status codes with error details

## State Transitions

### Session States
- `new` — Session created, no files uploaded
- `uploading` — Files being uploaded
- `ready` — Files uploaded, awaiting merge configuration
- `processing` — Merge/conversion in progress
- `complete` — Output file ready for download
- `ended` — Session ended by user

### Task States (in plan.md)
- `[ ]` — Not started
- `[~]` — In progress
- `[x]` — Complete (with commit SHA)
