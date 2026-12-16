PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    email         TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL CHECK (role IN ('admin', 'user')) DEFAULT 'user',
    created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    last_login    TEXT
);

CREATE TABLE IF NOT EXISTS locations (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    latitude         REAL    NOT NULL,
    longitude        REAL    NOT NULL,
    accident_count   INTEGER NOT NULL DEFAULT 0,
    serious_count    INTEGER NOT NULL DEFAULT 0,
    fatal_count      INTEGER NOT NULL DEFAULT 0,
    avg_severity     REAL    NOT NULL DEFAULT 0,
    risk_score       REAL    NOT NULL DEFAULT 0,
    risk_category    TEXT    NOT NULL DEFAULT 'Low',
    updated_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (latitude, longitude)
);

CREATE TABLE IF NOT EXISTS accident_records (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    occurred_at    TEXT    NOT NULL,
    latitude       REAL    NOT NULL,
    longitude      REAL    NOT NULL,
    weather        TEXT    NOT NULL,
    road_type      TEXT    NOT NULL,
    road_surface   TEXT    NOT NULL,
    visibility     TEXT    NOT NULL,
    speed_limit    INTEGER NOT NULL,
    lighting       TEXT    NOT NULL,
    day_of_week    TEXT    NOT NULL,
    hour           INTEGER NOT NULL,
    traffic_density TEXT   NOT NULL,
    severity       TEXT    NOT NULL CHECK (severity IN ('Slight', 'Serious', 'Fatal')),
    description    TEXT,
    location_id    INTEGER REFERENCES locations(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_accidents_time   ON accident_records(occurred_at);
CREATE INDEX IF NOT EXISTS idx_accidents_sev   ON accident_records(severity);
CREATE INDEX IF NOT EXISTS idx_accidents_geo  ON accident_records(latitude, longitude);

CREATE TABLE IF NOT EXISTS weather_records (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    weather         TEXT    NOT NULL UNIQUE,
    accident_count  INTEGER NOT NULL DEFAULT 0,
    serious_count   INTEGER NOT NULL DEFAULT 0,
    fatal_count     INTEGER NOT NULL DEFAULT 0,
    avg_severity    REAL    NOT NULL DEFAULT 0,
    updated_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS risk_predictions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    latitude      REAL    NOT NULL,
    longitude     REAL    NOT NULL,
    weather        TEXT    NOT NULL,
    road_type     TEXT    NOT NULL,
    road_surface  TEXT    NOT NULL,
    visibility    TEXT    NOT NULL,
    speed_limit   INTEGER NOT NULL,
    lighting      TEXT    NOT NULL,
    day_of_week   TEXT    NOT NULL,
    hour          INTEGER NOT NULL,
    traffic_density TEXT   NOT NULL,
    severity_probs TEXT    NOT NULL,
    risk_score     REAL    NOT NULL,
    risk_category TEXT     NOT NULL,
    created_at    TEXT     NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_predictions_user ON risk_predictions(user_id);

CREATE TABLE IF NOT EXISTS admin_logs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER REFERENCES users(id) ON DELETE SET NULL,
    username   TEXT,
    action     TEXT NOT NULL,
    details    TEXT,
    ip_address TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
