import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path.home() / ".decisions" / "decisions.db"


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS decisions (
                id          INTEGER PRIMARY KEY,
                title       TEXT NOT NULL,
                context     TEXT,
                options     TEXT,
                choice      TEXT NOT NULL,
                confidence  INTEGER,
                risk        TEXT,
                reasoning   TEXT,
                tags        TEXT,
                created_at  TEXT NOT NULL,
                review_at   TEXT
            );

            CREATE TABLE IF NOT EXISTS reviews (
                id            INTEGER PRIMARY KEY,
                decision_id   INTEGER NOT NULL REFERENCES decisions(id),
                outcome       TEXT,
                satisfaction  INTEGER,
                learned       TEXT,
                reviewed_at   TEXT NOT NULL
            );
        """)
