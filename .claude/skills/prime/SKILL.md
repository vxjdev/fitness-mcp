---
name: prime
description: Prime context on the fitness-mcp project and the current branch — what the repo is, what this branch changes vs main, what's uncommitted, and any loose ends. Use at the start of a session, or when asked to get up to speed, orient, catch up, or figure out what's happening here / on this branch.
---

# Prime context

Run this at the start of a session to orient yourself on **this repo** and
**this branch** before doing anything else. The driver
`.claude/skills/prime/prime.sh` prints a read-only digest; you then read the
files it surfaces and report a short summary to the user.

Paths are relative to the repo root.

## Step 1 — run the digest

```bash
bash .claude/skills/prime/prime.sh
```

It's read-only (git inspection + `head`/`ls` only — never mutates). Sections:

- **PROJECT** — README or the pyproject/package description + repo root.
- **BRANCH** — current vs default branch, upstream, ahead/behind counts.
- **WORKING TREE** — `clean`, or the uncommitted `git status` + diffstat.
- **THIS BRANCH vs main** — commits and changed files unique to this branch
  (only shown when you're **not** on the default branch). On `main` this is
  replaced by **RECENT COMMITS**.
- **KEY FILES** — entry points that exist (e.g. `server.py`, `init_db.py`).
- **TODO / FIXME / WIP markers** — tracked loose ends.

## Step 2 — read what it surfaced

Based on the digest:

- **Always** read the entry point(s) under KEY FILES you don't already know —
  for this repo that's `server.py` (the FastMCP server + all tools) and
  `init_db.py` (the SQLite schema).
- **On a feature branch:** read the actual changes, not just names —
  `git diff main...HEAD` (use the merge-base the digest printed). That is "what
  this branch is doing."
- **Dirty working tree:** read the uncommitted diff — `git diff` (and
  `git diff --cached` for staged) — that's work in progress you must not clobber.

## Step 3 — report back

Give the user a 3–6 line orientation: what the project is, what branch they're
on and what it changes vs `main`, what's uncommitted, and any TODO/WIP loose
ends worth knowing. Then stop and wait — priming sets up work, it doesn't do it.

## Notes

- **`main` is the default branch** (tracks `origin/main`). On `main` the digest
  shows recent history instead of a branch diff — that's expected, not a bug.
- The digest greps for `TODO/FIXME/XXX/HACK/WIP` in **tracked** files only, and
  excludes `*.lock` and `.claude/`. Untracked scratch files won't appear.
- To also understand how to *run* the server, see the sibling `run-fitness-mcp`
  skill — priming tells you what's here; that one launches and drives it.
