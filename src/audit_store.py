"""Expiring encrypted audit results and portal attachments, addressed by a private audit ID."""
import base64
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
from time import time as now
import uuid

from cryptography.fernet import Fernet
from fastapi import HTTPException
from pydantic import BaseModel

from src.database import transaction
from src.rule_engine import AuditResult


TTL_SECONDS = 600
_EXPIRED = "Invalid or expired audit_id. Please run a document audit in Step 2 first."


def _initialize(conn, postgres):
    conn.execute("""CREATE TABLE IF NOT EXISTS esathi_audit_results (
        lookup TEXT PRIMARY KEY, expires_at BIGINT NOT NULL, payload BYTEA NOT NULL)""")
    conn.execute("CREATE INDEX IF NOT EXISTS esathi_audit_expiry ON esathi_audit_results(expires_at)")
    conn.execute("""CREATE TABLE IF NOT EXISTS esathi_audit_files (
        lookup TEXT NOT NULL REFERENCES esathi_audit_results(lookup) ON DELETE CASCADE,
        slot TEXT NOT NULL, payload BYTEA NOT NULL, PRIMARY KEY (lookup, slot))""")


def _database(write=False):
    path = os.getenv("AUDIT_SQLITE_PATH") or Path(__file__).resolve().parents[1] / ".chat-data" / "audits.sqlite3"
    return transaction(path, _initialize, "Audit storage is temporarily unavailable. Please retry.", write=write)


def _keys(audit_id):
    # A random bearer ID is needed to decrypt. The database only holds a separate lookup digest.
    value = audit_id.encode()
    lookup = sha256(b"esathi.audit.lookup.v1:" + value).hexdigest()
    cipher = Fernet(base64.urlsafe_b64encode(sha256(b"esathi.audit.payload.v1:" + value).digest()))
    return lookup, cipher


def _model_json(value):
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    raise TypeError(f"Unsupported audit field type: {type(value).__name__}")


def _seal(cipher, session):
    return cipher.encrypt(json.dumps(session, default=_model_json, ensure_ascii=False, separators=(",", ":")).encode())


def _open(cipher, payload):
    session = json.loads(cipher.decrypt(bytes(payload)))
    session["audit_result"] = AuditResult.model_validate(session["audit_result"])
    return session


def purge_expired():
    with _database(write=True) as (execute, _):
        execute("DELETE FROM esathi_audit_results WHERE expires_at <= ?", (now(),))


def save(session):
    audit_id = str(uuid.uuid4())
    key, cipher = _keys(audit_id)
    session = dict(session)
    files = session.pop("slot_files", {})
    expires_at = int(now()) + TTL_SECONDS
    session["expires_at"] = expires_at
    with _database(write=True) as (execute, _):
        execute("DELETE FROM esathi_audit_results WHERE expires_at <= ?", (now(),))
        execute("INSERT INTO esathi_audit_results(lookup,expires_at,payload) VALUES(?,?,?)",
                (key, expires_at, _seal(cipher, session)))
        if session["audit_result"].overall_status == "APPLICATION_READY":
            for slot, data in files.items():
                execute("INSERT INTO esathi_audit_files(lookup,slot,payload) VALUES(?,?,?)",
                        (key, slot, cipher.encrypt(data)))
    return audit_id


def lookup(audit_id, *, attachments=False):
    if not audit_id or len(audit_id) != 36:
        return None
    key, cipher = _keys(audit_id)
    with _database() as (execute, _):
        row = execute("SELECT payload FROM esathi_audit_results WHERE lookup=? AND expires_at>?",
                      (key, now())).fetchone()
        if not row:
            return None
        session = _open(cipher, row[0])
        if attachments:
            session["slot_files"] = {slot: cipher.decrypt(bytes(data)) for slot, data in
                                     execute("SELECT slot,payload FROM esathi_audit_files WHERE lookup=?", (key,))}
    return session if session["expires_at"] > now() else None


def get(audit_id, *, attachments=False):
    session = lookup(audit_id, attachments=attachments)
    if session is None:
        raise HTTPException(400, _EXPIRED)
    return session


@contextmanager
def edit(audit_id):
    """Serialize filing/QR metadata updates without reading or rewriting attachments."""
    if not audit_id or len(audit_id) != 36:
        raise HTTPException(400, _EXPIRED)
    key, cipher = _keys(audit_id)
    with _database(write=True) as (execute, lock):
        row = execute("SELECT payload FROM esathi_audit_results WHERE lookup=? AND expires_at>?" + lock,
                      (key, now())).fetchone()
        if not row:
            raise HTTPException(400, _EXPIRED)
        session = _open(cipher, row[0])
        yield session
        if session["expires_at"] <= now():
            raise HTTPException(400, _EXPIRED)
        execute("UPDATE esathi_audit_results SET payload=? WHERE lookup=?", (_seal(cipher, session), key))
