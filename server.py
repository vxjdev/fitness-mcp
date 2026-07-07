# server.py
import os
from dotenv import load_dotenv
from fastmcp import FastMCP
from fastmcp.server.auth.providers.google import GoogleProvider
from datetime import date as date_cls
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

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000)
