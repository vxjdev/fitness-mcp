---
name: prime-context
description: Prime a session with repo, git, and structural context before non-trivial work on fitness-mcp. Use at the start of an implementation, debugging, or review task to capture branch/diff state, read the key source, map the structure, and state a verification plan before editing.
---

# Prime Context

Run this before any non-trivial implementation, debugging, or review work so edits start from an accurate picture of the repo.

> `fitness-mcp` is a single-file **FastMCP** server: `server.py` defines the `FitnessTracker` MCP and all tools (`ping`, `log_workout`, `log_run`, `get_history`, `get_stats`, `update_run`, `update_set`, `delete_workout`, `delete_run`), backed by a SQLite DB (`fitness.db`) whose schema lives in `init_db.py`. In production it runs over `streamable-http` on port 8000 behind Google OAuth. Python 3.13, deps managed by `uv`. There is no `CLAUDE.md`; `README.md` is empty.

## Gather

- Read `server.py` (the whole server + every tool) and `init_db.py` (the `workouts` / `sets` / `runs` schema). These two files *are* the project.
- Capture git context up front:
  - `git status --short --branch`
  - current branch or detached HEAD
  - `git log --oneline -5`
- Inspect local changes / recent diffs relevant to the task before editing:
  - Dirty tree: `git diff` (and `git diff --cached` for staged) — work in progress you must not clobber.
  - Feature branch: `git diff main...HEAD` — what this branch actually changes vs `main` (the default).
- Map the current structure with `git ls-files` (flat repo: `server.py`, `init_db.py`, `main.py`, `pyproject.toml`, `uv.lock`; skills under `.claude/skills/`).
- When the task touches a **tool's behavior or the DB schema**, note the invariants below before editing — the tool docstrings encode domain rules that callers depend on.

## Report

Before making edits or stating findings, report:

- repo state and branch status (current vs `main`, clean vs dirty)
- recent change context (what the dirty files and last commits are doing)
- files reviewed (at minimum `server.py` + `init_db.py`)
- task-relevant tools or DB tables
- constraints identified:
  - **Assisted-machine exercises:** `weight_kg` is the *assistance* load — lower means stronger, so progress trends downward. Don't invert this in stats/analysis.
  - **Pace** (`avg_pace_sec_per_km`) is *derived* from distance + duration — recompute it, never trust a passed-in value, on any run insert/update.
  - `sets.workout_id` references `workouts(id)`; deleting a workout must delete its sets first (see `delete_workout`).
  - Destructive tools (`delete_*`) are permanent and must be confirmed with the user before calling.
  - Schema changes must land in `init_db.py` *and* stay consistent with the INSERT/UPDATE column lists in `server.py`.
- a verification plan with the narrowest applicable check first

## Verify

There is **no test suite** and no linter configured. Verification runs the tools end-to-end through the sibling **`run-fitness-mcp`** skill's in-memory driver (no HTTP server, no OAuth, throwaway temp DB — never touches the real `fitness.db`):

```bash
export PATH="$HOME/.local/bin:$PATH"
uv sync                                                   # if deps not yet installed
uv run python .claude/skills/run-fitness-mcp/driver.py    # expect: DRIVER PASSED: all checks green
```

- For a change to one tool, first poke that tool ad-hoc using the driver's `Client` pattern (fastest feedback), then run the full driver to confirm nothing else regressed.
- `run-fitness-mcp` covers *how to run and drive* the server in detail; `prime-context` only tells you what's here and how to orient.
