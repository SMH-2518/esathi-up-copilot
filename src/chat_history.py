"""Opt-in text conversations, scoped to a verified member and a private recovery code."""

import base64
from hashlib import sha256
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import time
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Request, Response
from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel, Field

from src.database import transaction
from src.verify_token import _get_verify_secret
from src.family_id import get_family_record
from src.chat_titles import summarize_chat
from src.sandbox_auth import grant_for, set_cookie

router = APIRouter(prefix="/api/copilot")
LIMIT = 50
_schema = "CREATE TABLE IF NOT EXISTS esathi_chats (chat_key TEXT PRIMARY KEY, exchanges TEXT NOT NULL)"
LIBRARY_COOKIE = "esathi_chat_library"


ChatLanguage = Literal["en", "hi", "bho", "awa", "ur"]


def reply_signature(text):
    # Separate this purpose from QR links and OTP grants. The production secret
    # survives worker restarts. Only sign model output or verified stored output.
    return hmac.digest(_get_verify_secret().encode(), b"chat-reply-v1\0" + text.encode(), "sha256").hex()


class Exchange(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    answer: str = Field(min_length=1, max_length=4000)
    lang: ChatLanguage | None = None
    translations: dict[ChatLanguage, Annotated[str, Field(max_length=4000)]] | None = None
    model_opening: str | None = Field(None, min_length=1, max_length=900)
    translation_signature: str | None = Field(None, pattern=r"^[0-9a-f]{64}$")
    translated_bullets: dict[ChatLanguage, Annotated[list[Annotated[str, Field(max_length=350)]], Field(max_length=24)]] | None = None

    def for_storage(self):
        entry = self.model_dump(exclude_none=True, exclude={"translation_signature"})
        if self.model_opening and not (
            self.answer.startswith(self.model_opening)
            and hmac.compare_digest(self.translation_signature or "", reply_signature(self.model_opening))
        ):
            raise HTTPException(400, "Invalid model response.")
        return entry


class HistoryRequest(BaseModel):
    target_lang: ChatLanguage = "en"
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


def _initialize(conn, postgres):
    conn.execute(_schema)
    if postgres:
        conn.execute("ALTER TABLE esathi_chats ADD COLUMN IF NOT EXISTS summary_title TEXT")
    elif "summary_title" not in {row[1] for row in conn.execute("PRAGMA table_info(esathi_chats)")}:
        conn.execute("ALTER TABLE esathi_chats ADD COLUMN summary_title TEXT")
    conn.execute("""CREATE TABLE IF NOT EXISTS esathi_chat_links (
        owner TEXT NOT NULL, chat_key TEXT NOT NULL, sealed_code TEXT NOT NULL,
        title TEXT NOT NULL, updated BIGINT NOT NULL, PRIMARY KEY (owner, chat_key))""")
    conn.execute("CREATE INDEX IF NOT EXISTS esathi_links_chat ON esathi_chat_links(chat_key)")


def database(write=False):
    if not os.getenv("DATABASE_URL", "").strip() and (
        os.getenv("RENDER", "").lower() == "true" or os.getenv("ESATHI_ENV") == "production"
    ):
        raise HTTPException(503, "Saved chats need a configured PostgreSQL database.")
    path = os.getenv("CHAT_SQLITE_PATH") or Path(__file__).resolve().parents[1] / ".chat-data" / "history.sqlite3"
    return transaction(path, _initialize, "Saved chat history is temporarily unavailable.", write=write)


def _vault(code, key, field):
    # Recovery codes have 192 random bits. A database dump contains only the
    # lookup hash and a copy of the code sealed with the browser's device key.
    material = hmac.digest(code.encode(), f"esathi-v1/{key}/{field}".encode(), "sha256")
    return Fernet(base64.urlsafe_b64encode(material))


def _seal(code, key, field, value):
    payload = json.dumps(value, ensure_ascii=False).encode()
    return "enc1:" + _vault(code, key, field).encrypt(payload).decode()


def _open(code, key, field, raw):
    if not raw.startswith("enc1:"):
        return json.loads(raw) if field == "exchanges" else raw
    try:
        return json.loads(_vault(code, key, field).decrypt(raw[5:].encode()))
    except (InvalidToken, ValueError, UnicodeError):
        raise HTTPException(409, "Unable to verify the saved conversation.") from None


def _protected(code, key, entries, title):
    return _seal(code, key, "exchanges", entries), _seal(code, key, "title", title)


def read_chat(key, code):
    with database() as (execute, _):
        row = execute("SELECT exchanges FROM esathi_chats WHERE chat_key=?", (key,)).fetchone()
    return _open(code, key, "exchanges", row[0]) if row else None


def append_exchange(key, question, answer, turn_id, lang="en", translations=None, *, code, model_opening=None, translated_bullets=None):
    with database(write=True) as (execute, lock):
        row = execute("SELECT exchanges,summary_title FROM esathi_chats WHERE chat_key=?" + lock, (key,)).fetchone()
        if not row:
            return None
        entries = _open(code, key, "exchanges", row[0])
        if turn_id and any(e.get("id") == turn_id for e in entries):
            return _open(code, key, "title", row[1]) if row[1] else summarize_chat(entries)
        entries.append({"question": question[:1000], "answer": answer[:4000], "id": turn_id, "lang": lang})
        if model_opening:
            entries[-1]["model_opening"] = model_opening
            if translated_bullets:
                entries[-1]["translated_bullets"] = translated_bullets
        if translations:
            entries[-1]["translations"] = {code: view["reply"][:4000] for code, view in translations.items() if code != lang}
        entries = entries[-LIMIT:]
        title = summarize_chat(entries)
        execute("UPDATE esathi_chats SET exchanges=?,summary_title=? WHERE chat_key=?", (*_protected(code, key, entries, title), key))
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
    with database(write=True) as (execute, lock):
        if req.action == "open" or (req.action == "delete" and req.chat_id):
            link = execute("SELECT sealed_code FROM esathi_chat_links WHERE owner=? AND chat_key=?",
                           (owner, req.chat_id)).fetchone()
            if not link:
                raise HTTPException(404, "This chat is unavailable for this member on this device.")
            code = cipher.decrypt(link[0].encode()).decode()
        if req.action == "new" or (req.action == "save" and not code):
            code = secrets.token_urlsafe(24)
            key = chat_key(fid, mid, code)
            entries = [item.for_storage() for item in req.exchanges] if req.action == "save" else []
            title = summarize_chat([dict(e, lang=req.target_lang) for e in entries])
            execute("INSERT INTO esathi_chats(chat_key,exchanges,summary_title) VALUES (?,?,?)",
                    (key, *_protected(code, key, entries, title)))
        else:
            key = chat_key(fid, mid, code) if code else ""
            row = execute("SELECT exchanges FROM esathi_chats WHERE chat_key=?" + lock, (key,)).fetchone()
            entries = _open(code, key, "exchanges", row[0]) if row else None
            if entries is not None and req.action != "delete" and not row[0].startswith("enc1:"):
                # Migrate a legacy conversation only when its owner opens it.
                execute("UPDATE esathi_chats SET exchanges=?,summary_title=? WHERE chat_key=?",
                        (*_protected(code, key, entries, summarize_chat(entries)), key))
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
        chats = []
        for chat_id, title, sealed in execute(
            """SELECT c.chat_key,c.summary_title,l.sealed_code FROM esathi_chat_links l
               JOIN esathi_chats c ON l.chat_key=c.chat_key
               WHERE l.owner=? ORDER BY l.updated DESC,c.chat_key""", (owner,)).fetchall():
            if title and title.startswith("enc1:"):
                chat_code = cipher.decrypt(sealed.encode()).decode()
                title = _open(chat_code, chat_id, "title", title)
            chats.append({"id": chat_id, "title": title or summarize_chat([])})
    if entries is None:
        response.delete_cookie(cookie, path="/api")
        return {"saved": False, "exchanges": [], "chats": chats}
    for entry in entries:
        # Older saves have no trusted provenance. Never sign arbitrary transcript text.
        if entry.get("model_opening"):
            entry["translation_signature"] = reply_signature(entry["model_opening"])
    set_cookie(response, request, cookie, code, ttl, "/api")
    return {"saved": True, "code": code, "chat_id": key, "exchanges": entries, "chats": chats}
