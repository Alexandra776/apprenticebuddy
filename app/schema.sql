-- Apprentice Buddy relational schema (SQLite).
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL CHECK (length(name) BETWEEN 2 AND 80),
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'apprentice'
                          CHECK (role IN ('apprentice', 'mentor', 'admin')),
    mentor_id     INTEGER REFERENCES users (id) ON DELETE SET NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS ksbs (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    code     TEXT NOT NULL UNIQUE,
    title    TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('Knowledge', 'Skill', 'Behaviour'))
);

CREATE TABLE IF NOT EXISTS log_entries (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    entry_date    TEXT    NOT NULL,
    hours         REAL    NOT NULL CHECK (hours > 0 AND hours <= 12),
    activity_type TEXT    NOT NULL,
    description   TEXT    NOT NULL CHECK (length(description) BETWEEN 5 AND 500),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Join table: many log entries <-> many KSBs.
CREATE TABLE IF NOT EXISTS log_entry_ksbs (
    log_entry_id INTEGER NOT NULL REFERENCES log_entries (id) ON DELETE CASCADE,
    ksb_id       INTEGER NOT NULL REFERENCES ksbs (id) ON DELETE CASCADE,
    PRIMARY KEY (log_entry_id, ksb_id)
);

CREATE TABLE IF NOT EXISTS reviews (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    apprentice_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    mentor_id     INTEGER REFERENCES users (id) ON DELETE SET NULL,
    review_date   TEXT    NOT NULL,
    comments      TEXT    NOT NULL CHECK (length(comments) BETWEEN 10 AND 1000),
    rating        INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_log_entries_user_date ON log_entries (user_id, entry_date);
CREATE INDEX IF NOT EXISTS idx_reviews_apprentice ON reviews (apprentice_id, review_date);
CREATE INDEX IF NOT EXISTS idx_users_mentor ON users (mentor_id);
