import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime


def now():
    return datetime.now(UTC).isoformat()


@contextmanager
def connection(path, *, write=False):
    db = sqlite3.connect(path, timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def initialize(path):
    with connection(path, write=True) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user')""")
        db.execute("""CREATE TABLE IF NOT EXISTS sessions (
            digest TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users,
            expires TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE COLLATE NOCASE,
            name TEXT NOT NULL, venue TEXT NOT NULL, category TEXT NOT NULL,
            starts_at TEXT NOT NULL, price_paise INTEGER NOT NULL CHECK(price_paise>=0),
            seats INTEGER NOT NULL CHECK(seats>=0))""")
        db.execute("""CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users,
            event_id INTEGER NOT NULL REFERENCES events, tickets INTEGER NOT NULL CHECK(tickets>0),
            total_paise INTEGER NOT NULL, booked_at TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('confirmed','cancelled')))""")
