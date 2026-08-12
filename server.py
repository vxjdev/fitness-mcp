# server.py
import hmac
import os
from collections import defaultdict
from dotenv import load_dotenv
from fastmcp import FastMCP
from fastmcp.server.auth.providers.google import GoogleProvider
from datetime import date as date_cls
from starlette.requests import Request
from starlette.responses import JSONResponse
import sqlite3

load_dotenv()

auth = GoogleProvider(
    client_id=os.environ["FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_ID"],
    client_secret=os.environ["FASTMCP_SERVER_AUTH_GOOGLE_CLIENT_SECRET"],
    base_url="https://fitness.vxjdev.com",  
)

mcp = FastMCP("FitnessTracker", auth=auth)
DB = "fitness.db"

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

@mcp.tool
def ping() -> dict:
    """Health check — confirms the server is reachable."""
    return {"status": "ok", "service": "fitness-tracker"}

@mcp.tool
def log_workout(
    day_type: str,
    sets: list[dict],
    date: str | None = None,
    cardio_finisher: str | None = None,
    notes: str | None = None,
) -> dict:
    """Log a completed gym session.

    day_type: one of 'push', 'pull', 'legs', 'full_body'.
    sets: list of dicts, each like
        {"exercise": "assisted_pull_up", "set_number": 1,
         "reps": 8, "weight_kg": 40, "rpe": 8}.
        NOTE: for assisted machine exercises, weight_kg is the ASSISTANCE
        load — lower means stronger, so progress trends downward.
    date: ISO 8601 (YYYY-MM-DD). Defaults to today.
    """
    d = date or date_cls.today().isoformat()
    conn = db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO workouts (date, day_type, cardio_finisher, notes) "
        "VALUES (?, ?, ?, ?)",
        (d, day_type, cardio_finisher, notes),
    )
    wid = cur.lastrowid
    for s in sets:
        cur.execute(
            "INSERT INTO sets (workout_id, exercise, set_number, reps, "
            "weight_kg, rpe) VALUES (?, ?, ?, ?, ?, ?)",
            (wid, s["exercise"], s.get("set_number"), s.get("reps"),
             s.get("weight_kg"), s.get("rpe")),
        )
    conn.commit()
    conn.close()
    return {"workout_id": wid, "date": d, "sets_logged": len(sets)}

@mcp.tool
def log_run(
    distance_km: float,
    duration_min: float,
    session_type: str | None = None,
    week: int | None = None,
    date: str | None = None,
    notes: str | None = None,
) -> dict:
    """Log a completed run from the 24-week 10k program.

    session_type: 'run_walk', 'continuous', 'taper', or 'race'.
    week: which week (1-24) of the program.
    Pace is computed automatically.
    """
    d = date or date_cls.today().isoformat()
    pace = round(duration_min * 60 / distance_km) if distance_km else None
    conn = db()
    conn.execute(
        "INSERT INTO runs (date, week, session_type, distance_km, "
        "duration_min, avg_pace_sec_per_km, notes) VALUES (?,?,?,?,?,?,?)",
        (d, week, session_type, distance_km, duration_min, pace, notes),
    )
    conn.commit()
    conn.close()
    mm, ss = divmod(pace or 0, 60)
    return {"date": d, "distance_km": distance_km,
            "pace": f"{mm}:{ss:02d}/km"}

@mcp.tool
def get_history(
    domain: str,
    limit: int = 20,
    exercise: str | None = None,
    since: str | None = None,
) -> list[dict]:
    """Retrieve recent sessions.

    domain: 'gym' or 'running'.
    exercise: optional filter (gym only), e.g. 'assisted_pull_up'.
    since: optional ISO date lower bound.
    Returns most recent first.
    """
    conn = db()
    if domain == "running":
        q = "SELECT * FROM runs"
        params = []
        if since:
            q += " WHERE date >= ?"; params.append(since)
        q += " ORDER BY date DESC LIMIT ?"; params.append(limit)
        rows = conn.execute(q, params).fetchall()
    else:
        q = ("SELECT w.id AS workout_id, s.id AS set_id, "
             "w.date, w.day_type, s.exercise, s.set_number, "
             "s.reps, s.weight_kg, s.rpe FROM workouts w "
             "JOIN sets s ON s.workout_id = w.id")
        clauses, params = [], []
        if exercise:
            clauses.append("s.exercise = ?"); params.append(exercise)
        if since:
            clauses.append("w.date >= ?"); params.append(since)
        if clauses:
            q += " WHERE " + " AND ".join(clauses)
        q += " ORDER BY w.date DESC LIMIT ?"; params.append(limit)
        rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@mcp.tool
def get_stats(domain: str, exercise: str | None = None) -> dict:
    """Summary stats for progress monitoring.

    domain: 'gym' or 'running'.
    For gym: best weight and reps per exercise (optionally one exercise).
    For running: totals, average pace, and the last four runs.
    """
    conn = db()
    if domain == "running":
        row = conn.execute(
            "SELECT COUNT(*) n, ROUND(SUM(distance_km),1) total_km, "
            "ROUND(AVG(avg_pace_sec_per_km)) avg_pace FROM runs"
        ).fetchone()
        last4 = conn.execute(
            "SELECT date, distance_km, avg_pace_sec_per_km FROM runs "
            "ORDER BY date DESC LIMIT 4"
        ).fetchall()
        conn.close()
        return {"total_runs": row["n"], "total_km": row["total_km"],
                "avg_pace_sec": row["avg_pace"],
                "recent": [dict(r) for r in last4]}
    else:
        q = ("SELECT s.exercise, MAX(s.weight_kg) best_weight, "
             "MAX(s.reps) best_reps FROM sets s")
        params = []
        if exercise:
            q += " WHERE s.exercise = ?"; params.append(exercise)
        q += " GROUP BY s.exercise"
        rows = conn.execute(q, params).fetchall()
        conn.close()
        return {"exercises": [dict(r) for r in rows]}

@mcp.tool
def delete_workout(workout_id: int) -> dict:
    """Delete a gym workout and all its sets.

    Use get_history first to find the workout_id.
    This is permanent - confirm with the user before calling.
    """
    conn = db()
    cur = conn.cursor()
    row = cur.execute(
        "SELECT date, day_type FROM workouts WHERE id = ?", (workout_id,)
    ).fetchone()
    if row is None:
        conn.close()
        return {"deleted": False, "reason": f"No workout with id {workout_id}"}
    cur.execute("DELETE FROM sets WHERE workout_id = ?", (workout_id,))
    sets_removed = cur.rowcount
    cur.execute("DELETE FROM workouts WHERE id = ?", (workout_id,))
    conn.commit()
    conn.close()
    return {"deleted": True, "workout_id": workout_id,
            "date": row["date"], "day_type": row["day_type"],
            "sets_removed": sets_removed}


@mcp.tool
def delete_run(run_id: int) -> dict:
    """Delete a logged run.

    Use get_history first to find the run id.
    This is permanent - confirm with the user before calling.
    """
    conn = db()
    cur = conn.cursor()
    row = cur.execute(
        "SELECT date, distance_km FROM runs WHERE id = ?", (run_id,)
    ).fetchone()
    if row is None:
        conn.close()
        return {"deleted": False, "reason": f"No run with id {run_id}"}
    cur.execute("DELETE FROM runs WHERE id = ?", (run_id,))
    conn.commit()
    conn.close()
    return {"deleted": True, "run_id": run_id,
            "date": row["date"], "distance_km": row["distance_km"]}
@mcp.tool
def update_run(
    run_id: int,
    distance_km: float | None = None,
    duration_min: float | None = None,
    session_type: str | None = None,
    week: int | None = None,
    date: str | None = None,
    notes: str | None = None,
) -> dict:
    """Update fields on an existing run. Only provided fields change.

    Pace is recomputed automatically if distance or duration changes.
    Use get_history first to find the run id.
    """
    conn = db()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    if row is None:
        conn.close()
        return {"updated": False, "reason": f"No run with id {run_id}"}

    new = dict(row)
    for field, val in [("distance_km", distance_km), ("duration_min", duration_min),
                       ("session_type", session_type), ("week", week),
                       ("date", date), ("notes", notes)]:
        if val is not None:
            new[field] = val
    if new["distance_km"]:
        new["avg_pace_sec_per_km"] = round(new["duration_min"] * 60 / new["distance_km"])

    cur.execute(
        "UPDATE runs SET date=?, week=?, session_type=?, distance_km=?, "
        "duration_min=?, avg_pace_sec_per_km=?, notes=? WHERE id=?",
        (new["date"], new["week"], new["session_type"], new["distance_km"],
         new["duration_min"], new["avg_pace_sec_per_km"], new["notes"], run_id),
    )
    conn.commit()
    conn.close()
    return {"updated": True, "run": {k: new[k] for k in
            ("id", "date", "week", "session_type", "distance_km",
             "duration_min", "avg_pace_sec_per_km", "notes")}}


@mcp.tool
def update_set(
    set_id: int,
    exercise: str | None = None,
    reps: int | None = None,
    weight_kg: float | None = None,
    rpe: float | None = None,
) -> dict:
    """Update fields on a single gym set. Only provided fields change.

    Use get_history (domain='gym') first to find the set_id.
    For assisted machine exercises, weight_kg is the ASSISTANCE load.
    """
    conn = db()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM sets WHERE id = ?", (set_id,)).fetchone()
    if row is None:
        conn.close()
        return {"updated": False, "reason": f"No set with id {set_id}"}

    new = dict(row)
    for field, val in [("exercise", exercise), ("reps", reps),
                       ("weight_kg", weight_kg), ("rpe", rpe)]:
        if val is not None:
            new[field] = val

    cur.execute(
        "UPDATE sets SET exercise=?, reps=?, weight_kg=?, rpe=? WHERE id=?",
        (new["exercise"], new["reps"], new["weight_kg"], new["rpe"], set_id),
    )
    conn.commit()
    conn.close()
    return {"updated": True, "set": {k: new[k] for k in
            ("id", "workout_id", "exercise", "set_number",
             "reps", "weight_kg", "rpe")}}

# ---------------------------------------------------------------------------
# Dashboard data API. The Next.js frontend in web/ fetches this server-side.
# ---------------------------------------------------------------------------

# The three barbell lifts the strength chart tracks, with goal weights (kg).
STRENGTH_GOALS = {"bench_press": 80.0, "deadlift": 150.0, "squat": 100.0}

# Running goals: 7:41/km (461 s) target pace, 6.5 km target single-run distance.
RUN_GOALS = {"pace_sec_per_km": 7 * 60 + 41, "distance_km": 6.5}

# Data-entry variants that mean the same exercise -> one canonical name.
EXERCISE_ALIASES = {
    "bench": "bench_press",
    "lat_raise": "lateral_raise",
    "lat_raises": "lateral_raise",
}


def _canon(exercise: str) -> str:
    return EXERCISE_ALIASES.get(exercise, exercise)


def build_dashboard_data() -> dict:
    """Assemble everything the dashboard renders, straight from the DB."""
    conn = db()
    set_rows = conn.execute(
        "SELECT w.date, w.day_type, s.exercise, s.reps, s.weight_kg "
        "FROM sets s JOIN workouts w ON w.id = s.workout_id"
    ).fetchall()
    run_rows = conn.execute(
        "SELECT date, week, session_type, distance_km, duration_min, "
        "avg_pace_sec_per_km, notes FROM runs ORDER BY date"
    ).fetchall()
    conn.close()

    # Strength time series: top-set (heaviest) weight per lift per date.
    tops: dict[str, dict[str, float]] = {lift: {} for lift in STRENGTH_GOALS}
    for r in set_rows:
        ex = _canon(r["exercise"])
        if ex in tops and r["weight_kg"] is not None:
            d = r["date"]
            tops[ex][d] = max(tops[ex].get(d, 0.0), r["weight_kg"])
    strength_series = {
        lift: [{"date": d, "weight": w} for d, w in sorted(pts.items())]
        for lift, pts in tops.items()
    }

    # Personal records grouped by session type (push / pull / legs / ...).
    prs: dict[str, dict[str, dict]] = defaultdict(dict)
    for r in set_rows:
        w = r["weight_kg"]
        if w is None:
            continue
        day_type, ex, reps, date = r["day_type"], _canon(r["exercise"]), r["reps"], r["date"]
        assisted = ex.startswith("assisted")  # lower load = stronger
        rec = prs[day_type].get(ex)
        # For assisted machines the PR is the *lowest* assistance load; for
        # everything else it is the heaviest weight.
        better = (rec is None) or (w < rec["best_weight"] if assisted else w > rec["best_weight"])
        e1rm = None if assisted else round(w * (1 + (reps or 0) / 30), 1)
        if rec is None:
            prs[day_type][ex] = {
                "exercise": ex, "best_weight": w, "best_reps": reps,
                "est_1rm": e1rm, "last_date": date, "assisted": assisted,
            }
        else:
            if better:
                rec["best_weight"] = w
                rec["best_reps"] = reps
            elif w == rec["best_weight"] and (reps or 0) > (rec["best_reps"] or 0):
                rec["best_reps"] = reps
            if e1rm is not None:
                rec["est_1rm"] = max(rec["est_1rm"] or 0, e1rm)
            if date > rec["last_date"]:
                rec["last_date"] = date
    prs_out = {
        day_type: sorted(recs.values(), key=lambda x: x["exercise"])
        for day_type, recs in prs.items()
    }

    # Runs: per-run pace and distance over time, plus a detail table.
    runs = [dict(r) for r in run_rows]
    pace_series = [
        {"date": r["date"], "pace_sec": r["avg_pace_sec_per_km"]}
        for r in runs if r["avg_pace_sec_per_km"]
    ]
    distance_series = [
        {"date": r["date"], "distance_km": r["distance_km"]}
        for r in runs if r["distance_km"] is not None
    ]

    return {
        "generated_at": date_cls.today().isoformat(),
        "strength": {"goals": STRENGTH_GOALS, "series": strength_series},
        "prs": prs_out,
        "runs": {
            "goals": RUN_GOALS,
            "pace_series": pace_series,
            "distance_series": distance_series,
            "table": runs,
        },
    }


# The data API is plain HTTP and is NOT behind the MCP Google auth, so it is
# protected by a shared token. Set DASHBOARD_TOKEN in the environment to require
# it (the Next frontend sends it as the X-Dashboard-Token header); leave it unset
# for open local development.
DASHBOARD_TOKEN = os.environ.get("DASHBOARD_TOKEN")


def _dashboard_authorized(request: Request) -> bool:
    """True if the request carries the right token (or the gate is disabled)."""
    if not DASHBOARD_TOKEN:
        return True
    supplied = (
        request.headers.get("X-Dashboard-Token")
        or request.query_params.get("token")
    )
    return bool(supplied) and hmac.compare_digest(supplied, DASHBOARD_TOKEN)


@mcp.custom_route("/api/dashboard-data", methods=["GET"])
async def dashboard_data(request: Request) -> JSONResponse:
    """Live JSON feed the dashboard fetches on load."""
    if not _dashboard_authorized(request):
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    return JSONResponse(build_dashboard_data())


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000)
