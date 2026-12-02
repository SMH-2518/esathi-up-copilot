"""Zero-Rejection Co-Pilot - Official Uttar Pradesh Citizens Services Portal API Server.

FastAPI application providing:
1. Static serving of GIGW 3.0 / NIC compliant UP Portal (frontend/index.html, styles.css, app.js).
2. UP Family ID (Ek Parivar, Ek Pehchan) lookup & proactive entitlement surfacing.
3. Local pre-processing (blur detection, privacy masking, deskewing) and Gemini Vision OCR extraction.
4. Deterministic symbolic audit (rules/up_schemes.json, RapidFuzz name matching, BNS 2023 legal citations).
5. Vernacular translation & speech synthesis (BHASHINI ULCA with Edge-TTS and Gemini fallbacks).
6. Official e-District filing simulation and dynamic ReportLab PDF generation.
"""

from __future__ import annotations

import base64
from datetime import date, datetime
import io
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.bhashini_client import BhashiniClient
from src.extractor import DocumentExtractor, IdentityDocData, IncomeCertData
from src.family_id import (
    DEMO_UP_FAMILY_REGISTRY,
    get_family_record,
    list_demo_families,
    proactive_family_audit,
)
from src.languages import LANGUAGES_REGISTRY, is_rtl_language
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
from src.rule_engine import audit_citizen_application

load_dotenv()

ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / "frontend"
DEMO_ASSETS_DIR = ROOT / "demo_assets"

app = FastAPI(
    title="Zero-Rejection Co-Pilot | UP Family ID Portal",
    description="Government of Uttar Pradesh Document-First Citizens Services Assistant",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global clients
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "").strip()
bhashini = BhashiniClient(gemini_api_key=GEMINI_KEY)
extractor = DocumentExtractor(api_key=GEMINI_KEY)


# Ensure frontend directory exists
FRONTEND_DIR.mkdir(parents=True, exist_ok=True)
if (FRONTEND_DIR / "styles.css").exists() or (FRONTEND_DIR / "app.js").exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


# Pydantic Request Models
class ChatRequest(BaseModel):
    query: str
    conversation_history: List[Dict[str, str]] = []
    audit_result: Optional[Dict[str, Any]] = None
    household_data: Optional[Dict[str, Any]] = None
    target_lang: str = "hi"


class FileApplicationRequest(BaseModel):
    audit_result: Dict[str, Any]
    applicant_data: Dict[str, Any]
    scheme_name: str
    family_id: str = "UP-FID-2026-881942"
    target_lang: str = "hi"


def _translate_str(text: str, lang: str) -> str:
    """Helper to return pure string from BhashiniClient.translate_text without tuple metadata."""
    if not text:
        return ""
    try:
        res = bhashini.translate_text(text, target_lang=lang)
        if isinstance(res, (tuple, list)):
            return str(res[0])
        return str(res)
    except Exception:
        return text


class TranslateAuditRequest(BaseModel):
    checks: List[Dict[str, Any]]
    target_lang: str = "hi"


@app.post("/api/translate_audit")
async def translate_audit_checks(req: TranslateAuditRequest):
    """
    Lightweight endpoint to translate already audited RuleChecks into a new target language
    without re-running OCR extraction.
    """
    lang = req.target_lang
    translated_checks = []
    for c in req.checks:
        c_copy = dict(c)
        if lang == "en":
            c_copy["message_localized"] = c_copy.get("message_en")
            c_copy["fix_localized"] = c_copy.get("fix_en")
            c_copy["label_localized"] = c_copy.get("label")
        elif not c_copy.get("passed"):
            c_copy["message_localized"] = _translate_str(c_copy.get("message_en", ""), lang)
            c_copy["fix_localized"] = _translate_str(c_copy.get("fix_en", ""), lang)
            c_copy["label_localized"] = _translate_str(c_copy.get("label", ""), lang)
        else:
            c_copy["message_localized"] = c_copy.get("message_en")
            c_copy["fix_localized"] = c_copy.get("fix_en")
            c_copy["label_localized"] = c_copy.get("label")
        translated_checks.append(c_copy)
    return {"checks": translated_checks, "target_lang": lang}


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


@app.get("/api/languages")
async def get_supported_languages():
    """Return all 22 Scheduled Languages with pinned UP dialects and RTL markers."""
    pinned_codes = ["hi", "bho", "awa", "ur", "en"]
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
    # Sort pinned first
    languages_list.sort(key=lambda x: (0 if x["is_pinned"] else 1, x["name_en"]))
    return {"languages": languages_list, "total": len(languages_list)}


@app.get("/api/family/{family_id}")
async def lookup_family_id(family_id: str):
    """
    Proactively audit all household members under UP Family ID against rules/up_schemes.json.
    Surfaces eligible schemes and required documents deterministically.
    """
    clean_id = family_id.strip()
    try:
        audit_data = proactive_family_audit(clean_id)
        return {"success": True, "data": audit_data}
    except KeyError:
        # Fallback to first demo family if id not recognized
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
    """Serve synthetic demo document PNGs for instant 1-click scenario testing."""
    clean_name = doc_name.replace(".png", "")
    p = DEMO_ASSETS_DIR / f"{clean_name}.png"
    if not p.exists():
        raise HTTPException(status_code=404, detail=f"Demo document '{clean_name}.png' not found.")
    return FileResponse(p, media_type="image/png")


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
    """
    Run Document-First Pre-Submission Audit:
    1. Local OpenCV/Pillow pre-processing (Blur detection, sensitive ID zone masking, deskewing).
    2. Gemini 2.5 Flash Multimodal OCR on actual user-uploaded image bytes (NO hardcoded fake fallbacks!).
    3. Pure Python deterministic rule engine audit against rules/up_schemes.json.
    4. Localized vernacular advisory + audio synthesis via BHASHINI / Edge-TTS.
    """
    id_bytes = await id_card.read() if hasattr(id_card, "read") else b""
    income_bytes = await income_cert.read() if hasattr(income_cert, "read") else b""
    hw_bytes = await handwritten_slip.read() if (handwritten_slip and hasattr(handwritten_slip, "read")) else None
    supp_bytes = await supporting_doc.read() if (supporting_doc and hasattr(supporting_doc, "read")) else None

    if not id_bytes or len(id_bytes) < 100:
        raise HTTPException(status_code=400, detail="Missing or invalid Identity Card upload.")
    if not income_bytes or len(income_bytes) < 100:
        raise HTTPException(status_code=400, detail="Missing or invalid Income Certificate upload.")

    # Sanitize Form inputs for safe string operations
    cat_str = str(user_category.default if hasattr(user_category, "default") else user_category) if user_category else "OBC"
    area_str = str(residence_area.default if hasattr(residence_area, "default") else residence_area) if residence_area else "Rural"
    scheme_str = str(scheme_id.default if hasattr(scheme_id, "default") else scheme_id) if scheme_id else ""
    raw_fam = str(family_id.default if hasattr(family_id, "default") else family_id) if family_id else ""
    fam_str = raw_fam if raw_fam and raw_fam.strip() not in ("None", "DIRECT_MODE", "") else f"UP-DIR-{datetime.now().strftime('%Y%m%d%H%M')}"
    lang_str = str(target_lang.default if hasattr(target_lang, "default") else target_lang) if target_lang else "hi"

    # Step 1: Privacy Masking & Quality Pre-Processing (100% In-Memory)
    id_masked_bytes = mask_id_card_privacy(id_bytes)
    id_blur_score, id_is_blurry = detect_blur(id_bytes)
    income_blur_score, income_is_blurry = detect_blur(income_bytes)
    income_deskewed_bytes, deskew_angle = enhance_and_deskew_scan(income_bytes)

    # Portal compression guaranteeing <= 100 KB
    comp_id_bytes, orig_id_kb, comp_id_kb, id_ready = compress_for_portal(id_masked_bytes, max_kb=100)
    comp_inc_bytes, orig_inc_kb, comp_inc_kb, inc_ready = compress_for_portal(income_deskewed_bytes, max_kb=100)

    id_data_url = f"data:image/png;base64,{base64.b64encode(id_masked_bytes).decode('ascii')}"

    # Step 2: Strict Live Neural OCR Extraction (Gemini 2.5 Flash on v1beta)
    if not extractor.is_available():
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not configured on server. Live multimodal extraction requires an active API key.",
        )

    try:
        id_data = extractor.extract_identity_card(id_masked_bytes)
        inc_data = extractor.extract_income_certificate(income_deskewed_bytes)
    except Exception as ocr_err:
        raise HTTPException(
            status_code=502,
            detail=f"Live Multimodal Document OCR failed: {str(ocr_err)}. Please verify that uploaded image files are clear, valid scans.",
        )

    hw_data = None
    if hw_bytes and len(hw_bytes) > 0:
        try:
            hw_data = extractor.extract_handwritten_form(hw_bytes).model_dump()
        except Exception as hw_err:
            hw_data = {"error": f"Handwritten slip OCR failed: {str(hw_err)}"}

    supp_data = None
    if supp_bytes and len(supp_bytes) > 0:
        try:
            supp_data = extractor.extract_supporting_doc(supp_bytes).model_dump()
        except Exception as sp_err:
            supp_data = {"error": f"Supporting document OCR failed: {str(sp_err)}"}

    # Step 3: Pure Deterministic Symbolic Rule Engine
    audit_date = date(2026, 11, 19)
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
    )

    # Step 4: Vernacular Advisory & Speech Generation
    sample_alert = (
        "Zero-Rejection Audit Complete: All citizen credentials verified. Ready for 1-click submission."
        if audit_res.overall_status == "APPLICATION_READY"
        else f"Rejection risks detected with score {audit_res.readiness_score}/100. Please review discrepancies before submitting."
    )
    if audit_res.document_checks:
        critical_fails = [c for c in audit_res.document_checks if not c.passed and c.severity == "CRITICAL"]
        if critical_fails:
            sample_alert = " ".join([c.message_en for c in critical_fails])

    adv = bhashini.process_vernacular_advisory(sample_alert, target_lang=lang_str)
    audio_data_url = None
    if adv.get("audio_bytes"):
        mime = adv.get("audio_mime") or adv.get("mime_type") or "audio/mpeg"
        b64_audio = base64.b64encode(adv["audio_bytes"]).decode("ascii")
        audio_data_url = f"data:{mime};base64,{b64_audio}"

    preprocessor_metrics = {
        "id_blur_score": round(id_blur_score, 1),
        "id_is_blurry": id_is_blurry,
        "id_masked_data_url": id_data_url,
        "id_size_kb": comp_id_kb,
        "id_orig_size_kb": orig_id_kb,
        "id_under_100kb": comp_id_kb <= 100.0,
        "income_blur_score": round(income_blur_score, 1),
        "income_deskew_angle": deskew_angle,
        "income_size_kb": comp_inc_kb,
        "income_orig_size_kb": orig_inc_kb,
        "income_under_100kb": comp_inc_kb <= 100.0,
        "portal_compression_ready": (comp_id_kb <= 100.0 and comp_inc_kb <= 100.0),
        "privacy_masked_zone": "Lower band (70%-88% height) masked before API transmission",
    }

    # Dynamic check message and fix guidance localization
    audit_dict = audit_res.model_dump()
    if lang_str and lang_str != "en":
        for check in audit_dict.get("document_checks", []):
            if not check.get("passed"):
                m_en = check.get("message_en", "")
                f_en = check.get("fix_en", "")
                l_en = check.get("label", "")
                check["message_localized"] = _translate_str(m_en, lang_str)
                check["fix_localized"] = _translate_str(f_en, lang_str)
                check["label_localized"] = _translate_str(l_en, lang_str)
            else:
                check["message_localized"] = check.get("message_en")
                check["fix_localized"] = check.get("fix_en")
                check["label_localized"] = check.get("label")

    return {
        "success": True,
        "audit_result": audit_dict,
        "id_extraction": id_data.model_dump(),
        "income_extraction": inc_data.model_dump(),
        "preprocessor_metrics": preprocessor_metrics,
        "vernacular_advisory": {
            "translated_text": adv.get("translated_text", sample_alert),
            "audio_data_url": audio_data_url,
            "mime_type": adv.get("audio_mime") or adv.get("mime_type") or "audio/mpeg",
            "provider": adv.get("tts_provider", "Unavailable"),
            "target_lang": target_lang,
            "is_rtl": is_rtl_language(target_lang),
        },
        "handwritten_data": hw_data,
        "supporting_doc_data": supp_data,
        "family_id": fam_str,
        "timestamp_iso": datetime.now().isoformat(),
    }


@app.post("/api/chat")
async def chat_with_sathi(req: ChatRequest):
    """
    Multi-turn Conversational Sathi Assistant:
    Grounded in active UP scheme rules (rules/up_schemes.json), audit result, and Family ID context.
    Returns plain-language vernacular guidance + synthesized voice audio.
    """
    ans = bhashini.explain_fine_print_conversational(
        citizen_query=req.query,
        audit_result=req.audit_result,
        household_data=req.household_data,
        target_lang=req.target_lang,
    )

    if isinstance(ans, dict):
        reply_text = ans.get("reply_text") or ans.get("reply") or str(ans)
        audio_bytes = ans.get("audio_bytes")
        audio_mime = ans.get("audio_mime_type") or "audio/mpeg"
        provider = ans.get("provider", "Sathi")
    else:
        reply_text = str(ans)
        audio_bytes, provider, audio_mime = bhashini.synthesize_speech(reply_text, req.target_lang)

    audio_data_url = None
    if audio_bytes:
        mime = audio_mime or "audio/mpeg"
        b64_audio = base64.b64encode(audio_bytes).decode("ascii")
        audio_data_url = f"data:{mime};base64,{b64_audio}"

    return {
        "reply": reply_text,
        "audio_data_url": audio_data_url,
        "mime_type": audio_mime or "audio/mpeg",
        "provider": provider,
        "target_lang": req.target_lang,
        "is_rtl": is_rtl_language(req.target_lang),
    }


@app.post("/api/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(...),
    target_lang: str = Form("hi"),
):
    """Transcribe spoken citizen vernacular audio (Awadhi, Bhojpuri, Hindi, Urdu) via Gemini 2.5 Flash."""
    audio_bytes = await audio.read()
    mime_type = audio.content_type or "audio/wav"
    try:
        text = extractor.transcribe_vernacular_audio(audio_bytes, mime_type=mime_type)
        return {"success": True, "transcription": text}
    except Exception as exc:
        return {"success": False, "error": str(exc), "transcription": ""}


@app.post("/api/file")
async def file_application_on_edistrict(req: FileApplicationRequest):
    """
    Simulated e-District 1-Click Application Filing:
    STRICT POLICY: Refuses submission unless audit_result.overall_status == 'APPLICATION_READY'.
    """
    overall_status = req.audit_result.get("overall_status")
    if overall_status != "APPLICATION_READY":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot file application: Current audit status is '{overall_status}'. Discrepancies must be resolved first.",
        )

    # Generate deterministic tracking ID based on timestamp
    now = datetime.now()
    tracking_id = f"UP-2026-EDIST-{now.strftime('%m%d%H%M%S')}"

    # Vernacular confirmation advisory
    citizen_name = req.applicant_data.get("full_name") or req.audit_result.get("extracted_summary", {}).get("id_name", "Applicant")
    confirmation_en = (
        f"Congratulations {citizen_name}! Your application for {req.scheme_name} has been successfully submitted "
        f"to the Government of Uttar Pradesh e-District Portal. Your official tracking number is {tracking_id}. "
        f"You can now download your signed Application Form and Acknowledgement Receipt."
    )
    adv = bhashini.process_vernacular_advisory(confirmation_en, target_lang=req.target_lang)
    audio_data_url = None
    if adv.get("audio_bytes"):
        mime = adv.get("audio_mime") or adv.get("mime_type") or "audio/mpeg"
        b64_audio = base64.b64encode(adv["audio_bytes"]).decode("ascii")
        audio_data_url = f"data:{mime};base64,{b64_audio}"

    return {
        "success": True,
        "tracking_id": tracking_id,
        "filed_at_iso": now.isoformat(),
        "confirmation_text": adv.get("translated_text", confirmation_en),
        "audio_data_url": audio_data_url,
        "status": "SUBMITTED_SUCCESSFULLY",
    }


def _build_dummy_passing_audit():
    """Helper to build a clean passing audit for direct GET /api/pdf tests."""
    from src.rule_engine import audit_citizen_application
    id_doc = IdentityDocData(
        full_name="Ramesh Kumar",
        date_of_birth_iso="2004-06-15",
        gender="Male",
        state="Uttar Pradesh",
        district="Lucknow",
    )
    inc_doc = IncomeCertData(
        applicant_name="Ramesh Kumar",
        annual_income_inr=185000,
        issue_date_iso="2026-07-15",
        issuing_state="Uttar Pradesh",
        issuing_authority="Tehsildar, Sadar Lucknow",
    )
    return audit_citizen_application(id_doc=id_doc, income_doc=inc_doc, user_category="OBC")


@app.get("/api/pdf/application")
@app.post("/api/pdf/application")
async def download_scheme_application_pdf(
    tracking_id: str = Query("UP-2026-APP-781920"),
    family_id: str = Query("UP-FID-2026-881942"),
    scheme_name: str = Query("UP Post-Matric Scholarship (OBC)"),
):
    """Download official Pre-Filled Uttar Pradesh Welfare Scheme Application Form PDF."""
    audit_res = _build_dummy_passing_audit()
    applicant_data = {
        "full_name": "Ramesh Kumar",
        "date_of_birth_iso": "2004-06-15",
        "gender": "Male",
        "user_category": "OBC",
        "residence_area": "Rural",
        "state": "Uttar Pradesh",
        "district": "Lucknow",
        "family_id": family_id,
        "tracking_id": tracking_id,
    }
    scheme_info = {
        "scheme_name": scheme_name,
        "department": "Backward Classes Welfare Department, Uttar Pradesh",
    }
    pdf_bytes = generate_scheme_application_pdf(
        applicant_data=applicant_data,
        scheme_info=scheme_info,
        audit_result=audit_res,
        tracking_id=tracking_id,
        family_id=family_id,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=UP_Application_{tracking_id}.pdf"},
    )


@app.get("/api/pdf/receipt")
@app.post("/api/pdf/receipt")
async def download_edistrict_receipt_pdf(
    tracking_id: str = Query("UP-2026-EDIST-9182740"),
    family_id: str = Query("UP-FID-2026-881942"),
    scheme_name: str = Query("UP Post-Matric Scholarship (OBC)"),
    applicant_name: str = Query("Ramesh Kumar"),
):
    """Download official Uttar Pradesh e-District Acknowledgement Receipt (Pawati Raseed) PDF."""
    audit_res = _build_dummy_passing_audit()
    applicant_data = {
        "full_name": applicant_name,
        "family_id": family_id,
        "tracking_id": tracking_id,
        "district": "Lucknow",
    }
    pdf_bytes = generate_edistrict_receipt_pdf(
        applicant_data=applicant_data,
        scheme_name=scheme_name,
        audit_result=audit_res,
        tracking_id=tracking_id,
        family_id=family_id,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=UP_Receipt_{tracking_id}.pdf"},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
