# Schemas

## Track File Schema

Track files live in `conductor/tracks/` and follow this format:

```markdown
# Track: <track-name>

## Metadata
- **Created:** <YYYY-MM-DD>
- **Status:** active | paused | completed
- **Branch:** <branch-name>

## Plan

### Phase 1: <phase-name>
- [ ] Task 1 description
- [ ] Task 2 description

### Phase 2: <phase-name>
- [ ] Task 3 description
```

## Plan Task Format

```
- [ ] Task description                    # Not started
- [~] Task description                    # In progress
- [x] Task description (`abc1234`)        # Complete with commit SHA
```

## Phase Checkpoint Format

```
### Phase 1: <phase-name> [checkpoint: abc1234]
```

## Git Note Format (Task Summary)

```
## Task: <task-name>

**Summary:** <what was done and why>

**Files changed:**
- `path/to/file.py` — <what changed>
- `path/to/test_file.py` — <tests added>

**Key decisions:** <any non-obvious choices made>
```
