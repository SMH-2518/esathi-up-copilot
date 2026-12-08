"""Opt-in text conversations, scoped to a verified member and a private recovery code."""

from contextlib import closing, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
from threading import Lock
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response
from cryptography.fernet import Fernet
from pydantic import BaseModel, Field

from src.family_id import get_family_record
from src.chat_titles import summarize_chat
from src.sandbox_auth import grant_for, set_cookie

router = APIRouter(prefix="/api/copilot")
LIMIT = 50
_schema_lock = Lock()
_initialized = set()
_schema = "CREATE TABLE IF NOT EXISTS esathi_chats (chat_key TEXT PRIMARY KEY, exchanges TEXT NOT NULL)"
LIBRARY_COOKIE = "esathi_chat_library"


class Exchange(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    answer: str = Field(min_length=1, max_length=4000)


class HistoryRequest(BaseModel):
    target_lang: Literal["en", "hi", "bho", "awa", "ur"] = "en"
    family_id: str = Field(max_length=80)
    member_id: str = Field(max_length=80)
    action: Literal["load", "save", "resume", "delete", "open", "new"] = "load"
    chat_id: str | None = Field(default=None, max_length=64)
    code: str = Field(default="", max_length=80)
    exchanges: list[Exchange] = Field(default_factory=list, max_length=LIMIT)


def cookie_name(fid, mid):
    return "esathi_chat_" + sha256(f"{fid}/{mid}".encode()).hexdigest()[:24]


def chat_key(fid, mid, code):
    return sha256(f"{fid}/{mid}/{code}".encode()).hexdigest()


@contextmanager
def database(write=False):
    url = os.getenv("DATABASE_URL", "").strip()
    try:
        if url:
            import psycopg
            conn = psycopg.connect(url, connect_timeout=4)
            target = sha256(url.encode()).digest()
        else:
            if os.getenv("RENDER", "").lower() == "true" or os.getenv("ESATHI_ENV") == "production":
                raise HTTPException(503, "Saved chats need a configured PostgreSQL database.")
            target = Path(os.getenv("CHAT_SQLITE_PATH") or Path(__file__).resolve().parents[1] / ".chat-data" / "history.sqlite3")
            target.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(target, timeout=4)
        with closing(conn):
            with _schema_lock:
                if target not in _initialized:
                    if url:
                        conn.execute("SELECT pg_advisory_xact_lock(703946115)")
                    conn.execute(_schema)
                    if url:
                        conn.execute("ALTER TABLE esathi_chats ADD COLUMN IF NOT EXISTS summary_title TEXT")
                    elif "summary_title" not in {row[1] for row in conn.execute("PRAGMA table_info(esathi_chats)")}:
                        conn.execute("ALTER TABLE esathi_chats ADD COLUMN summary_title TEXT")
                    conn.execute("""CREATE TABLE IF NOT EXISTS esathi_chat_links (
                        owner TEXT NOT NULL, chat_key TEXT NOT NULL, sealed_code TEXT NOT NULL,
                        title TEXT NOT NULL, updated BIGINT NOT NULL, PRIMARY KEY (owner, chat_key))""")
                    conn.execute("CREATE INDEX IF NOT EXISTS esathi_links_chat ON esathi_chat_links(chat_key)")
                    conn.commit()
                    _initialized.add(target)
            if write and not url:
                conn.execute("BEGIN IMMEDIATE")
            def execute(sql, parameters):
                return conn.execute(sql.replace("?", "%s") if url else sql, parameters)
            yield execute, (" FOR UPDATE" if write and url else "")
            conn.commit()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Saved chat history is temporarily unavailable.") from None


def read_chat(key):
    with database() as (execute, _):
        row = execute("SELECT exchanges FROM esathi_chats WHERE chat_key=?", (key,)).fetchone()
    return json.loads(row[0]) if row else None


def append_exchange(key, question, answer, turn_id, lang="en"):
    with database(write=True) as (execute, lock):
        row = execute("SELECT exchanges,summary_title FROM esathi_chats WHERE chat_key=?" + lock, (key,)).fetchone()
        if not row:
            return None
        entries = json.loads(row[0])
        if turn_id and any(e.get("id") == turn_id for e in entries):
            return row[1] or summarize_chat(entries)
        entries.append({"question": question[:1000], "answer": answer[:4000], "id": turn_id, "lang": lang})
        entries = entries[-LIMIT:]
        title = summarize_chat(entries)
        execute("UPDATE esathi_chats SET exchanges=?,summary_title=? WHERE chat_key=?", (json.dumps(entries, ensure_ascii=False), title, key))
        execute("UPDATE esathi_chat_links SET updated=? WHERE chat_key=?", (time.time_ns(), key))
    return title


@router.post("/history")
def history(req: HistoryRequest, request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    fid, mid = req.family_id, req.member_id
    if not grant_for(request, "family_otp", fid):
        raise HTTPException(403, "Verify your household to open saved chats.")
    family = get_family_record(fid)
    if not family or not any(m["member_id"] == mid for m in family["members"]):
        raise HTTPException(404, "Unknown household member.")
    cookie = cookie_name(fid, mid)
    device = request.cookies.get(LIBRARY_COOKIE, "")
    known_device = bool(re.fullmatch(r"[A-Za-z0-9_-]{43}", device))
    if not known_device:
        device = secrets.token_urlsafe(32)
    owner = chat_key(fid, mid, device)
    cipher = Fernet((device + "=").encode())
    ttl = 90 * 24 * 3600
    set_cookie(response, request, LIBRARY_COOKIE, device, ttl, "/api")
    code = req.code.strip() if req.action == "resume" else request.cookies.get(cookie)
    if req.action == "save" and req.chat_id == "":
        code = None
    if req.action == "load" and not known_device and not code:
        return {"saved": False, "exchanges": [], "chats": []}
    with database(write=True) as (execute, _):
        if req.action == "open" or (req.action == "delete" and req.chat_id):
            link = execute("SELECT sealed_code FROM esathi_chat_links WHERE owner=? AND chat_key=?",
                           (owner, req.chat_id)).fetchone()
            if not link:
                raise HTTPException(404, "This chat is unavailable for this member on this device.")
            code = cipher.decrypt(link[0].encode()).decode()
        if req.action == "new" or (req.action == "save" and not code):
            code = secrets.token_urlsafe(24)
            key = chat_key(fid, mid, code)
            entries = [item.model_dump() for item in req.exchanges] if req.action == "save" else []
            title = summarize_chat([dict(e, lang=req.target_lang) for e in entries])
            execute("INSERT INTO esathi_chats(chat_key,exchanges,summary_title) VALUES (?,?,?)",
                    (key, json.dumps(entries, ensure_ascii=False), title))
        else:
            key = chat_key(fid, mid, code) if code else ""
            row = execute("SELECT exchanges FROM esathi_chats WHERE chat_key=?", (key,)).fetchone()
            entries = json.loads(row[0]) if row else None
            if entries is None and req.action in ("resume", "open"):
                raise HTTPException(404, "That chat does not match this member.")
            if req.action == "delete":
                execute("DELETE FROM esathi_chat_links WHERE chat_key=?", (key,))
                execute("DELETE FROM esathi_chats WHERE chat_key=?", (key,))
                entries = None
        if entries is not None:
            execute("""INSERT INTO esathi_chat_links(owner,chat_key,sealed_code,title,updated)
                       VALUES (?,?,?,?,?) ON CONFLICT (owner,chat_key) DO NOTHING""",
                    (owner, key, cipher.encrypt(code.encode()).decode(), "", time.time_ns()))
        # Upgrade titles from the older first-question format once per chat.
        legacy = execute("""SELECT c.chat_key,c.exchanges FROM esathi_chat_links l
                            JOIN esathi_chats c ON c.chat_key=l.chat_key
                            WHERE l.owner=? AND c.summary_title IS NULL""", (owner,))
        for legacy_key, raw in legacy:
            execute("UPDATE esathi_chats SET summary_title=? WHERE chat_key=? AND summary_title IS NULL",
                    (summarize_chat(json.loads(raw)), legacy_key))
        chats = [{"id": row[0], "title": row[1]} for row in execute(
            """SELECT c.chat_key,c.summary_title FROM esathi_chat_links l JOIN esathi_chats c ON l.chat_key=c.chat_key
               WHERE l.owner=? ORDER BY l.updated DESC,c.chat_key""",
            (owner,)).fetchall()]
    if entries is None:
        response.delete_cookie(cookie, path="/api")
        return {"saved": False, "exchanges": [], "chats": chats}
    set_cookie(response, request, cookie, code, ttl, "/api")
    return {"saved": True, "code": code, "chat_id": key, "exchanges": entries, "chats": chats}
