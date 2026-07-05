# init_db.py — run once to create fitness.db
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS workouts (
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,
    day_type TEXT NOT NULL,
    notes TEXT,
    cardio_finisher TEXT
);

CREATE TABLE IF NOT EXISTS sets (
    id INTEGER PRIMARY KEY,
    workout_id INTEGER NOT NULL REFERENCES workouts(id),
    exercise TEXT NOT NULL,
    set_number INTEGER NOT NULL,
    reps INTEGER,
    weight_kg REAL,
    rpe REAL
);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,
    week INTEGER,
    session_type TEXT,
    distance_km REAL,
    duration_min REAL,
    avg_pace_sec_per_km REAL,
    notes TEXT
);
"""

conn = sqlite3.connect("fitness.db")
conn.executescript(SCHEMA)
conn.commit()
conn.close()
print("fitness.db created with workouts, sets, runs tables.")
