"""e-Sathi Zero-Rejection Co-Pilot - Uttar Pradesh Citizen Services API Server.

FastAPI application providing:
1. Static serving of GIGW 3.0 UP Portal (frontend/index.html, styles.css, app.js).
2. UP Family ID (Ek Parivar, Ek Pehchan) lookup & proactive entitlement surfacing.
3. Local in-memory pre-processing (blur, privacy mask, deskew, <=100KB) + Tesseract-OCR (eng+hin).
4. Concurrent Hybrid OCR extraction (Gemini Vision -> Groq Failover -> Local Tesseract Regex)
   and deterministic symbolic audit (rules/up_schemes.json).
5. Pure Gemini + Groq failover translation and Edge-TTS speech synthesis + Multi-turn Sathi.
6. In-memory TTL audit sessions (AUDIT_SESSIONS) powering simulated e-District filing and dynamic PDFs.
"""

from __future__ import annotations

import asyncio
import base64
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.extractor import DocumentExtractor
from src.family_id import list_demo_families, proactive_family_audit
from src.languages import LANGUAGES_REGISTRY, is_rtl_language
from src.local_ocr import extract_raw_text_local
from src.pdf_generator import (
    generate_edistrict_receipt_pdf,
    generate_scheme_application_pdf,
)
from src.preprocessor import (
    compress_for_portal,
    detect_blur,
    enhance_and_deskew_scan,
    mask_id_card_privacy,
)
from src.rule_engine import audit_citizen_application, load_schemes_config
from src.vernacular_client import VernacularClient

load_dotenv()

ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / "frontend"
DEMO_ASSETS_DIR = ROOT / "demo_assets"

AUDIT_SESSION_TTL_SECONDS = 30 * 60
AUDIT_SESSION_MAX_ITEMS = 100
AUDIT_SESSIONS: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()

app = FastAPI(
    title="e-Sathi Zero-Rejection Co-Pilot | UP Family ID Portal",
    description="Government of Uttar Pradesh Document-First Citizen Services Assistant",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global stateless clients & thread pool
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GROQ_KEY = os.getenv("GROQ_API_KEY", "").strip()
vernacular = VernacularClient(gemini_api_key=GEMINI_KEY, groq_api_key=GROQ_KEY)
extractor = DocumentExtractor(api_key=GEMINI_KEY, groq_api_key=GROQ_KEY)
_OCR_EXECUTOR = ThreadPoolExecutor(max_workers=4)

FRONTEND_DIR.mkdir(parents=True, exist_ok=True)
if (FRONTEND_DIR / "styles.css").exists() or (FRONTEND_DIR / "app.js").exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


def _prune_audit_sessions() -> None:
    """Evict expired (>30 min) or excess (>100) in-memory audit sessions."""
    now = time.time()
    expired_keys = [
        k for k, v in AUDIT_SESSIONS.items()
        if (now - v.get("created_at", 0)) > AUDIT_SESSION_TTL_SECONDS
    ]
    for k in expired_keys:
        AUDIT_SESSIONS.pop(k, None)
    while len(AUDIT_SESSIONS) >= AUDIT_SESSION_MAX_ITEMS:
        AUDIT_SESSIONS.popitem(last=False)


def _save_audit_session(payload: Dict[str, Any]) -> str:
    """Store an audit session in RAM under a UUID key."""
    _prune_audit_sessions()
    audit_id = str(uuid.uuid4())
    payload["created_at"] = time.time()
    AUDIT_SESSIONS[audit_id] = payload
    return audit_id


def _get_valid_audit_session(audit_id: Optional[str]) -> Dict[str, Any]:
    """Retrieve a valid, non-expired audit session or raise HTTP 400."""
    _prune_audit_sessions()
    if not audit_id or audit_id not in AUDIT_SESSIONS:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired audit_id. Please run a document audit in Step 2 first.",
        )
    return AUDIT_SESSIONS[audit_id]


# Pydantic Request Models
class ChatRequest(BaseModel):
    query: str
    conversation_history: List[Dict[str, str]] = []
    audit_result: Optional[Dict[str, Any]] = None
    audit_id: Optional[str] = None
    household_data: Optional[Dict[str, Any]] = None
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
    translated_checks, mt_provider = vernacular.translate_checks_batch(
        req.checks, target_lang=req.target_lang
    )
    return {
        "checks": translated_checks,
        "target_lang": req.target_lang,
        "mt_provider": mt_provider,
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for cloud deployment probes."""
    return {"status": "ok", "service": "esathi-up-copilot"}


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


@app.get("/app.js")
async def serve_app_js():
    """Serve primary client-side JavaScript application."""
    return FileResponse(FRONTEND_DIR / "app.js", media_type="application/javascript")


@app.get("/api/schemes")
async def get_supported_schemes():
    """Return declarative UP welfare schemes from rules/up_schemes.json."""
    schemes = load_schemes_config()
    return {"schemes": schemes, "total": len(schemes)}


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


@app.get("/api/family/{family_id}")
async def lookup_family_id(family_id: str):
    """Proactively audit all household members under UP Family ID against rules/up_schemes.json."""
    clean_id = family_id.strip()
    try:
        audit_data = proactive_family_audit(clean_id)
        return {"success": True, "data": audit_data}
    except KeyError:
        available = list_demo_families()
        raise HTTPException(
            status_code=404,
            detail=f"Family ID '{clean_id}' not found. Available demo IDs: {[f['family_id'] for f in available]}",
        )


@app.get("/api/demo-families")
async def get_demo_families():
    """Return list of available demo Family ID households for 1-click citizen intake."""
    return {"families": list_demo_families()}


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
    """Run in-memory pre-flight (blur, deskew, <=100KB) + local Tesseract OCR (eng+hin)."""
    raw_bytes = await file.read() if hasattr(file, "read") else b""
    if not raw_bytes or len(raw_bytes) < 50:
        raise HTTPException(status_code=400, detail="Missing or invalid image upload.")

    try:
        blur_score, is_blurry = detect_blur(raw_bytes)
        deskewed_bytes, deskew_angle = enhance_and_deskew_scan(raw_bytes)
        _, orig_kb, comp_kb, under_100kb = compress_for_portal(deskewed_bytes, max_kb=100)
        ocr_res = extract_raw_text_local(deskewed_bytes)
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
async def run_document_audit(
    id_card: UploadFile = File(...),
    income_cert: UploadFile = File(...),
    handwritten_slip: Optional[UploadFile] = None,
    supporting_doc: Optional[UploadFile] = None,
    user_category: str = Form("OBC"),
    residence_area: str = Form("Rural"),
    scheme_id: Optional[str] = Form(None),
    family_id: Optional[str] = Form(None),
    target_lang: str = Form("hi"),
    as_of_date_str: Optional[str] = None,
):
    """Run concurrent hybrid OCR + deterministic symbolic audit + batch vernacular advisory."""
    id_bytes = await id_card.read() if hasattr(id_card, "read") else b""
    income_bytes = await income_cert.read() if hasattr(income_cert, "read") else b""
    hw_bytes = await handwritten_slip.read() if (handwritten_slip and hasattr(handwritten_slip, "read")) else None
    supp_bytes = await supporting_doc.read() if (supporting_doc and hasattr(supporting_doc, "read")) else None

    if not id_bytes or len(id_bytes) < 100:
        raise HTTPException(status_code=400, detail="Missing or invalid Identity Card upload.")
    if not income_bytes or len(income_bytes) < 100:
        raise HTTPException(status_code=400, detail="Missing or invalid Income Certificate upload.")

    cat_str = str(user_category.default if hasattr(user_category, "default") else user_category) if user_category else "OBC"
    area_str = str(residence_area.default if hasattr(residence_area, "default") else residence_area) if residence_area else "Rural"
    scheme_str = str(scheme_id.default if hasattr(scheme_id, "default") else scheme_id).strip() if scheme_id else ""
    if scheme_str in ("None", "null"):
        scheme_str = ""
    raw_fam = str(family_id.default if hasattr(family_id, "default") else family_id) if family_id else ""
    fam_str = raw_fam.strip() if raw_fam and raw_fam.strip() not in ("None", "DIRECT_MODE", "") else f"UP-DIR-{datetime.now().strftime('%Y%m%d%H%M')}"
    lang_str = str(target_lang.default if hasattr(target_lang, "default") else target_lang) if target_lang else "hi"

    # Step 1: In-Memory Pre-Processing & Privacy Masking
    id_masked_bytes = mask_id_card_privacy(id_bytes)
    id_blur_score, id_is_blurry = detect_blur(id_bytes)
    income_blur_score, income_is_blurry = detect_blur(income_bytes)
    income_deskewed_bytes, deskew_angle = enhance_and_deskew_scan(income_bytes)

    _, orig_id_kb, comp_id_kb, _ = compress_for_portal(id_masked_bytes, max_kb=100)
    _, orig_inc_kb, comp_inc_kb, _ = compress_for_portal(income_deskewed_bytes, max_kb=100)
    id_data_url = f"data:image/png;base64,{base64.b64encode(id_masked_bytes).decode('ascii')}"

    # Step 2: Concurrent Hybrid Multimodal OCR Extraction
    if not extractor.is_available():
        raise HTTPException(
            status_code=500,
            detail="No OCR engine configured. Set GEMINI_API_KEY or GROQ_API_KEY, or install tesseract-ocr.",
        )

    loop = asyncio.get_running_loop()
    id_future = loop.run_in_executor(_OCR_EXECUTOR, extractor.extract_identity_card, id_masked_bytes)
    inc_future = loop.run_in_executor(_OCR_EXECUTOR, extractor.extract_income_certificate, income_deskewed_bytes)

    async def _run_optional(fn, data_bytes):
        if not data_bytes:
            return None
        try:
            return await loop.run_in_executor(_OCR_EXECUTOR, fn, data_bytes)
        except Exception as err:
            return {"error": str(err)}

    hw_future = _run_optional(extractor.extract_handwritten_form, hw_bytes)
    supp_future = _run_optional(extractor.extract_supporting_doc, supp_bytes)

    try:
        id_data, inc_data, hw_res, supp_res = await asyncio.gather(
            id_future, inc_future, hw_future, supp_future
        )
    except Exception as ocr_err:
        err_msg = str(ocr_err)
        if "blocked this network" in err_msg or "FAILED_PRECONDITION" in err_msg:
            raise HTTPException(status_code=502, detail=err_msg)
        raise HTTPException(
            status_code=502,
            detail=f"Document OCR failed: {err_msg}",
        )

    hw_data = hw_res.model_dump() if hasattr(hw_res, "model_dump") else hw_res
    supp_data = supp_res.model_dump() if hasattr(supp_res, "model_dump") else supp_res

    ocr_provider = getattr(id_data, "_ocr_provider", "") or getattr(inc_data, "_ocr_provider", "") or "Gemini Vision"
    local_ocr_trace = {
        "id_card": getattr(id_data, "_local_ocr", {}),
        "income_cert": getattr(inc_data, "_local_ocr", {}),
        "handwritten_slip": getattr(hw_res, "_local_ocr", {}) if hasattr(hw_res, "_local_ocr") else {},
        "supporting_doc": getattr(supp_res, "_local_ocr", {}) if hasattr(supp_res, "_local_ocr") else {},
    }

    # Step 3: Pure Deterministic Symbolic Rule Engine
    audit_date = date.today()
    if as_of_date_str and isinstance(as_of_date_str, str) and len(as_of_date_str) >= 10:
        try:
            audit_date = date.fromisoformat(as_of_date_str)
        except Exception:
            pass

    audit_res = audit_citizen_application(
        id_doc=id_data,
        income_doc=inc_data,
        user_category=cat_str,
        residence_area=area_str,
        as_of_date=audit_date,
        target_scheme_id=scheme_str or None,
    )

    # Resolve real target scheme metadata from rules/up_schemes.json
    schemes_cfg = load_schemes_config()
    matched_cfg = next((s for s in schemes_cfg if s.get("scheme_id") == scheme_str), None)
    if not matched_cfg:
        ready_match = next((m for m in audit_res.scheme_matches if m.currently_ready), None)
        if ready_match:
            matched_cfg = next((s for s in schemes_cfg if s.get("scheme_id") == ready_match.scheme_id), None)
    resolved_scheme_id = matched_cfg.get("scheme_id") if matched_cfg else (scheme_str or None)
    resolved_scheme_name = matched_cfg.get("scheme_name") if matched_cfg else "Uttar Pradesh Welfare Scheme"
    resolved_department = matched_cfg.get("department") if matched_cfg else "Department of Social Welfare, Uttar Pradesh"

    # Step 4: Batch Check Translation + Vernacular Advisory & Edge-TTS Speech
    audit_dict = audit_res.model_dump()
    translated_checks, batch_mt_provider = vernacular.translate_checks_batch(
        audit_dict.get("document_checks", []), target_lang=lang_str
    )
    audit_dict["document_checks"] = translated_checks

    sample_alert = (
        "Zero-Rejection Audit Complete: All citizen credentials verified. Ready for 1-click submission."
        if audit_res.overall_status == "APPLICATION_READY"
        else audit_res.summary_message_en
    )
    if audit_res.document_checks:
        critical_fails = [c for c in audit_res.document_checks if not c.passed and c.severity == "CRITICAL"]
        if critical_fails:
            sample_alert = " ".join([c.message_en for c in critical_fails])

    adv = vernacular.process_vernacular_advisory(sample_alert, target_lang=lang_str)
    audio_data_url = None
    if adv.get("audio_bytes"):
        mime = adv.get("audio_mime") or adv.get("mime_type") or "audio/mpeg"
        b64_audio = base64.b64encode(adv["audio_bytes"]).decode("ascii")
        audio_data_url = f"data:{mime};base64,{b64_audio}"

    mt_provider = adv.get("mt_provider") if adv.get("mt_provider") not in (None, "Native") else batch_mt_provider
    tts_provider = adv.get("tts_provider", "Unavailable")

    # Store real audited session in RAM (zero disk persistence, zero hardcoded fallbacks)
    audit_id = _save_audit_session({
        "audit_result": audit_res,
        "applicant_data": {
            "full_name": id_data.full_name,
            "date_of_birth_iso": id_data.date_of_birth_iso,
            "gender": id_data.gender,
            "user_category": cat_str,
            "residence_area": area_str,
            "state": id_data.state or inc_data.issuing_state or "Uttar Pradesh",
            "district": id_data.district or "Unspecified",
            "issuing_authority": inc_data.issuing_authority or "Tehsildar",
            "issue_date_iso": inc_data.issue_date_iso,
            "annual_income_inr": inc_data.annual_income_inr,
            "family_id": fam_str,
        },
        "family_id": fam_str,
        "scheme_id": resolved_scheme_id,
        "scheme_name": resolved_scheme_name,
        "department": resolved_department,
        "tracking_id": None,
    })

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
        "portal_compression_ready": (comp_id_kb <= 100.0 and comp_inc_kb <= 100.0),
        "privacy_masked_zone": "Lower band (70%-88% height) masked before API transmission",
    }

    return {
        "success": True,
        "audit_id": audit_id,
        "audit_result": audit_dict,
        "id_extraction": id_data.model_dump(),
        "income_extraction": inc_data.model_dump(),
        "preprocessor_metrics": preprocessor_metrics,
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


@app.post("/api/chat")
async def chat_with_sathi(req: ChatRequest):
    """Grounded multi-turn Sathi assistant with real audit_result & conversation_history."""
    active_audit = req.audit_result
    if req.audit_id and req.audit_id in AUDIT_SESSIONS:
        active_audit = AUDIT_SESSIONS[req.audit_id]["audit_result"]

    ans = vernacular.explain_fine_print_conversational(
        citizen_query=req.query,
        audit_result=active_audit,
        household_data=req.household_data,
        conversation_history=req.conversation_history,
        target_lang=req.target_lang,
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
        "audio_data_url": audio_data_url,
        "mime_type": audio_mime,
        "provider": provider,
        "chat_provider": chat_provider,
        "tts_provider": tts_provider,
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
    try:
        text = extractor.transcribe_vernacular_audio(audio_bytes, mime_type=mime_type)
        return {"success": True, "transcription": text, "target_lang": target_lang}
    except Exception as exc:
        return {"success": False, "error": str(exc), "transcription": ""}


@app.post("/api/file")
async def file_application_on_edistrict(req: FileApplicationRequest):
    """Simulated e-District 1-Click Filing backed by real AUDIT_SESSIONS."""
    session = _get_valid_audit_session(req.audit_id)
    audit_res = session["audit_result"]

    if audit_res.overall_status != "APPLICATION_READY":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot file application: Current audit status is '{audit_res.overall_status}'. Discrepancies must be resolved first.",
        )

    now = datetime.now()
    tracking_id = f"UP-2026-EDIST-{now.strftime('%m%d%H%M%S')}"
    session["tracking_id"] = tracking_id
    if req.scheme_name:
        session["scheme_name"] = req.scheme_name

    scheme_name = session["scheme_name"]
    citizen_name = session["applicant_data"].get("full_name") or "Applicant"

    confirmation_en = (
        f"Congratulations {citizen_name}! Your application for {scheme_name} has been successfully submitted "
        f"to the Government of Uttar Pradesh e-District Portal. Your official tracking number is {tracking_id}. "
        f"You can now download your signed Application Form and Acknowledgement Receipt."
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
        "status": "SUBMITTED_SUCCESSFULLY",
    }


@app.get("/api/pdf/application")
@app.post("/api/pdf/application")
async def download_scheme_application_pdf(
    audit_id: str = Query(..., description="Real audit session UUID from /api/audit"),
    tracking_id: Optional[str] = Query(None),
):
    """Download Pre-Filled UP Welfare Scheme Application Form PDF from real AUDIT_SESSIONS."""
    session = _get_valid_audit_session(audit_id)
    audit_res = session["audit_result"]
    if audit_res.overall_status != "APPLICATION_READY":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot generate Pre-Filled Application PDF: audit status is '{audit_res.overall_status}'.",
        )

    actual_tracking_id = tracking_id or session.get("tracking_id") or f"UP-APP-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    pdf_bytes = generate_scheme_application_pdf(
        applicant_data=session["applicant_data"],
        scheme_info={
            "scheme_name": session["scheme_name"],
            "department": session["department"],
        },
        audit_result=audit_res,
        tracking_id=actual_tracking_id,
        family_id=session["family_id"],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=UP_Application_{actual_tracking_id}.pdf"},
    )


@app.get("/api/pdf/receipt")
@app.post("/api/pdf/receipt")
async def download_edistrict_receipt_pdf(
    audit_id: str = Query(..., description="Real audit session UUID from /api/audit"),
    tracking_id: Optional[str] = Query(None),
):
    """Download UP e-District Acknowledgement Receipt PDF from real AUDIT_SESSIONS."""
    session = _get_valid_audit_session(audit_id)
    audit_res = session["audit_result"]
    if audit_res.overall_status != "APPLICATION_READY":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot generate Official Receipt PDF: audit status is '{audit_res.overall_status}'.",
        )

    actual_tracking_id = tracking_id or session.get("tracking_id") or f"UP-EDIST-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    pdf_bytes = generate_edistrict_receipt_pdf(
        applicant_data=session["applicant_data"],
        scheme_name=session["scheme_name"],
        audit_result=audit_res,
        tracking_id=actual_tracking_id,
        family_id=session["family_id"],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=UP_Receipt_{actual_tracking_id}.pdf"},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
