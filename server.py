"""e-Sathi Zero-Rejection Co-Pilot - Uttar Pradesh Citizen Services API Server.

FastAPI application providing:
1. Static serving of GIGW 3.0 UP Portal (frontend/index.html, styles.css, app.js).
2. UP Family ID (Ek Parivar, Ek Pehchan) lookup & proactive entitlement surfacing.
3. Local in-memory pre-processing (blur, privacy mask, deskew, <=100KB) + Tesseract-OCR (eng+hin).
4. Concurrent Hybrid OCR extraction (Gemini Vision -> Groq Failover -> Local Tesseract Regex)
   and deterministic symbolic audit (rules/up_schemes.json).
5. Pure Gemini + Groq failover translation and Edge-TTS speech synthesis + Multi-turn Sathi.
6. Encrypted, expiring audit results powering simulated e-District filing and dynamic PDFs.
"""

from __future__ import annotations

import asyncio
import base64
from contextlib import asynccontextmanager, suppress
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
import gc
import html as html_lib
import hmac
import io
import json
import os
from pathlib import Path
import re
import shutil
import time
from typing import Any, Dict, List, Optional, Tuple
import logging
import secrets
import subprocess

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.encoders import jsonable_encoder
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field

from src.extractor import (
    GEMINI_VISION_MODELS,
    GROQ_VISION_MODELS,
    DocumentExtractor,
    IdentityDocData,
    IncomeCertData,
    _prepare_vision_jpeg,
)
from src.family_id import (
    REGISTRY_LABEL,
    list_demo_families,
    list_sandbox_samples,
    operator_family_id,
    proactive_family_audit,
    simulate_citizen_eligibility,
)
from src.guided_copilot import guided_upload_evidence, make_copilot_router
from src.languages import LANGUAGES_REGISTRY, is_rtl_language
from src.local_ocr import extract_raw_text_local
from src.pdf_generator import (
    _flatten_extracted_fields,
    generate_edistrict_receipt_pdf,
    generate_scheme_application_pdf,
)
from src.portal_pack import build_portal_pack_zip
from src.preprocessor import (
    analyze_regional_blur,
    compress_for_portal,
    detect_blur,
    enhance_and_deskew_scan,
    mask_id_card_privacy,
    redact_pii_before_ocr,
)
from src.rule_engine import audit_citizen_application, load_schemes_config
from src.verify_token import MissingSigningSecret, verify_secret_configured, verify_signature
from src.sandbox_auth import grant_for, router as sandbox_auth_router
from src.copilot_turns import KIN_PATTERN, LANGS, Turn, turn_reply
from src import audit_store, chat_history, citizen_services, guide_audio
from src.audit_store import get as _get_valid_audit_session, save as _save_audit_session
from src.copilot_turns import PreviousTurn
from src.vernacular_client import CopilotContext, VernacularClient, suggested_action

load_dotenv()

ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / "frontend"
DEMO_ASSETS_DIR = ROOT / "demo_assets"

_AUDIT_SEMAPHORE = asyncio.Semaphore(1)

async def _clean_expired_audits(stopping):
    while not stopping.is_set():
        try:
            await asyncio.to_thread(audit_store.purge_expired)
            await asyncio.to_thread(citizen_services.purge_expired_documents)
        except HTTPException as exc:
            logging.getLogger(__name__).warning("Audit expiry cleanup unavailable (%s)", exc.status_code)
        with suppress(asyncio.TimeoutError):
            await asyncio.wait_for(stopping.wait(), timeout=60)


@asynccontextmanager
async def _lifespan(app):
    stopping = asyncio.Event()
    cleanup = asyncio.create_task(_clean_expired_audits(stopping))
    try:
        yield
    finally:
        stopping.set()
        await cleanup


app = FastAPI(
    title="e-Sathi Zero-Rejection Co-Pilot | UP Family ID Portal",
    description="Government of Uttar Pradesh Document-First Citizen Services Assistant",
    version="3.0.0",
    lifespan=_lifespan,
)

_raw_origins = os.getenv("ALLOWED_ORIGINS", "").strip()
_allowed_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()] if _raw_origins else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=(_allowed_origins != ["*"]),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global stateless clients & bounded concurrency for 512MB RAM safety
OCR_CONCURRENCY_LIMIT = 3
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GROQ_KEY = os.getenv("GROQ_API_KEY", "").strip()
vernacular = VernacularClient(gemini_api_key=GEMINI_KEY, groq_api_key=GROQ_KEY)
extractor = DocumentExtractor(api_key=GEMINI_KEY, groq_api_key=GROQ_KEY)
_OCR_EXECUTOR = ThreadPoolExecutor(max_workers=OCR_CONCURRENCY_LIMIT)

FRONTEND_DIR.mkdir(parents=True, exist_ok=True)
if (FRONTEND_DIR / "specimens").exists():
    app.mount("/specimens", StaticFiles(directory=str(FRONTEND_DIR / "specimens")), name="specimens")
if (FRONTEND_DIR / "styles.css").exists() or (FRONTEND_DIR / "app.js").exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


app.include_router(make_copilot_router())
app.include_router(sandbox_auth_router)
app.include_router(chat_history.router)
app.include_router(citizen_services.router)


@app.middleware("http")
async def privacy_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    if request.url.path.startswith(("/api/filing/", "/api/documents/", "/api/auth/")):
        response.headers["Cache-Control"] = "private, no-store"
    return response


def citizen_chat_source(provider):
    return "Local catalog fallback" if provider == "Local catalog fallback" else "e-Sathi"


def public_turn(reply):
    if "chat_provider" in reply:
        reply["chat_provider"] = citizen_chat_source(reply["chat_provider"])
    return reply


class GuideAudioRequest(BaseModel):
    text: str = Field(min_length=1, max_length=200)
    lang: chat_history.ChatLanguage


@app.post("/api/copilot/guide-audio")
def guide_audio_chunk(req: GuideAudioRequest, request: Request):
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Use the portal voice guide.")
    if not req.text.strip() or "\x00" in req.text:
        raise HTTPException(400, "Invalid guide text.")
    try:
        wav = guide_audio.render_chunk(req.text, req.lang)
    except (OSError, subprocess.SubprocessError, ValueError):
        raise HTTPException(503, "Voice temporarily unavailable.") from None
    return Response(wav, media_type="audio/wav", headers={"Cache-Control": "no-store"})


class ReplyTranslation(BaseModel):
    text: str = Field(min_length=1, max_length=900)
    signature: str = Field(pattern=r"^[0-9a-f]{64}$")
    target_lang: str


@app.post("/api/copilot/translate-reply")
def translate_reply(req: ReplyTranslation, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if req.target_lang not in LANGS or not hmac.compare_digest(req.signature, chat_history.reply_signature(req.text)):
        raise HTTPException(400, "Invalid reply or language.")
    translated = vernacular.translate_reply(req.text, req.target_lang)
    if not translated:
        raise HTTPException(503, "Translation unavailable.")
    return {"text": translated}


@app.post("/api/copilot/message")
def copilot_message(req: Turn, request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    code = req.history_code if req.history_code is not None else request.cookies.get(chat_history.cookie_name(req.family_id, req.member_id))
    save_history = code and req.event == "turn" and req.message.strip() and grant_for(request, "family_otp", req.family_id)
    if save_history:
        key = chat_history.chat_key(req.family_id, req.member_id, code)
    if save_history and not req.history:
        try:
            entries = chat_history.read_chat(key, code) or []
            req.history = [PreviousTurn(role=role, content=entry[field][:240]) for entry in entries[-3:]
                           for role, field in (("user", "question"), ("assistant", "answer"))]
        except HTTPException:
            pass
    reply = turn_reply(req, request, vernacular)
    model_opening = reply.get("opening") if reply.get("prose") and not reply.get("translations") else None
    if model_opening:
        reply["translation_signature"] = chat_history.reply_signature(model_opening)
    if save_history and reply.get("member_id") == req.member_id and reply["action"] not in ("family_otp", "digilocker"):
        try:
            title = chat_history.append_exchange(
                key, req.message, reply["reply"], req.turn_id, req.target_lang, reply.get("translations"),
                code=code, model_opening=model_opening, translated_bullets=reply.get("translated_bullets"),
            )
            reply["history_saved"] = title is not None
            if title is not None:
                reply["chat_title"] = title
        except HTTPException:
            reply["history_saved"] = False
    return public_turn(reply)


@app.get("/consent-gateway.html")
async def consent_gateway():
    return FileResponse(FRONTEND_DIR / "consent-gateway.html", media_type="text/html",
                        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


# Pydantic Request Models
class ChatRequest(BaseModel):
    copilot_context: Optional[CopilotContext] = None
    query: str
    conversation_history: List[Dict[str, str]] = []
    audit_result: Optional[Dict[str, Any]] = None
    audit_id: Optional[str] = None
    household_data: Optional[Dict[str, Any]] = None
    scheme_id: Optional[str] = None
    selected_scheme: Optional[Dict[str, Any]] = None
    target_lang: str = "hi"


class FileApplicationRequest(BaseModel):
    audit_id: str
    scheme_name: Optional[str] = None
    target_lang: str = "hi"


class TranslateAuditRequest(BaseModel):
    checks: List[Dict[str, Any]]
    target_lang: str = "hi"


@app.post("/api/translate_audit")
async def translate_audit_checks(req: TranslateAuditRequest):
    """Batch-translate audited RuleChecks into a target language in one LLM call."""
    translated_checks, mt_provider = await asyncio.to_thread(
        vernacular.translate_checks_batch, req.checks, target_lang=req.target_lang
    )
    return {
        "checks": translated_checks,
        "target_lang": req.target_lang,
        "mt_provider": mt_provider,
    }


def _read_proc_mem_mb() -> Tuple[Optional[float], Optional[float]]:
    """Parse Linux /proc/self/status VmRSS & VmHWM in MB cleanly (returns None on non-Linux hosts)."""
    status_path = Path("/proc/self/status")
    if not status_path.exists():
        return None, None
    try:
        txt = status_path.read_text(encoding="utf-8", errors="ignore")
        rss_m = re.search(r"^VmRSS:\s+(\d+)\s+kB", txt, re.MULTILINE)
        hwm_m = re.search(r"^VmHWM:\s+(\d+)\s+kB", txt, re.MULTILINE)
        rss = round(int(rss_m.group(1)) / 1024.0, 2) if rss_m else None
        hwm = round(int(hwm_m.group(1)) / 1024.0, 2) if hwm_m else None
        return rss, hwm
    except Exception:
        return None, None


@app.exception_handler(MissingSigningSecret)
async def signing_unavailable(request: Request, exc: MissingSigningSecret):
    return JSONResponse({"detail": str(exc)}, status_code=503, headers={"Cache-Control": "no-store"})


@app.get("/health")
async def health_check():
    """Health check & non-sensitive runtime diagnostics for cloud deployment probes."""
    rss_mb, hwm_mb = _read_proc_mem_mb()
    return {
        "status": "ok",
        "service": "esathi-up-copilot",
        "verify_secret_configured": verify_secret_configured(),
        "revision": os.getenv("RENDER_GIT_COMMIT", ""),
        "deploy_id": os.getenv("RENDER_DEPLOY_ID") or None,
        "ocr_primary_provider": extractor.primary_provider,
        "gemini_models": list(GEMINI_VISION_MODELS),
        "groq_vision_models": list(GROQ_VISION_MODELS),
        "tesseract_available": bool(shutil.which("tesseract")),
        "vm_rss_mb": rss_mb,
        "vm_hwm_mb": hwm_mb,
    }


@app.get("/verify", response_class=HTMLResponse)
async def verify_audit_badge(
    tracking_id: str = Query(""),
    scheme: str = Query(""),
    score: str = Query(""),
    status: str = Query(""),
    sig: str = Query(""),
):
    """Stateless HMAC-SHA256 verification badge for scanned PDF QR codes (Zero PII)."""
    is_valid = bool(
        tracking_id
        and status == "APPLICATION_READY"
        and verify_signature(tracking_id=tracking_id, scheme=scheme, score=score, status=status, sig=sig)
    )
    badge_bg = "#ECFDF5" if is_valid else "#FEF2F2"
    badge_border = "#15803D" if is_valid else "#B91C1C"
    badge_color = "#14532D" if is_valid else "#7F1D1D"
    title_txt = "Pre-Submission Audit Verified" if is_valid else "Verification Signature Invalid"
    subtitle_txt = (
        "This e-Sathi UP Pre-Submission Audit Receipt passed cryptographic integrity verification."
        if is_valid
        else "This verification link is missing or does not match a valid e-Sathi HMAC-SHA256 signature."
    )
    safe_tid = html_lib.escape(tracking_id or "-")
    safe_scheme = html_lib.escape(scheme or "-")
    safe_score = html_lib.escape(score or "-")
    safe_status = html_lib.escape(status or "UNVERIFIED")
    safe_sig = html_lib.escape(sig or "-")

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html_lib.escape(title_txt)} | e-Sathi UP</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background:#F8FAFC; color:#0F172A; margin:0; padding:24px; }}
    .bar {{ height:4px; background:linear-gradient(90deg,#FF9933 0 33.3%,#FFFFFF 33.3% 66.6%,#138808 66.6% 100%); margin:-24px -24px 24px -24px; }}
    .card {{ max-width:560px; margin:24px auto; background:#FFF; border:1px solid #CBD5E1; border-radius:12px; padding:24px; box-shadow:0 4px 16px rgba(15,23,42,0.06); }}
    .badge {{ background:{badge_bg}; border:2px solid {badge_border}; color:{badge_color}; border-radius:8px; padding:14px 16px; margin-bottom:18px; }}
    table {{ width:100%; border-collapse:collapse; font-size:13px; }}
    td {{ padding:8px 10px; border-bottom:1px solid #E2E8F0; }}
    td.lbl {{ color:#475569; font-weight:600; width:38%; }}
    .note {{ margin-top:16px; font-size:12px; color:#475569; }}
  </style>
</head>
<body>
  <div class="bar"></div>
  <div class="card">
    <div style="font-size:12px;font-weight:700;color:#1D0A69;text-transform:uppercase;margin-bottom:6px;">
      Government of Uttar Pradesh • e-Sathi Zero-Rejection Co-Pilot
    </div>
    <div class="badge">
      <div style="font-size:18px;font-weight:800;">{html_lib.escape(title_txt)}</div>
      <div style="font-size:13px;margin-top:4px;">{html_lib.escape(subtitle_txt)}</div>
    </div>
    <table>
      <tr><td class="lbl">Tracking Reference</td><td><code>{safe_tid}</code></td></tr>
      <tr><td class="lbl">Welfare Scheme</td><td>{safe_scheme}</td></tr>
      <tr><td class="lbl">Audit Status</td><td><b>{safe_status}</b></td></tr>
      <tr><td class="lbl">Readiness Score</td><td><b>{safe_score} / 100</b></td></tr>
      <tr><td class="lbl">HMAC-SHA256 Digest</td><td><code>{safe_sig}</code></td></tr>
      <tr><td class="lbl">QR Verification</td><td><b>Stateless signature check</b></td></tr>
    </table>
    <div class="note">
      <strong>Demo audit only. No application has been filed or approved by a department.</strong><br>
      Zero personal citizen names, Aadhaar digits, or documents are encoded in or stored by this verification endpoint.
    </div>
  </div>
</body>
</html>"""
    return HTMLResponse(content=html_doc, status_code=200)


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    """Serve the primary GIGW 3.0 citizen portal interface."""
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        return HTMLResponse("<h1>UP Family ID Portal frontend initializing...</h1>", status_code=200)
    return FileResponse(index_path, media_type="text/html")


@app.get("/styles.css")
async def serve_styles():
    """Serve primary stylesheet."""
    return FileResponse(FRONTEND_DIR / "styles.css", media_type="text/css")


@app.get("/filing/{scheme_id}", include_in_schema=False)
def filing_page(scheme_id: str):
    if not any(s["scheme_id"] == scheme_id for s in load_schemes_config()):
        raise HTTPException(404, "Unknown scheme.")
    return FileResponse(FRONTEND_DIR / "filing.html", headers={"Referrer-Policy": "no-referrer"})


@app.get("/app.js")
async def serve_app_js():
    """Serve primary client-side JavaScript application."""
    return FileResponse(FRONTEND_DIR / "app.js", media_type="application/javascript")


def _load_manifest_dict() -> Dict[str, Any]:
    """Load templates/forms/manifest.json schemes map cleanly."""
    manifest_path = ROOT / "templates" / "forms" / "manifest.json"
    if not manifest_path.exists():
        return {}
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8")).get("schemes", {})
    except Exception:
        return {}


@app.get("/api/schemes")
async def get_supported_schemes():
    """Return all 11 declarative UP welfare schemes merged with manifest form status."""
    schemes = load_schemes_config()
    manifest_map = _load_manifest_dict()
    merged = []
    for s in schemes:
        sid = s.get("scheme_id")
        m_entry = manifest_map.get(sid, {})
        item = dict(s)
        item["form_status"] = m_entry.get("status", "ONLINE_PORTAL_DIRECT")
        item["render_mode"] = m_entry.get("render_mode", "exact_order_replica")
        item["widget_count"] = m_entry.get("widget_count", 0)
        merged.append(item)
    return {"schemes": merged, "total": len(merged)}


@app.get("/api/schemes/{scheme_id}")
async def get_scheme_detail(scheme_id: str):
    """Return full declarative document matrix, form sections, and manifest metadata for one scheme."""
    schemes = load_schemes_config()
    manifest_map = _load_manifest_dict()
    s = next((x for x in schemes if x.get("scheme_id") == scheme_id), None)
    if not s:
        raise HTTPException(status_code=404, detail=f"Scheme '{scheme_id}' not found.")
    m_entry = manifest_map.get(scheme_id, {})
    return {
        **s,
        "form_status": m_entry.get("status", "ONLINE_PORTAL_DIRECT"),
        "render_mode": m_entry.get("render_mode", "exact_order_replica"),
        "widget_count": m_entry.get("widget_count", 0),
    }


class SimulateEligibilityRequest(BaseModel):
    """Input profile for zero-LLM What-If Policy Rule Simulator."""
    age: int = 20
    annual_income_inr: int = 42000
    caste_category: str = "OBC"
    residence_area: str = "Rural"
    gender: str = "Male"
    disability_pct: int = 0
    is_student: bool = True
    education_level: str = "B.A. 2nd Year"
    has_land_record: bool = False
    marital_status: str = "Single"
    income_cert_age_years: float = 1.0
    months_since_last_toolkit: Optional[int] = None
    seeking_enterprise_loan: bool = False
    trade: str = ""
    children_count: int = 2
    accident_days_ago: Optional[int] = None


@app.post("/api/simulate-eligibility")
async def simulate_eligibility_endpoint(req: SimulateEligibilityRequest):
    """Deterministic zero-LLM simulator across all 11 UP welfare schemes (< 5 ms)."""
    sim_out = simulate_citizen_eligibility(req.model_dump())
    return {
        "success": True,
        "zero_llm": True,
        **sim_out,
    }


@app.get("/api/languages")
async def get_supported_languages():
    """Return registered languages with pinned UP languages/dialects and RTL markers."""
    pinned_codes = ["en", "hi", "ur", "bho", "awa"]
    languages_list = []
    for code, lang in LANGUAGES_REGISTRY.items():
        languages_list.append({
            "code": code,
            "name_en": lang.name_en,
            "name_native": lang.native_name,
            "is_pinned": code in pinned_codes,
            "is_rtl": lang.is_rtl,
            "region_label": lang.region_label,
        })
    languages_list.sort(key=lambda x: (0 if x["is_pinned"] else 1, x["name_en"]))
    return {"languages": languages_list, "total": len(languages_list)}


@app.get("/api/family/samples")
async def get_sandbox_family_samples():
    """Return compact directory of all 20 sandbox households grouped into Groups 1-4."""
    return list_sandbox_samples()


@app.get("/api/family/{family_id}")
async def lookup_family_id(family_id: str):
    """Proactively audit all household members under UP Family ID against rules/up_schemes.json."""
    clean_id = family_id.strip()
    try:
        audit_data = proactive_family_audit(operator_family_id(clean_id))
        return {
            "success": True,
            "registry_label": REGISTRY_LABEL,
            "eligible_members_count": audit_data.get("eligible_members_count", 0),
            "matched_schemes_count": audit_data.get("matched_schemes_count", 0),
            "blocked_schemes_count": audit_data.get("blocked_schemes_count", 0),
            "total_benefit_unlocked_inr": audit_data.get("total_benefit_unlocked_inr", 0),
            "total_benefit_unlocked_formatted": audit_data.get("total_benefit_unlocked_formatted", "₹0"),
            "data": audit_data,
        }
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"Family ID '{clean_id}' not found. Please verify your UP Family ID or Ration Card number.",
        )


@app.get("/api/demo-families")
async def get_demo_families():
    """Return list of available demo Family ID households for 1-click citizen intake."""
    return {"registry_label": REGISTRY_LABEL, "families": list_demo_families()}


@app.get("/api/demo-docs/{doc_name}")
async def get_demo_doc(doc_name: str):
    """Serve synthetic demo document PNGs."""
    clean_name = doc_name.replace(".png", "")
    p = DEMO_ASSETS_DIR / f"{clean_name}.png"
    if not p.exists():
        raise HTTPException(status_code=404, detail=f"Demo document '{clean_name}.png' not found.")
    return FileResponse(p, media_type="image/png")


@app.post("/api/ocr/scan")
async def scan_document_local_ocr(file: UploadFile = File(...)):
    """Preprocess a scan in memory and read it with the local OCR engine."""
    raw_bytes = await file.read() if hasattr(file, "read") else b""
    if not raw_bytes or len(raw_bytes) < 50:
        raise HTTPException(status_code=400, detail="Missing or invalid image upload.")

    try:
        async with _AUDIT_SEMAPHORE:
            blur_score, is_blurry = await asyncio.to_thread(detect_blur, raw_bytes)
            deskewed_bytes, deskew_angle = await asyncio.to_thread(enhance_and_deskew_scan, raw_bytes)
            _, orig_kb, comp_kb, under_100kb = await asyncio.to_thread(compress_for_portal, deskewed_bytes, max_kb=100)
            ocr_res = await asyncio.to_thread(extract_raw_text_local, deskewed_bytes)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not process uploaded image: {exc}")

    return {
        "success": True,
        "raw_text": ocr_res["raw_text"],
        "char_count": ocr_res["char_count"],
        "engine": ocr_res["engine"],
        "available": ocr_res["available"],
        "telemetry": {
            "blur_score": round(blur_score, 1),
            "is_blurry": is_blurry,
            "deskew_angle": deskew_angle,
            "orig_size_kb": orig_kb,
            "compressed_size_kb": comp_kb,
            "under_100kb": under_100kb,
        },
    }


@app.post("/api/audit")
async def run_document_audit(request: Request):
    form = await request.form(max_files=20, max_fields=32)
    if "application/x-ndjson" not in request.headers.get("accept", ""):
        try:
            return await _document_audit(form, request)
        finally:
            await form.close()

    async def events():
        queue = asyncio.Queue()

        async def produce():
            try:
                result = await _document_audit(form, request, queue.put_nowait)
                queue.put_nowait({"result": jsonable_encoder(result)})
            except HTTPException as exc:
                queue.put_nowait({"error": exc.detail, "status": exc.status_code})
            except Exception:
                logging.getLogger(__name__).exception("Document audit failed")
                queue.put_nowait({"error": "The document check could not finish. Please try again.", "status": 500})
            finally:
                await form.close()
                queue.put_nowait(None)

        worker = asyncio.create_task(produce())
        try:
            while (item := await queue.get()) is not None:
                yield json.dumps(item, ensure_ascii=False) + "\n"
        finally:
            # Let already-running OCR finish under its memory semaphore on disconnect.
            await asyncio.shield(worker)

    return StreamingResponse(events(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


async def _document_audit(form, request, report=None):
    """Run dynamic scheme-driven hybrid OCR + deterministic symbolic audit + vernacular advisory.

    Accepts both `slot_<slot_id>` multipart uploads (from dynamic 11-scheme matrix) and legacy
    field names (`id_card`, `income_cert`, `handwritten_slip`, `supporting_doc`).
    """
    audit_t0 = time.perf_counter()

    def _form_str(key: str, default: str = "") -> str:
        val = form.get(key)
        if val is None or hasattr(val, "read"):
            return default
        s = str(val).strip()
        return default if s in ("None", "null", "") else s

    cat_str = _form_str("user_category", "OBC")
    area_str = _form_str("residence_area", "Rural")
    scheme_str = _form_str("scheme_id", "")
    raw_fam = _form_str("family_id", "")
    fam_str = raw_fam if (raw_fam and raw_fam != "DIRECT_MODE") else f"UP-DIR-{datetime.now().strftime('%Y%m%d%H%M')}"
    lang_str = _form_str("target_lang", "hi")
    as_of_date_str = _form_str("as_of_date_str", "")

    schemes_cfg = load_schemes_config()
    matched_cfg = next((s for s in schemes_cfg if s.get("scheme_id") == scheme_str), None) if scheme_str else None
    scheme_slots = (matched_cfg or {}).get("document_slots", [])
    slot_spec_by_id = {sl["slot_id"]: sl for sl in scheme_slots}

    # Keep multipart file handles while queued. Read each photo only when its scan starts.
    uploaded_files = {}
    uploaded_size = 0
    for field_name, field_val in form.multi_items():
        if not hasattr(field_val, "read"):
            continue
        size = field_val.size
        if size is None:
            raise HTTPException(400, "Could not read the photo size.")
        uploaded_size += size
        if size > 8 * 1024 * 1024 or uploaded_size > 24 * 1024 * 1024:
            raise HTTPException(413, "Use photos under 8 MB each and 24 MB in total.")
        if size < 50:
            continue
        clean_key = field_name[5:] if field_name.startswith("slot_") else field_name
        if clean_key == "handwritten_form":
            clean_key = "handwritten_slip"
        uploaded_files[clean_key] = field_val

    member_id = _form_str("guided_member_id")
    digital_records = {}
    if member_id:
        required = [s["slot_id"] for s in scheme_slots if s["required"]]
        family, digital_records = guided_upload_evidence(request, fam_str, member_id, scheme_str, required, uploaded_files)
        cat_str, area_str = family["caste_category"], family["residence_area"]
        as_of_date_str = ""

    if "id_card" not in digital_records and ("id_card" not in uploaded_files or uploaded_files["id_card"].size < 100):
        raise HTTPException(status_code=400, detail="Missing or invalid Identity Card upload.")

    requires_income_upload = (matched_cfg is None) or ("income_cert" in slot_spec_by_id)
    if requires_income_upload and "income_cert" not in digital_records and ("income_cert" not in uploaded_files or uploaded_files["income_cert"].size < 100):
        raise HTTPException(status_code=400, detail="Missing or invalid Income Certificate upload.")

    if not extractor.is_available():
        raise HTTPException(
            status_code=500,
            detail="No OCR engine configured. Set GEMINI_API_KEY or GROQ_API_KEY, or install tesseract-ocr.",
        )

    # Process uploaded slots strictly sequentially under _AUDIT_SEMAPHORE to stay well below 512MB RAM
    slot_files: Dict[str, bytes] = {}
    slot_metrics: Dict[str, Dict[str, Any]] = {}
    extracted_models: Dict[str, Any] = {}
    extracted_dicts: Dict[str, Any] = {}
    local_ocr_trace: Dict[str, Any] = {}
    ocr_provider = ""

    id_data_url = None
    id_blur_score = 0.0
    id_is_blurry = False
    orig_id_kb = 0.0
    comp_id_kb = 0.0
    income_blur_score = 0.0
    income_is_blurry = False
    deskew_angle = 0.0
    orig_inc_kb = 0.0
    comp_inc_kb = 0.0

    def _dispatch_ocr_sync(job: Dict[str, Any]) -> Any:
        sl_id = job["sl_id"]
        spec = job["spec"]
        ocr_bytes = job["ocr_bytes"]
        ocr_mime = job["ocr_mime"]
        ex_type = spec.get("extractor_type")
        is_req = bool(spec.get("required"))
        if ex_type == "identity" and sl_id == "id_card":
            return extractor.extract_identity_card(ocr_bytes, ocr_mime)
        if ex_type == "income_cert" and sl_id == "income_cert":
            return extractor.extract_income_certificate(ocr_bytes, ocr_mime)
        if ex_type == "handwritten":
            try:
                return extractor.extract_handwritten_form(ocr_bytes, ocr_mime)
            except Exception as err:
                return {"error": str(err)}
        if ex_type == "supporting":
            try:
                return extractor.extract_supporting_doc(ocr_bytes, ocr_mime)
            except Exception as err:
                return {"error": str(err)}
        try:
            return extractor.extract_slot(spec, ocr_bytes, ocr_mime)
        except Exception as err:
            if is_req and not job["blurry_flag"]:
                raise err
            return {"error": str(err)}

    steps_done = 0
    total_steps = 2 * len(uploaded_files) + 2

    def progress(stage, advance=0):
        nonlocal steps_done
        steps_done += advance
        if report:
            report({"stage": stage, "done": steps_done, "total": total_steps})

    progress("queued")

    async def _run_ocr_jobs_concurrent(jobs: List[Dict[str, Any]]) -> List[Tuple[Dict[str, Any], Any]]:
        ocr_sem = asyncio.Semaphore(OCR_CONCURRENCY_LIMIT)

        async def _worker(job: Dict[str, Any]) -> Tuple[Dict[str, Any], Any]:
            async with ocr_sem:
                try:
                    res_obj = await asyncio.to_thread(_dispatch_ocr_sync, job)
                    return job, res_obj
                except Exception as ocr_err:
                    if job["blurry_flag"]:
                        ex_type = job["spec"].get("extractor_type")
                        sl_id = job["sl_id"]
                        if ex_type == "identity" and sl_id == "id_card":
                            return job, IdentityDocData(full_name="", extraction_confidence=0)
                        if ex_type == "income_cert" and sl_id == "income_cert":
                            return job, IncomeCertData(applicant_name="", extraction_confidence=0)
                        return job, {"error": f"Blurry image failed OCR: {ocr_err}"}
                    raise
                finally:
                    progress("ocr", 1)

        return list(await asyncio.gather(*[_worker(j) for j in jobs]))

    preflight_ms = 0.0
    edge_redaction_ms = 0.0
    ocr_ms = 0.0
    ocr_jobs: List[Dict[str, Any]] = []
    edge_slots: List[Dict[str, Any]] = []

    # Order slots deterministically matching rules/up_schemes.json document_slots order
    ordered_slot_keys = sorted(
        uploaded_files,
        key=lambda k: int((slot_spec_by_id.get(k) or {}).get("order", 99)),
    )

    async with _AUDIT_SEMAPHORE:
        # Stage A: Strictly Sequential CPU / RAM Pre-Processing (one raw image in RAM at a time)
        for sl_id in ordered_slot_keys:
            progress("preflight")
            photo = uploaded_files.pop(sl_id)
            mime = photo.content_type or "image/png"
            raw_b = await photo.read()
            await photo.close()
            t_pre0 = time.perf_counter()
            spec = slot_spec_by_id.get(sl_id)
            if not spec:
                if sl_id == "id_card":
                    spec = {"slot_id": "id_card", "extractor_type": "identity", "label_en": "Citizen Identity Proof", "required": True, "max_kb": 100, "portal_format": "pdf"}
                elif sl_id == "income_cert":
                    spec = {"slot_id": "income_cert", "extractor_type": "income_cert", "label_en": "Income Certificate", "required": True, "max_kb": 100, "portal_format": "pdf"}
                elif sl_id == "handwritten_slip":
                    spec = {"slot_id": "handwritten_slip", "extractor_type": "handwritten", "label_en": "Enrollment / Fee Slip", "required": False, "max_kb": 200, "portal_format": "pdf"}
                else:
                    spec = {"slot_id": sl_id, "extractor_type": "supporting", "label_en": "Supporting Document", "required": False, "max_kb": 100, "portal_format": "pdf"}

            try:
                blur_info = await asyncio.to_thread(analyze_regional_blur, raw_b, include_heatmap=True)
            except ValueError as exc:
                raise HTTPException(400, f"Could not read the image for {sl_id}. Upload a clear JPG, PNG or WebP.") from exc
            blur_val = float(blur_info["global_blur_score"])
            blurry_flag = bool(blur_info["is_blurry"])
            max_kb = min(int(spec.get("max_kb") or 100), 200)

            try:
                with Image.open(io.BytesIO(raw_b)) as orig_im:
                    orig_dims = f"{orig_im.width}x{orig_im.height}"
            except Exception:
                orig_dims = "Unknown"

            if spec.get("extractor_type") == "identity":
                processed_b = await asyncio.to_thread(mask_id_card_privacy, raw_b)
                angle = 0.0
            elif spec.get("is_photo"):
                processed_b = raw_b
                angle = 0.0
            else:
                processed_b, angle = await asyncio.to_thread(enhance_and_deskew_scan, raw_b)

            try:
                with Image.open(io.BytesIO(processed_b)) as proc_im:
                    proc_dims = f"{proc_im.width}x{proc_im.height}"
                    thumb = proc_im.convert("RGB")
                    thumb.thumbnail((240, 240), Image.Resampling.LANCZOS)
                    thumb_b = b""
                    for q in (72, 55, 40, 25):
                        tb = io.BytesIO()
                        thumb.save(tb, format="JPEG", quality=q, optimize=True)
                        thumb_b = tb.getvalue()
                        if len(thumb_b) <= 20 * 1024:
                            break
                    thumb_data_url = f"data:image/jpeg;base64,{base64.b64encode(thumb_b).decode('ascii')}"
            except Exception:
                proc_dims = orig_dims
                thumb_data_url = None

            comp_b, orig_kb, comp_kb, under_limit = await asyncio.to_thread(compress_for_portal, processed_b, max_kb=max_kb)
            preflight_ms += (time.perf_counter() - t_pre0) * 1000.0
            raw_kb_actual = round(len(raw_b) / 1024.0, 2)
            slot_files[sl_id] = comp_b
            proc_mime = "image/jpeg" if processed_b.startswith(b"\xff\xd8") else ("image/png" if processed_b.startswith(b"\x89PNG") else mime)

            # Run Pre-OCR Edge PII Redaction on unmasked identity cards BEFORE band-masking so QR finder patterns stay intact
            redact_src = raw_b if spec.get("extractor_type") == "identity" else processed_b
            redacted_jpeg_b, red_meta = await asyncio.to_thread(redact_pii_before_ocr, redact_src, slot_key=sl_id)
            if spec.get("extractor_type") == "identity":
                redacted_jpeg_b = await asyncio.to_thread(mask_id_card_privacy, redacted_jpeg_b)
                try:
                    with Image.open(io.BytesIO(redacted_jpeg_b)) as rim:
                        rim_rgb = rim.convert("RGB")
                        rim_rgb.thumbnail((400, 400), Image.Resampling.LANCZOS)
                        pbuf = io.BytesIO()
                        rim_rgb.save(pbuf, format="JPEG", quality=70, optimize=True)
                        red_meta["ai_input_preview_b64"] = f"data:image/jpeg;base64,{base64.b64encode(pbuf.getvalue()).decode('ascii')}"
                except Exception:
                    pass
            edge_redaction_ms += float(red_meta.get("redaction_ms", 0.0))
            ocr_jpeg_b, ocr_mime = _prepare_vision_jpeg(redacted_jpeg_b, "image/jpeg", max_width=1200, quality=82)
            del redacted_jpeg_b

            edge_entry = {
                "slot_id": sl_id,
                "label": spec.get("label_en") or sl_id,
                "boxes_masked": int(red_meta.get("boxes_masked", 0)),
                "qr_masked": bool(red_meta.get("qr_masked", False)),
                "raw_pii_sent_to_llm": False,
                "engine": red_meta.get("engine", "local_opencv_qr"),
                "redaction_ms": float(red_meta.get("redaction_ms", 0.0)),
                "ai_input_preview_b64": red_meta.get("ai_input_preview_b64"),
            }
            edge_slots.append(edge_entry)

            is_req = bool(spec.get("required"))
            slot_metrics[sl_id] = {
                "label": spec.get("label_en") or sl_id,
                "required": is_req,
                "portal_format": (spec.get("portal_format") or "pdf").lower(),
                "blur_score": round(blur_val, 1),
                "is_blurry": blurry_flag,
                "blur_reason": blur_info.get("blur_reason"),
                "failed_tiles_count": blur_info.get("failed_tiles_count", 0),
                "non_blank_tiles_count": blur_info.get("non_blank_tiles_count", 0),
                "blur_heatmap_b64": blur_info.get("blur_heatmap_b64"),
                "deskew_angle": round(angle, 2),
                "orig_size_kb": raw_kb_actual,
                "original_kb": raw_kb_actual,
                "compressed_size_kb": comp_kb,
                "processed_kb": comp_kb,
                "original_dims": orig_dims,
                "processed_dims": proc_dims,
                "max_kb": max_kb,
                "under_limit": under_limit,
                "thumbnail_data_url": thumb_data_url,
                "edge_redaction": edge_entry,
            }

            if sl_id == "id_card":
                id_blur_score, id_is_blurry = blur_val, blurry_flag
                orig_id_kb, comp_id_kb = orig_kb, comp_kb
                id_data_url = f"data:{proc_mime};base64,{base64.b64encode(comp_b).decode('ascii')}"
            elif sl_id == "income_cert":
                income_blur_score, income_is_blurry, deskew_angle = blur_val, blurry_flag, angle
                orig_inc_kb, comp_inc_kb = orig_kb, comp_kb

            ocr_jobs.append({
                "sl_id": sl_id,
                "spec": spec,
                "ocr_bytes": ocr_jpeg_b,
                "ocr_mime": ocr_mime,
                "blurry_flag": blurry_flag,
            })

            del raw_b, processed_b
            gc.collect()

            progress("preflight", 1)
        progress("ocr")
        # Stage B: Async Concurrent Vision OCR I/O bounded by Semaphore(3)
        t_ocr0 = time.perf_counter()
        try:
            job_outputs = await _run_ocr_jobs_concurrent(ocr_jobs)
        except Exception as ocr_err:
            del ocr_jobs
            gc.collect()
            err_msg = str(ocr_err)
            if "blocked this network" in err_msg or "FAILED_PRECONDITION" in err_msg:
                raise HTTPException(status_code=502, detail=err_msg)
            raise HTTPException(status_code=502, detail=f"Document OCR failed: {err_msg}")
        finally:
            ocr_ms = (time.perf_counter() - t_ocr0) * 1000.0

        token_prompt_total = 0
        token_comp_total = 0
        token_estimated = False
        for job, res in job_outputs:
            sl_id = job["sl_id"]
            extracted_models[sl_id] = res
            extracted_dicts[sl_id] = res.model_dump() if hasattr(res, "model_dump") else res
            if hasattr(res, "_local_ocr"):
                local_ocr_trace[sl_id] = res._local_ocr
            if not ocr_provider and getattr(res, "_ocr_provider", ""):
                ocr_provider = res._ocr_provider
            tu = getattr(res, "_token_usage", None)
            if isinstance(tu, dict):
                token_prompt_total += int(tu.get("prompt_tokens") or 0)
                token_comp_total += int(tu.get("completion_tokens") or 0)
                if tu.get("estimated"):
                    token_estimated = True
            else:
                prov = (getattr(res, "_ocr_provider", "") or "").lower()
                if "tesseract" not in prov:
                    token_prompt_total += 1100
                    token_comp_total += 220
                    token_estimated = True

        del ocr_jobs, job_outputs
        gc.collect()

    for slot, record in digital_records.items():
        fields = record["fields"]
        model = {"id_card": IdentityDocData, "income_cert": IncomeCertData}.get(slot)
        extracted_models[slot] = model(**fields) if model else fields
        extracted_dicts[slot] = fields

    id_data: IdentityDocData = extracted_models["id_card"]
    rule_slots = dict(extracted_models)
    if member_id:
        selected = next(m for m in family["members"] if m["member_id"] == member_id)
        rule_slots["family_id_roster"] = {"holder_name": selected["name"]}
    inc_data: IncomeCertData = extracted_models.get("income_cert") or IncomeCertData(
        applicant_name=id_data.full_name or "",
        issuing_state=id_data.state,
    )
    hw_data = extracted_dicts.get("handwritten_slip")
    supp_data = extracted_dicts.get("supporting_doc")
    ocr_provider = ocr_provider or "Gemini Vision"

    # Step 3: Pure Deterministic Symbolic Rule Engine across all 11 schemes
    audit_date = date.today()
    if as_of_date_str and len(as_of_date_str) >= 10:
        try:
            audit_date = date.fromisoformat(as_of_date_str)
        except Exception:
            pass

    t_rules0 = time.perf_counter()
    progress("rules")
    audit_res = audit_citizen_application(
        id_doc=id_data,
        income_doc=inc_data,
        user_category=cat_str,
        residence_area=area_str,
        as_of_date=audit_date,
        target_scheme_id=scheme_str or None,
        extracted_slots=rule_slots,
        uploaded_slot_ids=[*slot_files, *digital_records] if scheme_str else None,
        slot_metrics=slot_metrics,
    )
    rules_ms = (time.perf_counter() - t_rules0) * 1000.0

    if not matched_cfg:
        ready_match = next((m for m in audit_res.scheme_matches if m.currently_ready), None)
        if ready_match:
            matched_cfg = next((s for s in schemes_cfg if s.get("scheme_id") == ready_match.scheme_id), None)

    resolved_scheme_id = matched_cfg.get("scheme_id") if matched_cfg else (scheme_str or None)
    resolved_scheme_name = matched_cfg.get("scheme_name") if matched_cfg else "Uttar Pradesh Welfare Scheme"
    resolved_department = matched_cfg.get("department") if matched_cfg else "Department of Social Welfare, Uttar Pradesh"

    # Step 4: Batch Check Translation + Vernacular Advisory & Edge-TTS Speech
    audit_dict = audit_res.model_dump()
    translated_checks, batch_mt_provider = await asyncio.to_thread(
        vernacular.translate_checks_batch, audit_dict.get("document_checks", []), target_lang=lang_str
    )
    audit_dict["document_checks"] = translated_checks

    sample_alert = (
        "Pre-audit complete. Your application pack is ready for assisted filing."
        if audit_res.overall_status == "APPLICATION_READY"
        else audit_res.summary_message_en
    )
    if audit_res.document_checks:
        critical_fails = [c for c in audit_res.document_checks if not c.passed and c.severity == "CRITICAL"]
        if critical_fails:
            sample_alert = " ".join([c.message_en for c in critical_fails])

    adv = await asyncio.to_thread(vernacular.process_vernacular_advisory, sample_alert, target_lang=lang_str)
    audio_data_url = None
    if adv.get("audio_bytes"):
        mime = adv.get("audio_mime") or adv.get("mime_type") or "audio/mpeg"
        b64_audio = base64.b64encode(adv["audio_bytes"]).decode("ascii")
        audio_data_url = f"data:{mime};base64,{b64_audio}"

    mt_provider = adv.get("mt_provider") if adv.get("mt_provider") not in (None, "Native") else batch_mt_provider
    tts_provider = adv.get("tts_provider", "Unavailable")

    applicant_data_payload = {
        "full_name": id_data.full_name,
        "date_of_birth_iso": id_data.date_of_birth_iso,
        "gender": id_data.gender,
        "user_category": cat_str,
        "residence_area": area_str,
        "state": id_data.state or inc_data.issuing_state or "Uttar Pradesh",
        "district": id_data.district or "Unspecified",
        "issuing_authority": inc_data.issuing_authority or "Competent Authority",
        "issue_date_iso": inc_data.issue_date_iso,
        "annual_income_inr": inc_data.annual_income_inr,
        "family_id": fam_str,
    }

    # Ordered Copy-Paste Assist Panel data derived strictly from rules/up_schemes.json form_sections
    flat_fields = _flatten_extracted_fields(applicant_data_payload, audit_res, extracted_models)
    copy_paste_fields: List[Dict[str, Any]] = []
    for sec in (matched_cfg or {}).get("form_sections", []):
        sec_fields = []
        for fkey in sec.get("fields", []):
            sec_fields.append({
                "field_key": fkey,
                "label": fkey.replace("_", " ").title(),
                "value": flat_fields.get(fkey, ""),
            })
        copy_paste_fields.append({
            "section": sec.get("section", "Form Section"),
            "fields": sec_fields,
        })

    manifest_map = _load_manifest_dict()
    m_entry = manifest_map.get(resolved_scheme_id or "", {})
    scheme_meta = {
        "scheme_id": resolved_scheme_id,
        "scheme_name": resolved_scheme_name,
        "department": resolved_department,
        "official_portal_url": (matched_cfg or {}).get("official_portal_url"),
        "direct_apply_url": (matched_cfg or {}).get("direct_apply_url"),
        "secondary_portal_url": (matched_cfg or {}).get("secondary_portal_url"),
        "form_status": m_entry.get("status", "ONLINE_PORTAL_DIRECT"),
        "render_mode": m_entry.get("render_mode", "exact_order_replica"),
    }

    preprocessor_metrics = {
        "id_blur_score": round(id_blur_score, 1),
        "id_is_blurry": id_is_blurry,
        "id_masked_data_url": id_data_url,
        "id_size_kb": comp_id_kb,
        "id_orig_size_kb": orig_id_kb,
        "id_under_100kb": comp_id_kb <= 100.0,
        "income_blur_score": round(income_blur_score, 1),
        "income_is_blurry": income_is_blurry,
        "income_deskew_angle": deskew_angle,
        "income_size_kb": comp_inc_kb,
        "income_orig_size_kb": orig_inc_kb,
        "income_under_100kb": comp_inc_kb <= 100.0,
        "portal_compression_ready": all(m.get("under_limit", True) for m in slot_metrics.values()),
        "privacy_masked_zone": "Lower band (70%-88% height) masked before API transmission",
        "slot_metrics": slot_metrics,
    }

    pipeline_telemetry = {
        "preflight_ms": round(preflight_ms, 2),
        "edge_redaction_ms": round(edge_redaction_ms, 2),
        "ocr_ms": round(ocr_ms, 2),
        "ocr_concurrency": OCR_CONCURRENCY_LIMIT,
        "rules_ms": round(rules_ms, 2),
        "total_ms": round((time.perf_counter() - audit_t0) * 1000.0, 2),
        "ocr_provider": ocr_provider,
        "retention_seconds": audit_store.TTL_SECONDS,
        "raw_uploads_stored": False,
    }

    edge_redaction_stats = {
        "boxes_masked": sum(s["boxes_masked"] for s in edge_slots),
        "qr_masked": any(s["qr_masked"] for s in edge_slots),
        "raw_pii_sent_to_llm": False,
        "engine": edge_slots[0]["engine"] if edge_slots else "local_opencv_qr",
        "edge_redaction_ms": round(edge_redaction_ms, 2),
        "slots": edge_slots,
    }

    usd_cost = (token_prompt_total * 0.075 / 1_000_000.0) + (token_comp_total * 0.30 / 1_000_000.0)
    inr_cost = round(usd_cost * 86.0, 4)
    unit_economics = {
        "modeled_estimate": True,
        "prompt_tokens": token_prompt_total,
        "completion_tokens": token_comp_total,
        "total_tokens": token_prompt_total + token_comp_total,
        "tokens_estimated": token_estimated,
        "estimated_api_cost_inr": inr_cost,
        "cost_per_10k_citizens_inr": round(inr_cost * 10000.0, 2),
        "avg_tehsil_resubmission_days_saved": 21 if audit_res.overall_status == "REJECTION_RISK_DETECTED" else 14,
        "provider_rate_card": "Gemini Flash-Lite ($0.075/1M in, $0.30/1M out @ INR 86/USD)",
    }

    progress("finish", 1)
    audit_id = await asyncio.to_thread(_save_audit_session, {
        "audit_result": audit_res,
        "translated_checks": translated_checks,
        "copy_paste_fields": copy_paste_fields,
        "language": lang_str,
        "applicant_data": applicant_data_payload,
        "family_id": fam_str,
        "member_id": member_id or None,
        "scheme_id": resolved_scheme_id,
        "target_scheme_id": resolved_scheme_id,
        "scheme_name": resolved_scheme_name,
        "department": resolved_department,
        "scheme_meta": scheme_meta,
        "extracted_slots": extracted_models,
        "slot_files": slot_files,
        "digital_records": digital_records,
        "tracking_id": None,
        "pipeline_telemetry": pipeline_telemetry,
        "unit_economics": unit_economics,
        "edge_redaction_stats": edge_redaction_stats if member_id else None,
    })

    return {
        "success": True,
        "audit_id": audit_id,
        "audit_result": audit_dict,
        "id_extraction": id_data.model_dump(),
        "income_extraction": inc_data.model_dump(),
        "extracted_slots": extracted_dicts,
        "copy_paste_fields": copy_paste_fields,
        "scheme_meta": scheme_meta,
        "preprocessor_metrics": preprocessor_metrics,
        "pipeline_telemetry": pipeline_telemetry,
        "edge_redaction_stats": edge_redaction_stats,
        "unit_economics": unit_economics,
        "local_ocr": local_ocr_trace,
        "providers": {
            "ocr_provider": ocr_provider,
            "mt_provider": mt_provider,
            "tts_provider": tts_provider,
        },
        "vernacular_advisory": {
            "translated_text": adv.get("translated_text", sample_alert),
            "audio_data_url": audio_data_url,
            "mime_type": adv.get("audio_mime") or adv.get("mime_type") or "audio/mpeg",
            "provider": tts_provider,
            "mt_provider": mt_provider,
            "tts_provider": tts_provider,
            "target_lang": lang_str,
            "is_rtl": is_rtl_language(lang_str),
        },
        "handwritten_data": hw_data,
        "supporting_doc_data": supp_data,
        "family_id": fam_str,
        "scheme_id": resolved_scheme_id,
        "scheme_name": resolved_scheme_name,
        "timestamp_iso": datetime.now().isoformat(),
    }


class ResumeAuditRequest(BaseModel):
    audit_id: str


@app.post("/api/audit/resume")
def resume_document_audit(req: ResumeAuditRequest):
    """Restore the review from the existing expiring audit session after a reload."""
    session = _get_valid_audit_session(req.audit_id)
    audit = session["audit_result"].model_dump()
    audit["document_checks"] = session.get("translated_checks", audit["document_checks"])
    return JSONResponse({
        "audit_result": audit,
        "expires_at": session["expires_at"],
        "pipeline_telemetry": session.get("pipeline_telemetry"),
        "edge_redaction_stats": session.get("edge_redaction_stats"),
        "unit_economics": session.get("unit_economics"),
        "language": session.get("language", "en"),
        "scheme_meta": session.get("scheme_meta"),
        "scheme_name": session.get("scheme_name"),
        "copy_paste_fields": session.get("copy_paste_fields", []),
        "tracking_id": session.get("tracking_id"),
    }, headers={"Cache-Control": "no-store"})


@app.post("/api/chat")
async def chat_with_sathi(req: ChatRequest, request: Request):
    """Grounded multi-turn Sathi assistant with real audit_result & conversation_history."""
    active_audit = req.audit_result
    active_scheme = req.selected_scheme or ({"scheme_id": req.scheme_id} if req.scheme_id else None)
    sess = await asyncio.to_thread(audit_store.lookup, req.audit_id) if req.audit_id else None
    if sess:
        active_audit = sess["audit_result"]
        if not active_scheme and sess.get("scheme_id"):
            active_scheme = {"scheme_id": sess["scheme_id"]}

    history = (req.conversation_history or [])[-6:]
    action = suggested_action(req.query)
    fid = req.copilot_context.family_id if req.copilot_context else (req.household_data or {}).get("family_id")
    if (isinstance(fid, str) and 0 < len(fid) <= 80 and req.target_lang in LANGS and KIN_PATTERN.search(req.query)
            and (grant_for(request, "family_otp", fid) or req.copilot_context is None)):
        turn = Turn(message=req.query[:1000], target_lang=req.target_lang, family_id=fid, manual_mode=True,
                    member_id=(req.copilot_context.active_member or "") if req.copilot_context else "")
        data = await asyncio.to_thread(turn_reply, turn, request, vernacular)
        ans = {"reply": data["reply"], "provider": data.get("chat_provider", "Family ID sandbox")}
    elif req.copilot_context is not None:
        ans = await asyncio.to_thread(
            vernacular.guided_chat, req.query, req.copilot_context, history, req.target_lang, action,
        )
    else:
        ans = await asyncio.to_thread(
            vernacular.explain_fine_print_conversational, citizen_query=req.query, audit_result=active_audit,
            household_data=req.household_data, conversation_history=history,
            target_lang=req.target_lang, selected_scheme=active_scheme,
        )

    reply_text = ans.get("reply_text") or ans.get("reply") or ""
    audio_bytes = ans.get("audio_bytes")
    audio_mime = ans.get("audio_mime_type") or "audio/mpeg"
    provider = ans.get("provider", "Sathi")
    chat_provider = ans.get("chat_provider", provider)
    tts_provider = ans.get("tts_provider", "Unavailable")

    audio_data_url = None
    if audio_bytes:
        b64_audio = base64.b64encode(audio_bytes).decode("ascii")
        audio_data_url = f"data:{audio_mime};base64,{b64_audio}"

    return {
        "reply": reply_text,
        "suggested_action": action,
        "audio_data_url": audio_data_url,
        "mime_type": audio_mime,
        "provider": citizen_chat_source(provider),
        "chat_provider": citizen_chat_source(chat_provider),
        "tts_provider": "Speech" if audio_bytes else "Unavailable",
        "target_lang": req.target_lang,
        "is_rtl": is_rtl_language(req.target_lang),
    }


@app.post("/api/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(...),
    target_lang: str = Form("hi"),
):
    """Transcribe spoken citizen vernacular audio (Awadhi, Bhojpuri, Hindi, Urdu) via Gemini."""
    audio_bytes = await audio.read()
    mime_type = audio.content_type or "audio/wav"

    def transcription_error(status: int, message: str):
        return JSONResponse({"success": False, "error": message, "transcription": ""}, status_code=status)

    if not audio_bytes:
        return transcription_error(400, "The audio clip is empty. Record a new clip or type your question.")
    if extractor.client is None:
        return transcription_error(503, "Audio transcription is unavailable. You can type your question.")
    try:
        text = await asyncio.to_thread(extractor.transcribe_vernacular_audio, audio_bytes, mime_type=mime_type)
        if not text.strip():
            return transcription_error(422, "No speech was recognized. Record a new clip or type your question.")
        return {"success": True, "transcription": text, "target_lang": target_lang}
    except Exception:
        return transcription_error(502, "The speech provider could not transcribe the clip. Try again or type your question.")


@app.post("/api/file")
def file_application_on_edistrict(req: FileApplicationRequest):
    """Simulated e-District 1-Click Filing backed by retained audit results."""
    with audit_store.edit(req.audit_id) as session:
        audit_res = session["audit_result"]

        if audit_res.overall_status != "APPLICATION_READY":
            raise HTTPException(
                status_code=400,
                detail=f"Cannot file application: Current audit status is '{audit_res.overall_status}'. Discrepancies must be resolved first.",
            )

        now = datetime.now()
        tracking_id = f"UP-{now:%Y}-EDIST-{now:%m%d%H%M%S}-{secrets.token_hex(3).upper()}"
        session["tracking_id"] = tracking_id

    confirmation_en = (
        "Pre-Audit Package Finalized (Sandbox Assisted Filing Ready — Not Directly Submitted to Live Govt Portal)"
    )
    adv = vernacular.process_vernacular_advisory(confirmation_en, target_lang=req.target_lang)
    audio_data_url = None
    if adv.get("audio_bytes"):
        mime = adv.get("audio_mime") or adv.get("mime_type") or "audio/mpeg"
        b64_audio = base64.b64encode(adv["audio_bytes"]).decode("ascii")
        audio_data_url = f"data:{mime};base64,{b64_audio}"

    return {
        "success": True,
        "audit_id": req.audit_id,
        "tracking_id": tracking_id,
        "filed_at_iso": now.isoformat(),
        "confirmation_text": adv.get("translated_text", confirmation_en),
        "audio_data_url": audio_data_url,
        "mt_provider": adv.get("mt_provider"),
        "tts_provider": adv.get("tts_provider"),
        "status": "PRE_AUDIT_PACKAGE_FINALIZED",
    }


@app.get("/api/pdf/application")
@app.post("/api/pdf/application")
def download_scheme_application_pdf(
    audit_id: str = Query(..., description="Real audit session UUID from /api/audit"),
    tracking_id: Optional[str] = Query(None),
):
    """Download Pre-Filled UP Welfare Scheme Application Form PDF from a retained audit result."""
    session = _get_valid_audit_session(audit_id)
    audit_res = session["audit_result"]
    if audit_res.overall_status != "APPLICATION_READY":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot generate Pre-Filled Application PDF: audit status is '{audit_res.overall_status}'.",
        )

    if tracking_id and tracking_id != session.get("tracking_id"):
        raise HTTPException(400, "Use the reference issued for this audit.")
    actual_tracking_id = session.get("tracking_id") or f"UP-APP-{audit_id[:8].upper()}"
    pdf_bytes = generate_scheme_application_pdf(
        applicant_data=session["applicant_data"],
        scheme_info={
            "scheme_id": session.get("scheme_id"),
            "scheme_name": session["scheme_name"],
            "department": session["department"],
        },
        audit_result=audit_res,
        tracking_id=actual_tracking_id,
        family_id=session["family_id"],
        extracted_slots=session.get("extracted_slots"),
        verify_base_url=session.get("verify_base_url"),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=UP_Application_{actual_tracking_id}.pdf",
                 "Cache-Control": "private, no-store"},
    )


@app.get("/api/export/portal-pack/{audit_id}")
@app.post("/api/export/portal-pack/{audit_id}")
def export_portal_pack_zip(audit_id: str):
    """Stream an in-memory Portal-Ready Attachments ZIP formatted strictly to UP portal specs."""
    session = _get_valid_audit_session(audit_id, attachments=True)
    audit_res = session["audit_result"]
    if audit_res.overall_status != "APPLICATION_READY":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot export Portal-Ready ZIP: audit status is '{audit_res.overall_status}'. Resolve all discrepancies first.",
        )

    try:
        zip_bytes = build_portal_pack_zip(session)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))

    scheme_slug = (session.get("scheme_id") or "up_scheme").replace("/", "_")
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={
            "Content-Disposition": f"attachment; filename=eSathi_Portal_Pack_{scheme_slug}_{audit_id[:8]}.zip",
            "Cache-Control": "private, no-store",
        },
    )


@app.get("/api/pdf/receipt")
@app.post("/api/pdf/receipt")
def download_edistrict_receipt_pdf(
    audit_id: str = Query(..., description="Real audit session UUID from /api/audit"),
    tracking_id: Optional[str] = Query(None),
):
    """Download UP e-District Acknowledgement Receipt PDF from a retained audit result."""
    session = _get_valid_audit_session(audit_id)
    audit_res = session["audit_result"]
    if audit_res.overall_status != "APPLICATION_READY":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot generate Official Receipt PDF: audit status is '{audit_res.overall_status}'.",
        )

    if tracking_id and tracking_id != session.get("tracking_id"):
        raise HTTPException(400, "Use the reference issued for this audit.")
    actual_tracking_id = session.get("tracking_id") or f"UP-APP-{audit_id[:8].upper()}"
    pdf_bytes = generate_edistrict_receipt_pdf(
        applicant_data=session["applicant_data"],
        scheme_name=session["scheme_name"],
        audit_result=audit_res,
        tracking_id=actual_tracking_id,
        family_id=session["family_id"],
        verify_base_url=session.get("verify_base_url"),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=UP_Receipt_{actual_tracking_id}.pdf",
                 "Cache-Control": "private, no-store"},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
