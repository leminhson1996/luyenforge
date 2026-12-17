"""SQLite storage for everything the learner does. One file, no server."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS lesson_open (
    skill_id   TEXT PRIMARY KEY,
    opened_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tested_out (
    skill_id   TEXT PRIMARY KEY,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attempt (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    exercise_id  TEXT NOT NULL,
    skill_id     TEXT NOT NULL,
    passed       INTEGER NOT NULL,
    tests_passed INTEGER NOT NULL,
    tests_total  INTEGER NOT NULL,
    hints_used   INTEGER NOT NULL,
    code         TEXT NOT NULL,
    created_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS draft (
    exercise_id TEXT PRIMARY KEY,
    code        TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS hint_usage (
    exercise_id TEXT PRIMARY KEY,
    used        INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS card_state (
    card_id       TEXT PRIMARY KEY,
    skill_id      TEXT NOT NULL,
    ease          REAL NOT NULL DEFAULT 2.5,   -- legacy (SM-2), unused since FSRS
    interval_days REAL NOT NULL DEFAULT 0,     -- mirrors stability, kept for old databases
    reps          INTEGER NOT NULL,
    lapses        INTEGER NOT NULL,
    due           TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS review (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    card_id     TEXT NOT NULL,
    grade       INTEGER NOT NULL,
    reviewed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS placement_result (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    correct    INTEGER NOT NULL,
    total      INTEGER NOT NULL,
    answers    TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS explanation (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_id   TEXT NOT NULL,
    text       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lab_session (
    lab_id     TEXT PRIMARY KEY,
    flag       TEXT NOT NULL,
    started_at TEXT NOT NULL,
    solved_at  TEXT
);
CREATE TABLE IF NOT EXISTS sim_session (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    scenario_id TEXT NOT NULL,
    transcript  TEXT NOT NULL,          -- JSON list of {role: "you"|"them", text}
    status      TEXT NOT NULL,          -- open | graded
    score       INTEGER,
    debrief     TEXT,                   -- JSON
    created_at  TEXT NOT NULL,
    ended_at    TEXT
);
CREATE TABLE IF NOT EXISTS tutor_message (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_id   TEXT NOT NULL,
    role       TEXT NOT NULL,           -- user | assistant
    text       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lesson_translation (
    skill_id    TEXT NOT NULL,
    lang        TEXT NOT NULL,
    source_hash TEXT NOT NULL,          -- of the English text; a changed lesson is translated again
    body        TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    PRIMARY KEY (skill_id, lang)
);
CREATE TABLE IF NOT EXISTS mission_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    mission_id TEXT NOT NULL,
    week       TEXT NOT NULL,           -- ISO week, e.g. 2026-W50
    outcome    TEXT NOT NULL,           -- done | partly | skipped
    reflection TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS journal (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    day        TEXT NOT NULL,
    text       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def db_path() -> Path:
    default = Path(__file__).resolve().parents[1] / "data" / "forge.db"
    return Path(os.environ.get("FORGE_DB", default))


def connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # FastAPI may run the dependency and the endpoint on different worker threads
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    _migrate(conn)
    return conn


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}


def _migrate(conn: sqlite3.Connection) -> None:
    """Additive, idempotent changes for databases created by an earlier version."""
    cards = _columns(conn, "card_state")
    if "stability" not in cards:
        conn.execute("ALTER TABLE card_state ADD COLUMN stability REAL NOT NULL DEFAULT 0")
        conn.execute("ALTER TABLE card_state ADD COLUMN difficulty REAL NOT NULL DEFAULT 0")
        conn.execute("ALTER TABLE card_state ADD COLUMN last_review TEXT")
        # carry SM-2 intervals over as a starting stability
        conn.execute("UPDATE card_state SET stability = interval_days WHERE reps > 0")
    expl = _columns(conn, "explanation")
    if "score" not in expl:
        conn.execute("ALTER TABLE explanation ADD COLUMN score INTEGER")
        conn.execute("ALTER TABLE explanation ADD COLUMN feedback TEXT")
    conn.commit()
