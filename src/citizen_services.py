"""Citizen document storage and reviewed sandbox submissions."""
import base64
from hashlib import sha256
import io
import os
from pathlib import Path
import re
import secrets
import time

from cryptography.fernet import Fernet
from fastapi import APIRouter, HTTPException, Request, Response
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field, StrictBool
from starlette.concurrency import run_in_threadpool

from src import audit_store
from src.database import transaction
from src.family_id import get_family_record
from src.pdf_generator import HUMAN_FIELD_LABELS, _flatten_extracted_fields
from src.rule_engine import load_schemes_config
from src.sandbox_auth import grant_for

router = APIRouter(prefix="/api")
WEEK = 7 * 86400
MAX_BYTES = 2 * 1024 * 1024
PRIVATE = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


def _schema(conn, postgres):
    conn.execute("""CREATE TABLE IF NOT EXISTS esathi_saved_documents (
        household TEXT NOT NULL, folder TEXT NOT NULL, member TEXT NOT NULL, slot TEXT NOT NULL,
        expires BIGINT NOT NULL, payload BYTEA NOT NULL, PRIMARY KEY (folder, member, slot))""")
    conn.execute("CREATE INDEX IF NOT EXISTS esathi_saved_expiry ON esathi_saved_documents(expires)")


def _db(write=False):
    if not os.getenv("DATABASE_URL", "").strip() and (os.getenv("RENDER") == "true" or os.getenv("ESATHI_ENV") == "production"):
        raise HTTPException(503, "Configure PostgreSQL to save documents on this deployment.")
    path = os.getenv("DOCUMENT_SQLITE_PATH") or os.getenv("AUDIT_SQLITE_PATH") or Path(__file__).resolve().parents[1] / ".chat-data" / "audits.sqlite3"
    return transaction(path, _schema, "Saved documents are temporarily unavailable.", write=write)


def purge_expired_documents():
    if not os.getenv("DATABASE_URL", "").strip() and (os.getenv("RENDER") == "true" or os.getenv("ESATHI_ENV") == "production"):
        return
    with _db(True) as (sql, _):
        sql("DELETE FROM esathi_saved_documents WHERE expires<=?", (int(time.time()),))


def _folder(request, family, member, slot=None):
    if not grant_for(request, "family_otp", family):
        raise HTTPException(403, "Verify this Family ID first.")
    if not any(m["member_id"] == member for m in (get_family_record(family) or {}).get("members", [])):
        raise HTTPException(403, "Select a member of this household.")
    if slot is not None and not any(s["slot_id"] == slot for scheme in load_schemes_config() for s in scheme["document_slots"]):
        raise HTTPException(400, "Unknown document type.")
    code = request.headers.get("X-Document-Key", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", code):
        raise HTTPException(400, "Enter the private folder code.")
    secret = (family + "/" + code).encode()
    return sha256(b"folder/" + secret).hexdigest(), Fernet(base64.urlsafe_b64encode(sha256(b"files/" + secret).digest()))


@router.get("/documents/{family}/{member}")
def list_documents(family: str, member: str, request: Request, response: Response):
    folder, _ = _folder(request, family, member)
    response.headers.update(PRIVATE)
    with _db() as (sql, _):
        return [{"slot": row[0], "expires": row[1]} for row in sql(
            "SELECT slot,expires FROM esathi_saved_documents WHERE folder=? AND member=? AND expires>? ORDER BY slot",
            (folder, member, int(time.time())))]


def _store_image(raw, family, member, slot, folder, cipher):
    try:
        with Image.open(io.BytesIO(raw)) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"} or image.width * image.height > 12_000_000:
                raise ValueError
            image = ImageOps.exif_transpose(image).convert("RGB")
            image.thumbnail((2400, 2400))
            out = io.BytesIO()
            image.save(out, format="JPEG", quality=87)
    except (ValueError, OSError, UnidentifiedImageError, Image.DecompressionBombError):
        raise HTTPException(422, "Choose a readable JPG, PNG or WebP photo under 12 megapixels.") from None
    if out.tell() > MAX_BYTES:
        raise HTTPException(413, "Choose a smaller photo.")
    now = int(time.time())
    household = sha256(family.encode()).hexdigest()
    with _db(True) as (sql, lock):
        if lock:
            sql("SELECT pg_advisory_xact_lock(?)", (int(household[:15], 16),))
        sql("DELETE FROM esathi_saved_documents WHERE expires<=?", (now,))
        exists = sql("SELECT 1 FROM esathi_saved_documents WHERE folder=? AND member=? AND slot=?", (folder, member, slot)).fetchone()
        if not exists and sql("SELECT count(*) FROM esathi_saved_documents WHERE household=?", (household,)).fetchone()[0] >= 40:
            raise HTTPException(409, "The household storage limit is 40 photos. Remove a saved photo first.")
        sql("""INSERT INTO esathi_saved_documents(household,folder,member,slot,expires,payload) VALUES(?,?,?,?,?,?)
            ON CONFLICT(folder,member,slot) DO UPDATE SET expires=excluded.expires,payload=excluded.payload""",
            (household, folder, member, slot, now + WEEK, cipher.encrypt(out.getvalue())))
    return {"slot": slot, "expires": now + WEEK}


@router.put("/documents/{family}/{member}/{slot}")
async def save_document(family: str, member: str, slot: str, request: Request, response: Response):
    folder, cipher = _folder(request, family, member, slot)
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Choose a photo smaller than 2 MB.")
        raw.extend(chunk)
    response.headers.update(PRIVATE)
    return await run_in_threadpool(_store_image, raw, family, member, slot, folder, cipher)


@router.api_route("/documents/{family}/{member}/{slot}", methods=["GET", "DELETE"])
def read_document(family: str, member: str, slot: str, request: Request):
    folder, cipher = _folder(request, family, member, slot)
    args = (folder, member, slot)
    with _db(request.method == "DELETE") as (sql, _):
        if request.method == "DELETE":
            sql("DELETE FROM esathi_saved_documents WHERE folder=? AND member=? AND slot=?", args)
            return Response(status_code=204, headers=PRIVATE)
        row = sql("SELECT payload FROM esathi_saved_documents WHERE folder=? AND member=? AND slot=? AND expires>?",
                  (*args, int(time.time()))).fetchone()
    if not row:
        raise HTTPException(404, "This photo is unavailable or has expired.")
    return Response(cipher.decrypt(bytes(row[0])), media_type="image/jpeg", headers=PRIVATE)


def _filing_scheme(session, request):
    if session["audit_result"].overall_status != "APPLICATION_READY":
        raise HTTPException(409, "Correct the documents before filing.")
    if session.get("member_id") and not grant_for(request, "family_otp", session["family_id"]):
        raise HTTPException(403, "Verify this household again to open its form.")
    scheme = next((s for s in load_schemes_config() if s["scheme_id"] == session.get("scheme_id")), None)
    if not scheme:
        raise HTTPException(409, "Select a scheme and run its audit first.")
    return scheme


def _sections(scheme, session):
    values = _flatten_extracted_fields(session["applicant_data"], session["audit_result"], session.get("extracted_slots"))
    values["family_id"] = session["family_id"]
    extra = session.get("sandbox_fields", {})
    sections = []
    for section in scheme["form_sections"]:
        fields = []
        for key in section["fields"]:
            value = values.get(key)
            missing = value is None or value == "" or str(value).lower() in {"n/a", "unknown", "not verified / missing", "unspecified"}
            editable = missing and not re.search(r"aadhaar|account|password|otp|mobile|phone", key, re.I)
            fields.append({"key": key, "label": HUMAN_FIELD_LABELS.get(key, key.replace("_", " ").title()),
                           "value": extra.get(key, "" if missing else value), "editable": editable})
        sections.append({"title": section["section"], "fields": fields})
    return sections


@router.get("/filing/{audit_id}")
def filing_form(audit_id: str, request: Request, response: Response):
    session = audit_store.get(audit_id)
    scheme = _filing_scheme(session, request)
    response.headers.update(PRIVATE)
    return {"scheme_id": scheme["scheme_id"], "scheme": scheme["scheme_name"], "department": scheme["department"], "sections": _sections(scheme, session),
            "portal": scheme["direct_apply_url"] or scheme["official_portal_url"], "reference": session.get("sandbox_reference"),
            "family": session["family_id"], "name": session["applicant_data"].get("full_name")}


class FilingConfirmation(BaseModel):
    confirmed: StrictBool
    fields: dict[str, str] = Field(default_factory=dict, max_length=60)


@router.post("/filing/{audit_id}")
def submit_sandbox(audit_id: str, body: FilingConfirmation, request: Request, response: Response):
    if not body.confirmed:
        raise HTTPException(400, "Review the form and confirm the sandbox submission.")
    with audit_store.edit(audit_id) as session:
        scheme = _filing_scheme(session, request)
        if not session.get("sandbox_reference"):
            allowed = {f["key"] for sec in _sections(scheme, session) for f in sec["fields"] if f["editable"]}
            if not body.fields.keys() <= allowed or any(len(v) > 120 for v in body.fields.values()):
                raise HTTPException(422, "Only missing practice fields can be entered, up to 120 characters each.")
            session["sandbox_fields"] = body.fields
            session["sandbox_reference"] = "DEMO-" + secrets.token_hex(6).upper()
        response.headers.update(PRIVATE)
        return {"status": "sandbox_submitted", "reference": session["sandbox_reference"]}
