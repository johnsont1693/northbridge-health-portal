"""SQLite schema and synthetic seed data. All people and results are invented."""

import sqlite3

import click
from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    date_of_birth TEXT NOT NULL,
    mrn TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS clinicians (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    specialty TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lab_results (
    id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES patients(id),
    test_name TEXT NOT NULL,
    value TEXT NOT NULL,
    unit TEXT NOT NULL,
    reference_range TEXT NOT NULL,
    collected_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending_review', 'released')),
    released_by INTEGER REFERENCES clinicians(id),
    released_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY,
    timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    actor_id INTEGER NOT NULL,
    actor_role TEXT NOT NULL CHECK (actor_role IN ('patient', 'clinician')),
    action TEXT NOT NULL,
    patient_id INTEGER NOT NULL REFERENCES patients(id),
    result_id INTEGER NOT NULL REFERENCES lab_results(id)
);
"""

PATIENTS = [
    (1, "Ana Ruiz", "1984-03-12", "NB-100231"),
    (2, "Ben Okafor", "1979-11-02", "NB-100487"),
    (3, "Chloe Martin", "1992-07-21", "NB-100562"),
]

CLINICIANS = [
    (1, "Dr. Priya Lee", "Internal Medicine"),
]

LAB_RESULTS = [
    (1, 1, "Hemoglobin A1c", "5.6", "%", "4.0-5.6", "2026-11-18 08:40", "released", 1, "2026-11-19 09:12"),
    (2, 1, "LDL Cholesterol", "128", "mg/dL", "< 100", "2026-11-18 08:40", "released", 1, "2026-11-19 09:14"),
    (3, 1, "TSH", "2.1", "mIU/L", "0.4-4.0", "2026-12-01 07:55", "pending_review", None, None),
    (4, 2, "Hemoglobin A1c", "7.2", "%", "4.0-5.6", "2026-11-25 10:05", "released", 1, "2026-11-26 16:30"),
    (5, 2, "Creatinine", "1.1", "mg/dL", "0.7-1.3", "2026-12-01 09:20", "pending_review", None, None),
    (6, 3, "Vitamin D, 25-OH", "22", "ng/mL", "30-100", "2026-11-28 11:15", "released", 1, "2026-11-30 08:05"),
]


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(current_app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    return conn


def get_db() -> sqlite3.Connection:
    conn = g.get("db")
    if conn is None:
        conn = _connect()
        g.db = conn
    return conn


def close_db(_error=None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def _seed(conn: sqlite3.Connection) -> None:
    conn.executemany("INSERT INTO patients VALUES (?, ?, ?, ?)", PATIENTS)
    conn.executemany("INSERT INTO clinicians VALUES (?, ?, ?)", CLINICIANS)
    conn.executemany(
        "INSERT INTO lab_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", LAB_RESULTS
    )


def ensure_db() -> None:
    """Create tables if missing and seed synthetic data into an empty database."""
    conn = get_db()
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 0:
        _seed(conn)
    conn.commit()


def reset_db() -> None:
    conn = get_db()
    conn.executescript(
        "DROP TABLE IF EXISTS audit_events; DROP TABLE IF EXISTS lab_results;"
        " DROP TABLE IF EXISTS clinicians; DROP TABLE IF EXISTS patients;"
    )
    conn.commit()
    ensure_db()


@click.command("reset-db")
def reset_db_command():
    """Drop all tables and reload the synthetic demo data."""
    reset_db()
    click.echo("Demo database reset with synthetic data.")


def init_app(app) -> None:
    app.teardown_appcontext(close_db)
    app.cli.add_command(reset_db_command)
