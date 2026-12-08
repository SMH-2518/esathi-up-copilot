"""Short-lived PostgreSQL or local SQLite transactions for the copilot stores."""
from contextlib import closing, contextmanager
from hashlib import sha256
import os
from pathlib import Path
import sqlite3
from threading import Lock

from fastapi import HTTPException


_initialized = set()
_schema_lock = Lock()


@contextmanager
def transaction(sqlite_path, initialize, unavailable, *, write=False):
    url = os.getenv("DATABASE_URL", "").strip()
    database_errors = (sqlite3.Error, OSError)
    if url:
        try:
            import psycopg
        except ImportError as exc:
            raise HTTPException(503, unavailable) from exc
        database_errors += (psycopg.Error,)
    try:
        if url:
            conn = psycopg.connect(url, connect_timeout=4)
            target = sha256(url.encode()).digest()
        else:
            target = Path(sqlite_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(target, timeout=4)
        with closing(conn):
            if not url:
                conn.execute("PRAGMA foreign_keys=ON")
            key = (target, initialize)
            with _schema_lock:
                if key not in _initialized:
                    if url:
                        conn.execute("SELECT pg_advisory_xact_lock(703946115)")
                    initialize(conn, bool(url))
                    conn.commit()
                    _initialized.add(key)
            if write and not url:
                conn.execute("BEGIN IMMEDIATE")

            def execute(sql, parameters=()):
                return conn.execute(sql.replace("?", "%s") if url else sql, parameters)

            yield execute, (" FOR UPDATE" if write and url else "")
            conn.commit()
    except database_errors as exc:
        raise HTTPException(503, unavailable) from exc
