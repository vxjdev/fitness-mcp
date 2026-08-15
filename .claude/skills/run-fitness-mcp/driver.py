#!/usr/bin/env python3
"""In-memory driver for the FitnessTracker MCP server.

Drives every tool through FastMCP's in-memory Client, which exercises the
full tool dispatch (JSON-schema validation + result serialization) WITHOUT
starting an HTTP server and WITHOUT Google OAuth. This is the fast path for
verifying changes to the tool functions in server.py.

The real server (server.py) hard-reads two Google OAuth env vars at import
time, so we set dummy values before importing it. The in-memory transport
never checks them.

The server module hard-codes DB = "fitness.db"; we point it at a throwaway
temp DB and load the schema straight out of init_db.py so the driver never
touches the user's real fitness.db.

Usage:
    export FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_ID=dummy-client-id
    export FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_SECRET=dummy-secret
    uv run python .claude/skills/run-fitness-mcp/driver.py
"""
import asyncio
import os
import re
import sqlite3
import sys
import tempfile

# server.py needs these at import time; dummy values are fine in-memory.
os.environ.setdefault("FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_ID", "dummy-client-id")
os.environ.setdefault("FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_SECRET", "dummy-secret")

# Run from the repo root regardless of cwd.
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO)

import server  # noqa: E402
from fastmcp import Client  # noqa: E402


def load_schema():
    """Pull the CREATE TABLE block out of init_db.py without executing it
    (importing init_db would create a real fitness.db in the cwd)."""
    src = open(os.path.join(REPO, "init_db.py")).read()
    return re.search(r'SCHEMA = """(.*?)"""', src, re.S).group(1)


def check(label, cond):
    mark = "OK " if cond else "FAIL"
    print(f"  [{mark}] {label}")
    if not cond:
        check.failed += 1
check.failed = 0


async def main():
    tmp = tempfile.mktemp(suffix=".db")
    server.DB = tmp
    sqlite3.connect(tmp).executescript(load_schema())

    async with Client(server.mcp) as c:
        tools = sorted(t.name for t in await c.list_tools())
        print("TOOLS:", tools)
        check("9 tools registered", len(tools) == 9)

        r = await c.call_tool("ping", {})
        print("ping ->", r.data)
        check("ping ok", r.data.get("status") == "ok")

        r = await c.call_tool("log_workout", {
            "day_type": "pull",
            "date": "2026-07-19",
            "sets": [
                {"exercise": "assisted_pull_up", "set_number": 1,
                 "reps": 8, "weight_kg": 40, "rpe": 8},
                {"exercise": "assisted_pull_up", "set_number": 2,
                 "reps": 7, "weight_kg": 40, "rpe": 9},
            ],
        })
        print("log_workout ->", r.data)
        wid = r.data["workout_id"]
        check("2 sets logged", r.data["sets_logged"] == 2)

        r = await c.call_tool("log_run", {
            "distance_km": 5.0, "duration_min": 30.0,
            "session_type": "continuous", "week": 6, "date": "2026-07-18",
        })
        print("log_run ->", r.data)
        check("pace computed 6:00/km", r.data["pace"] == "6:00/km")

        r = await c.call_tool("get_history", {"domain": "gym"})
        print("get_history gym ->", len(r.data), "rows")
        set_id = r.data[0]["set_id"]
        check("gym history has rows", len(r.data) == 2)

        r = await c.call_tool("get_history", {"domain": "running"})
        check("running history has rows", len(r.data) == 1)

        r = await c.call_tool("get_stats", {"domain": "gym"})
        print("get_stats gym ->", r.data)
        check("gym stats present", len(r.data["exercises"]) == 1)

        r = await c.call_tool("get_stats", {"domain": "running"})
        print("get_stats running ->", r.data)
        check("avg pace 360s", r.data["avg_pace_sec"] == 360)

        r = await c.call_tool("update_set", {"set_id": set_id, "weight_kg": 35})
        print("update_set ->", r.data)
        check("set updated to 35kg", r.data["set"]["weight_kg"] == 35)

        # find the run id, then update + delete it
        runs = (await c.call_tool("get_history", {"domain": "running"})).data
        run_id = runs[0]["id"]
        r = await c.call_tool("update_run", {"run_id": run_id, "distance_km": 6.0})
        print("update_run ->", r.data)
        check("run pace recomputed", r.data["run"]["avg_pace_sec_per_km"] == 300)

        r = await c.call_tool("delete_run", {"run_id": run_id})
        check("run deleted", r.data["deleted"] is True)

        r = await c.call_tool("delete_workout", {"workout_id": wid})
        print("delete_workout ->", r.data)
        check("workout deleted, 2 sets removed", r.data["sets_removed"] == 2)

        # error path: deleting a nonexistent id returns deleted:False, not a crash
        r = await c.call_tool("delete_run", {"run_id": 99999})
        check("missing run -> deleted False", r.data["deleted"] is False)

    os.remove(tmp)
    print()
    if check.failed:
        print(f"DRIVER FAILED: {check.failed} check(s) failed")
        sys.exit(1)
    print("DRIVER PASSED: all checks green")


if __name__ == "__main__":
    asyncio.run(main())
