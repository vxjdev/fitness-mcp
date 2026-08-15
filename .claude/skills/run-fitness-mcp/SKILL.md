---
name: run-fitness-mcp
description: Run, launch, build, smoke-test, or drive the fitness-mcp server (a FastMCP fitness tracker with log_workout/log_run/get_stats/... tools). Use when asked to run/start/test the MCP server, verify a change to a tool in server.py, or exercise the tools end-to-end.
---

# Run fitness-mcp

`fitness-mcp` is a **FastMCP** server (`server.py`) exposing 9 fitness-tracker
tools (`ping`, `log_workout`, `log_run`, `get_history`, `get_stats`,
`update_run`, `update_set`, `delete_workout`, `delete_run`) backed by a SQLite
DB (`fitness.db`). In production it runs over `streamable-http` on port 8000
behind **Google OAuth**.

The agent path is **not** the HTTP server — that needs a real Google OAuth
token you can't get headless. Instead drive the tools through FastMCP's
**in-memory `Client`**, which runs the full tool dispatch (schema validation +
serialization) with no server and no auth. That driver is
`.claude/skills/run-fitness-mcp/driver.py`.

All paths below are relative to the repo root (the unit).

## Prerequisites

Needs Python **3.13** (the system Python is too old). `uv` manages both the
interpreter and deps from `uv.lock`:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
```

## Build

```bash
export PATH="$HOME/.local/bin:$PATH"
uv sync
```

## Run (agent path — in-memory driver)

This is what you use to verify a change to any tool in `server.py`. It creates
a throwaway temp DB, logs a workout + a run, reads history/stats, updates and
deletes rows, checks an error path, and prints a pass/fail summary. It never
touches the real `fitness.db`.

```bash
export PATH="$HOME/.local/bin:$PATH"
uv run python .claude/skills/run-fitness-mcp/driver.py
```

Expected tail: `DRIVER PASSED: all checks green` (exit 0). Each tool call is
printed with its result. The driver sets the dummy OAuth env vars itself, so no
setup is needed.

To poke one tool ad-hoc, copy the driver's pattern:

```bash
export PATH="$HOME/.local/bin:$PATH"
export FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_ID=dummy-client-id
export FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_SECRET=dummy-secret
uv run python - <<'PY'
import asyncio, server
from fastmcp import Client
async def m():
    async with Client(server.mcp) as c:
        print((await c.call_tool("ping", {})).data)
asyncio.run(m())
PY
```

## Run (HTTP server path — production shape)

Useful only to confirm the server boots and the auth layer is wired; you cannot
call tools this way without a real Google token. Needs the two OAuth env vars
(dummy values boot fine) and an initialized DB:

```bash
export PATH="$HOME/.local/bin:$PATH"
export FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_ID=dummy-client-id
export FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_SECRET=dummy-secret
uv run python init_db.py          # creates fitness.db (gitignored)
uv run python server.py &         # listens on 0.0.0.0:8000
sleep 2
curl -s -o /dev/null -w "%{http_code}\n" -L -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'   # -> 401 (auth works)
kill %1
```

A `401` with a `www-authenticate: Bearer` header is the **success** signal here
— it means the server booted and OAuth is enforced.

## Gotchas

- **`import server` crashes without OAuth env vars.** `server.py` does
  `os.environ["FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_ID"]` (and `..._SECRET`) at
  **module top level**, so it raises `KeyError` on import until both are set.
  Dummy values are fine — the in-memory transport never validates them.
- **HTTP tool calls need a real Google token.** The `www-authenticate`
  challenge points `resource_metadata` at `https://fitness.vxjdev.com`
  (hard-coded `base_url` in `server.py`), not localhost — auth is bound to the
  production domain. This is why the driver uses the in-memory `Client`.
- **`POST /mcp/` 307-redirects to `/mcp`; `GET /` is 404.** Use `curl -L` and
  hit `/mcp`. There is no health route on `/`.
- **DB path is hard-coded** as module global `DB = "fitness.db"` in `server.py`.
  The driver monkeypatches `server.DB` to a temp file before connecting; do the
  same if you script your own calls, or you'll write into the real DB.
- **Importing `init_db.py` has a side effect** — its top level connects to and
  creates `fitness.db` in the cwd. The driver reads the `SCHEMA` string out of
  the file text instead of importing it, to avoid littering the repo.
- **No test suite.** `driver.py` *is* the smoke test. `main.py` is an unrelated
  stub (`print("Hello from fitness-mcp!")`), not the server.

## Troubleshooting

- `KeyError: 'FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_ID'` on import → export the two
  dummy OAuth env vars (the driver does this for you).
- `ModuleNotFoundError: No module named 'fastmcp'` → you skipped `uv sync`, or
  ran `python` instead of `uv run python`.
- Port 8000 already in use → `lsof -iTCP:8000 -sTCP:LISTEN` then `kill` the pid;
  a prior `server.py` may still be running.
- `sqlite3.OperationalError: no such table` on the HTTP path → run
  `uv run python init_db.py` first.
