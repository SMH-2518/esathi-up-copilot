"""Opt-in text conversations, scoped to a verified member and a private recovery code."""

from contextlib import closing, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import sqlite3
from threading import Lock
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from src.family_id import get_family_record
from src.sandbox_auth import grant_for, set_cookie

router = APIRouter(prefix="/api/copilot")
LIMIT = 50
_schema_lock = Lock()
_initialized = set()
_schema = "CREATE TABLE IF NOT EXISTS esathi_chats (chat_key TEXT PRIMARY KEY, exchanges TEXT NOT NULL)"


class Exchange(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    answer: str = Field(min_length=1, max_length=4000)


class HistoryRequest(BaseModel):
    family_id: str = Field(max_length=80)
    member_id: str = Field(max_length=80)
    action: Literal["load", "save", "resume", "delete"] = "load"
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


def append_exchange(key, question, answer, turn_id):
    with database(write=True) as (execute, lock):
        row = execute("SELECT exchanges FROM esathi_chats WHERE chat_key=?" + lock, (key,)).fetchone()
        if not row:
            return False
        entries = json.loads(row[0])
        if turn_id and any(e.get("id") == turn_id for e in entries):
            return True
        entries.append({"question": question[:1000], "answer": answer[:4000], "id": turn_id})
        execute("UPDATE esathi_chats SET exchanges=? WHERE chat_key=?", (json.dumps(entries[-LIMIT:], ensure_ascii=False), key))
    return True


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
    code = req.code.strip() if req.action == "resume" else request.cookies.get(cookie)
    if req.action == "save" and not code:
        code = secrets.token_urlsafe(24)
        entries = [item.model_dump() for item in req.exchanges]
        with database(write=True) as (execute, _):
            execute("INSERT INTO esathi_chats(chat_key,exchanges) VALUES (?,?)",
                    (chat_key(fid, mid, code), json.dumps(entries, ensure_ascii=False)))
    else:
        entries = read_chat(chat_key(fid, mid, code)) if code else None
        if req.action == "resume" and entries is None:
            raise HTTPException(404, "That recovery code does not match this member.")
        if req.action == "delete" and code:
            with database(write=True) as (execute, _):
                execute("DELETE FROM esathi_chats WHERE chat_key=?", (chat_key(fid, mid, code),))
            entries = None
        if entries is None:
            response.delete_cookie(cookie, path="/api")
            return {"saved": False, "exchanges": []}
    set_cookie(response, request, cookie, code, 60 * 60 * 24 * 90, "/api")
    return {"saved": True, "code": code, "exchanges": entries}
