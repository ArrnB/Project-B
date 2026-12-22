import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import current_app, g

SCHEMA = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")


def connect(file):
    # isolation_level=None turns off Python's implicit transactions. transaction() below is explicit instead.
    db = sqlite3.connect(file, isolation_level=None)
    db.row_factory = lambda cursor, row: dict(zip((column[0] for column in cursor.description), row))
    db.execute("PRAGMA foreign_keys = ON")
    # With WAL this cannot corrupt the file. A power cut could lose the last few changes, but saves are far faster.
    db.execute("PRAGMA synchronous = NORMAL")
    return db


def open_database(file):
    """Connects and makes sure the tables exist."""
    if file != ":memory:":
        Path(file).parent.mkdir(parents=True, exist_ok=True)
    db = connect(file)
    db.execute("PRAGMA journal_mode = WAL")
    db.executescript(SCHEMA)
    return db


def get_db():
    """One connection per request, closed by close_db when the request ends."""
    if "db" not in g:
        g.db = connect(current_app.config["DB_FILE"])
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def transaction(db):
    # IMMEDIATE takes the write lock first, so nothing can change between a check and the write that relies on it.
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def scalar(db, sql, params=()):
    """The first column of the first row, or None."""
    row = db.execute(sql, params).fetchone()
    return next(iter(row.values())) if row else None
