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
