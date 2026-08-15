#!/usr/bin/env bash
# prime.sh — print a context digest for a fresh agent working on this repo.
# Read-only: only inspects git + files, never mutates anything.
set -euo pipefail

# Resolve repo root so the script works from any cwd.
ROOT=$(git rev-parse --show-toplevel 2>/dev/null) || {
  echo "not a git repo"; exit 1; }
cd "$ROOT"

sec() { printf '\n=== %s ===\n' "$1"; }

# --- Default vs current branch -------------------------------------------
DEFAULT=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null \
  | sed 's#^origin/##')
DEFAULT=${DEFAULT:-main}
CUR=$(git branch --show-current)

sec "PROJECT"
# Prefer README; fall back to the pyproject/package description.
if [ -s README.md ]; then
  head -20 README.md
else
  grep -hE '^(name|description|version)' pyproject.toml 2>/dev/null || true
  grep -hE '"(name|description|version)"' package.json 2>/dev/null || true
fi
echo "root: $ROOT"

sec "BRANCH"
echo "current: ${CUR:-(detached)}   default: $DEFAULT"
UP=$(git rev-parse --abbrev-ref '@{u}' 2>/dev/null || echo "(no upstream)")
echo "upstream: $UP"
if [ -n "$UP" ] && [ "$UP" != "(no upstream)" ]; then
  git rev-list --left-right --count "@{u}...HEAD" 2>/dev/null \
    | awk '{print "behind upstream: "$1"   ahead of upstream: "$2}'
fi

sec "WORKING TREE"
if git diff --quiet && git diff --cached --quiet && \
   [ -z "$(git ls-files --others --exclude-standard)" ]; then
  echo "clean"
else
  git status --short
  echo "--- uncommitted diffstat ---"
  git diff --stat HEAD
fi

# --- Branch work: what makes THIS branch different from default ----------
if [ -n "$CUR" ] && [ "$CUR" != "$DEFAULT" ]; then
  BASE=$(git merge-base HEAD "$DEFAULT" 2>/dev/null \
      || git merge-base HEAD "origin/$DEFAULT" 2>/dev/null || true)
  if [ -n "$BASE" ]; then
    sec "THIS BRANCH vs $DEFAULT (since ${BASE:0:8})"
    git log --oneline "$BASE"..HEAD
    echo "--- files changed on this branch ---"
    git diff --stat "$BASE"..HEAD
  fi
else
  sec "RECENT COMMITS (on $DEFAULT)"
  git log --oneline -8
fi

# --- Orientation: entry points + loose ends ------------------------------
sec "KEY FILES"
ls -1 \
  README.md pyproject.toml package.json go.mod Cargo.toml \
  server.py main.py app.py index.* Makefile Dockerfile \
  2>/dev/null || true

sec "TODO / FIXME / WIP markers"
if git grep -nE '\b(TODO|FIXME|XXX|HACK|WIP)\b' -- \
     ':!*.lock' ':!.claude/*' 2>/dev/null | head -20; then :; else
  echo "(none tracked)"
fi

printf '\n=== END DIGEST ===\n'
