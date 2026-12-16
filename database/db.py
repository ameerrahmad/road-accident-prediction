"""SQLite access layer: connections, schema creation and demo seeding."""
import csv
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.security import generate_password_hash

import config

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


# ---------------------------------------------------------------------------
# Connections
# ---------------------------------------------------------------------------
def connect_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    """Connection for the current request context (flask.g)."""
    from flask import g

    if "db" not in g:
        g.db = connect_db()
    return g.db


def close_db(_exc=None):
    from flask import g

    db = g.pop("db", None)
    if db is not None:
        db.commit()
        db.close()


def query(sql, params=(), db=None, one=False):
    db = db or get_db()
    cur = db.execute(sql, params)
    # Auto-commit writes so callers don't need to manage transactions.
    if sql.strip().upper().startswith(("INSERT", "UPDATE", "DELETE", "REPLACE")):
        db.commit()
    rows = cur.fetchall()
    return (rows[0] if rows else None) if one else rows


def execute(sql, params=(), db=None):
    db = db or get_db()
    cur = db.execute(sql, params)
    db.commit()
    return cur.lastrowid# ---------------------------------------------------------------------------
# Schema + seeding
# ---------------------------------------------------------------------------
def init_db():
    conn = connect_db()
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


SEVERITY_WEIGHT = {"Slight": 0.2, "Serious": 0.6, "Fatal": 1.0}


def _location_category(score):
    if score >= config.RISK_MEDIUM_MAX:
        return "High"
    if score >= config.RISK_LOW_MAX:
        return "Medium"
    return "Low"


def rebuild_aggregates(conn):
    """Recompute the locations and weather_records tables from accident data."""
    conn.execute("DELETE FROM locations")
    conn.execute("DELETE FROM weather_records")

    rows = conn.execute(
        """
        SELECT ROUND(latitude, 3) AS lat, ROUND(longitude, 3) AS lng,
               severity, COUNT(*) AS n
        FROM accident_records
        GROUP BY lat, lng, severity
        """
    ).fetchall()

    grouped = {}
    for r in rows:
        key = (r["lat"], r["lng"])
        grouped.setdefault(key, {"count": 0, "serious": 0, "fatal": 0, "weighted": 0.0})
        g = grouped[key]
        g["count"] += r["n"]
        if r["severity"] == "Serious":
            g["serious"] += r["n"]
        elif r["severity"] == "Fatal":
            g["fatal"] += r["n"]
        g["weighted"] += SEVERITY_WEIGHT[r["severity"]] * r["n"]

    for (lat, lng), g in grouped.items():
        avg_sev = g["weighted"] / max(g["count"], 1)
        density = min(1.0, g["count"] / 25.0)
        score = round(0.6 * avg_sev + 0.4 * density, 4)
        conn.execute(
            """
            INSERT INTO locations (latitude, longitude, accident_count, serious_count,
                                   fatal_count, avg_severity, risk_score, risk_category)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (lat, lng, g["count"], g["serious"], g["fatal"], round(avg_sev, 4),
             score, _location_category(score)),
        )

    wrows = conn.execute(
        """
        SELECT weather, severity, COUNT(*) AS n
        FROM accident_records
        GROUP BY weather, severity
        """
    ).fetchall()
    wgroups = {}
    for r in wrows:
        wgroups.setdefault(r["weather"], {"count": 0, "serious": 0, "fatal": 0, "weighted": 0.0})
        w = wgroups[r["weather"]]
        w["count"] += r["n"]
        if r["severity"] == "Serious":
            w["serious"] += r["n"]
        elif r["severity"] == "Fatal":
            w["fatal"] += r["n"]
        w["weighted"] += SEVERITY_WEIGHT[r["severity"]] * r["n"]

    for weather, w in wgroups.items():
        conn.execute(
            """
            INSERT INTO weather_records (weather, accident_count, serious_count,
                                         fatal_count, avg_severity)
            VALUES (?, ?, ?, ?, ?)
            """,
            (weather, w["count"], w["serious"], w["fatal"],
             round(w["weighted"] / max(w["count"], 1), 4)),
        )
    conn.commit()


def seed_database(force=False):
    """Create schema and, when the database is empty, load demo content."""
    init_db()
    conn = connect_db()
    try:
        has_users = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        has_accidents = conn.execute("SELECT COUNT(*) AS c FROM accident_records").fetchone()["c"]

        if has_users == 0 or force:
            if has_users:
                conn.execute("DELETE FROM users")
            for acct in (config.SEED_ADMIN, config.SEED_USER):
                conn.execute(
                    "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
                    (acct["username"], acct["email"],
                     generate_password_hash(acct["password"]), acct["role"]),
                )
            conn.execute(
                "INSERT INTO admin_logs (username, action, details) VALUES (?, ?, ?)",
                ("system", "seed", "Demo accounts created"),
            )

        if has_accidents == 0:
            csv_path = config.DATASET_PATH
            if not os.path.exists(csv_path):
                from ml.generate_dataset import generate_dataset

                generate_dataset(n=6000, out_path=csv_path)
            _import_accidents(conn, csv_path)

        conn.commit()
        rebuild_aggregates(conn)
    finally:
        conn.close()


def _import_accidents(conn, csv_path):
    """Load accident rows from the configured dataset CSV into the database."""
    count = 0
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            severity = row.get("severity", "Slight")
            if severity not in config.SEVERITY_LABELS:
                continue
            conn.execute(
                """
                INSERT INTO accident_records
                    (occurred_at, latitude, longitude, weather, road_type, road_surface,
                     visibility, speed_limit, lighting, day_of_week, hour,
                     traffic_density, severity, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row.get("timestamp") or row.get("occurred_at"),
                    float(row["latitude"]), float(row["longitude"]),
                    row["weather"], row["road_type"], row["road_surface"],
                    row["visibility"], int(float(row["speed_limit"])),
                    row["lighting"], row["day_of_week"], int(float(row["hour"])),
                    row["traffic_density"], severity,
                    row.get("description", ""),
                ),
            )
            count += 1
    conn.commit()
    return count


if __name__ == "__main__":
    seed_database()
    print(f"Database ready at {config.DB_PATH}")
