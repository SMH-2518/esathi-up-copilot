"""Neural Layer: Hybrid Multimodal OCR & Audio Transcription.

Strict Neuro-Symbolic Separation:
- Local Tesseract-OCR (eng+hin) runs 100% in RAM first to capture raw OCR text.
- Primary structured extraction uses Gemini Vision (gemini-3.5-flash-lite, fallback gemini-2.5-flash-lite).
- Failover 1: Groq Llama-4 Scout (qwen/qwen3.8-27b) when GROQ_API_KEY is set.
- Failover 2: Deterministic regex extraction from local Tesseract OCR text (marks missing fields None so rule_engine fails closed).
- Sensitive ID numbers (Aadhaar/UID) are intentionally absent from all schemas and prompts.
"""

from __future__ import annotations

import base64
from datetime import datetime
import io
import json
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple, Type, TypeVar

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image, ImageDraw
from pydantic import BaseModel, Field, PrivateAttr
import requests

from src.local_ocr import extract_raw_text_local, is_local_ocr_available, is_tesseract_available

load_dotenv()

PRIMARY_GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_VISION_MODELS = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash")
FALLBACK_GEMINI_MODELS = GEMINI_VISION_MODELS
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"
GROQ_VISION_MODELS = ("meta-llama/llama-4-scout-17b-16e-instruct", "qwen/qwen3.8-27b")
GROQ_TEXT_MODELS = ("openai/gpt-oss-120b", "openai/gpt-oss-20b")


def _model_error_key(provider: str, model_name: str) -> str:
    """Return explicit per-model provider_errors key so one model's 429 never overwrites another."""
    mapping = {
        "gemini-3.5-flash-lite": "gemini_3_5_flash_lite",
        "gemini-3.1-flash-lite": "gemini_3_1_flash_lite",
        "gemini-3.5-flash": "gemini_3_5_flash",
        "gemini-2.5-flash": "gemini_2_5_flash",
        "meta-llama/llama-4-scout-17b-16e-instruct": "groq_llama4_scout",
        "qwen/qwen3.8-27b": "groq_qwen",
    }
    if model_name in mapping:
        return mapping[model_name]
    slug = re.sub(r"[^a-z0-9]+", "_", model_name.lower()).strip("_")
    return f"{provider}_{slug}"


def _prepare_vision_jpeg(image_bytes: bytes, mime_type: str = "image/jpeg", max_width: int = 1200, quality: int = 82) -> Tuple[bytes, str]:
    """Resize image cleanly in RAM to <=1200px wide JPEG q=82 to slash Vision tokens ~50%."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as im:
            if mime_type == "image/jpeg" and image_bytes.startswith(b"\xff\xd8") and im.width <= max_width and len(image_bytes) <= 220 * 1024:
                return image_bytes, "image/jpeg"
            im_rgb = im.convert("RGB")
            if im_rgb.width > max_width:
                new_h = max(1, int(im_rgb.height * (max_width / float(im_rgb.width))))
                im_rgb = im_rgb.resize((max_width, new_h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            im_rgb.save(buf, format="JPEG", quality=quality, optimize=True)
            return buf.getvalue(), "image/jpeg"
    except Exception:
        return image_bytes, mime_type


def _normalize_ifsc_ocr_text(text: str) -> str:
    """Fix common OCR O/0 confusion at position 5 of Indian 11-char IFSC codes (AAAA0BBBBBB)."""
    if not text:
        return text
    return re.sub(r"\b([A-Z]{4})O([A-Z0-9]{6})\b", lambda m: f"{m.group(1)}0{m.group(2)}", text)


def _is_groq_model_unavailable(resp: requests.Response) -> bool:
    if resp.status_code not in (400, 404):
        return False
    low = (resp.text or "").lower()
    return any(tok in low for tok in ("model_not_found", "decommissioned", "does not exist", "not supported"))


class IdentityDocData(BaseModel):
    """Structured extraction schema for Citizen Identity Card (Aadhaar/PAN/Voter/e-Shram)."""
    full_name: str = Field(
        ...,
        description="The full legal name of the card holder as printed on the identity card.",
    )
    date_of_birth_iso: Optional[str] = Field(
        None,
        description="Date of birth in ISO YYYY-MM-DD format (convert DD/MM/YYYY to YYYY-MM-DD).",
    )
    gender: Optional[str] = Field(
        None,
        description="Gender of the individual (e.g., Male, Female, Other).",
    )
    state: Optional[str] = Field(
        None,
        description="State of residence mentioned in the address (e.g., Uttar Pradesh).",
    )
    district: Optional[str] = Field(
        None,
        description="District or city mentioned in the address (e.g., Lucknow).",
    )
    relation_name: Optional[str] = Field(
        None,
        description="Father's, mother's, or spouse's name printed on the card if present.",
    )
    id_number_masked: Optional[str] = Field(
        None,
        description="Masked trailing 4 digits only if printed safely (never output full 12-digit Aadhaar).",
    )
    pan_number: Optional[str] = Field(
        None,
        description="10-character PAN identifier if the uploaded document is a PAN card.",
    )
    category_hint: Optional[str] = Field(
        None,
        description="Social category if mentioned on the ID/card.",
    )
    extraction_confidence: float = Field(
        default=0.95,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 regarding document legibility and extraction.",
    )

    _ocr_provider: str = PrivateAttr(default="")
    _local_ocr: Dict[str, Any] = PrivateAttr(default_factory=dict)


class IncomeCertData(BaseModel):
    """Structured extraction schema for Government Income Certificate."""
    applicant_name: str = Field(
        ...,
        description="Full name of the certificate holder / applicant as printed.",
    )
    annual_income_inr: Optional[int] = Field(
        None,
        description="Total annual family income in Indian Rupees (INR) as an integer (e.g., 185000).",
    )
    issue_date_iso: Optional[str] = Field(
        None,
        description="Date of certificate issuance in ISO YYYY-MM-DD format (convert DD/MM/YYYY to YYYY-MM-DD).",
    )
    issuing_state: Optional[str] = Field(
        None,
        description="State government department issuing the certificate (e.g., Uttar Pradesh).",
    )
    issuing_authority: Optional[str] = Field(
        None,
        description="Designation of issuing officer (e.g., Tehsildar, Sub-Divisional Magistrate).",
    )
    certificate_number: Optional[str] = Field(
        None,
        description="e-District income certificate serial/reference number if visible.",
    )
    tehsil: Optional[str] = Field(
        None,
        description="Tehsil name printed on the e-District income certificate if visible.",
    )
    extraction_confidence: float = Field(
        default=0.95,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 regarding document legibility and extraction.",
    )

    _ocr_provider: str = PrivateAttr(default="")
    _local_ocr: Dict[str, Any] = PrivateAttr(default_factory=dict)


class CasteCertData(BaseModel):
    """Structured extraction schema for e-District Caste / Category / Disability-Exempt Certificate."""
    applicant_name: Optional[str] = Field(None, description="Full name of the certificate holder.")
    caste_category: Optional[str] = Field(None, description="Category classification (OBC, SC, ST, General, EWS).")
    sub_caste: Optional[str] = Field(None, description="Specific caste/sub-caste name as printed.")
    certificate_number: Optional[str] = Field(None, description="e-District certificate serial/reference number.")
    issue_date_iso: Optional[str] = Field(None, description="Issue date in ISO YYYY-MM-DD format.")
    issuing_state: Optional[str] = Field(None, description="Issuing state name (e.g., Uttar Pradesh).")
    issuing_authority: Optional[str] = Field(None, description="Issuing authority title (e.g., Tehsildar).")
    extraction_confidence: float = Field(default=0.95, ge=0.0, le=1.0)

    _ocr_provider: str = PrivateAttr(default="")
    _local_ocr: Dict[str, Any] = PrivateAttr(default_factory=dict)


class AcademicOrSkillData(BaseModel):
    """Structured extraction schema for Marksheets, Fee Receipts, MKSY Stage Proof, Education & Skill Certs."""
    student_or_applicant_name: Optional[str] = Field(None, description="Student or trainee full name.")
    institution_name: Optional[str] = Field(None, description="School, college, university, or training institute.")
    course_or_class: Optional[str] = Field(None, description="Current or passed class, course, degree, or stage.")
    highest_class_passed: Optional[str] = Field(
        None,
        description="Highest school class or degree passed (e.g., Class 8, Class 10, Class 12, Graduate).",
    )
    passed_status: Optional[str] = Field(None, description="Result status such as Pass, Promoted, Completed, Failed.")
    skill_certificate_number: Optional[str] = Field(None, description="Skill/RSETI/PMKVY/ITI certificate number if present.")
    otr_number: Optional[str] = Field(None, description="UP Scholarship OTR registration number if printed.")
    application_mode: Optional[str] = Field(None, description="Application mode if printed (e.g., Fresh, Renewal).")
    fee_amount_inr: Optional[int] = Field(None, description="Annual tuition/course fee paid in INR if fee receipt.")
    issuing_body: Optional[str] = Field(None, description="Board, university, or skill council (UPMSP, CBSE, RSETI, NCVT).")
    bank_ifsc: Optional[str] = Field(None, description="Bank branch IFSC code if printed on the fee slip.")
    notes: Optional[str] = Field(None, description="Key academic/fee/immunization/enrollment remarks.")
    extraction_confidence: float = Field(default=0.95, ge=0.0, le=1.0)

    _ocr_provider: str = PrivateAttr(default="")
    _local_ocr: Dict[str, Any] = PrivateAttr(default_factory=dict)


class VitalOrMedicalData(BaseModel):
    """Structured extraction schema for Birth, Death, UDID/Disability, FIR/Postmortem, or Remarriage Certs."""
    subject_name: Optional[str] = Field(None, description="Full name of the citizen, child, widow/applicant, or deceased person.")
    relation_or_spouse_name: Optional[str] = Field(None, description="Spouse, father, or claimant name if printed.")
    document_subtype: Optional[str] = Field(
        None,
        description="Document subtype (e.g., Birth Certificate, Death Certificate, UDID Disability Certificate, FIR / Post-Mortem Report).",
    )
    event_date_iso: Optional[str] = Field(
        None,
        description="Date of birth, death, marriage, or certificate issue date in ISO YYYY-MM-DD format.",
    )
    accident_date_iso: Optional[str] = Field(
        None,
        description="Date of accident/incident (if FIR, postmortem, or accident claim document) in ISO YYYY-MM-DD format.",
    )
    disability_percent: Optional[int] = Field(
        None,
        description="Disability percentage as integer (e.g., 40, 60, 80) if Disability/UDID certificate.",
    )
    is_leprosy_cured: Optional[bool] = Field(
        None,
        description="True if certificate explicitly states Leprosy / Kushtharog cured.",
    )
    registration_or_udid_number: Optional[str] = Field(
        None,
        description="UDID number, CRS registration number, or FIR number.",
    )
    issuing_authority: Optional[str] = Field(None, description="Hospital, CMO, Gram Panchayat, Nagar Nigam, or Police Station.")
    notes: Optional[str] = Field(None, description="Relevant clinical or vital remarks.")
    extraction_confidence: float = Field(default=0.95, ge=0.0, le=1.0)

    _ocr_provider: str = PrivateAttr(default="")
    _local_ocr: Dict[str, Any] = PrivateAttr(default_factory=dict)


class LandOrBusinessData(BaseModel):
    """Structured extraction schema for Khatauni RoR, Trade Certs, CM-YUVA Project Report, and Affidavits."""
    applicant_or_khatedar_name: Optional[str] = Field(
        None,
        description="Name of the farmer/khatedar, artisan, or entrepreneur as printed.",
    )
    document_subtype: Optional[str] = Field(
        None,
        description="Subtype (e.g., Khatauni RoR, Traditional Trade Certificate, Detailed Project Report, Notarized Affidavit).",
    )
    khata_number: Optional[str] = Field(None, description="Khata number from Khatauni if present.")
    gata_khasra_number: Optional[str] = Field(None, description="Gata/Khasra plot number if present.")
    land_area_hectares: Optional[float] = Field(None, description="Recorded agricultural land area in hectares if present.")
    district: Optional[str] = Field(None, description="District printed on the record.")
    tehsil: Optional[str] = Field(None, description="Tehsil or village/gram panchayat printed on the record.")
    trade_name: Optional[str] = Field(
        None,
        description="Artisan trade or craft name (e.g., Carpenter, Tailor, Potter, Electrician, Barber) if trade/craft certificate.",
    )
    project_cost_inr: Optional[int] = Field(None, description="Proposed enterprise project cost in INR if project report.")
    declared_scheme: Optional[str] = Field(None, description="Welfare scheme name referenced.")
    summary_notes: Optional[str] = Field(None, description="Summary remarks from land record, DPR, or affidavit.")
    extraction_confidence: float = Field(default=0.95, ge=0.0, le=1.0)

    _ocr_provider: str = PrivateAttr(default="")
    _local_ocr: Dict[str, Any] = PrivateAttr(default_factory=dict)


class BankOrPhotoData(BaseModel):
    """Structured extraction schema for Bank Passbook / Cancelled Cheque or Passport Photo pre-flight."""
    account_holder_name: Optional[str] = Field(None, description="Name of bank account holder printed on passbook/cheque.")
    bank_name: Optional[str] = Field(None, description="Bank name and branch name.")
    bank_ifsc: Optional[str] = Field(None, description="11-character IFSC code (e.g., SBIN0001234).")
    account_last4: Optional[str] = Field(None, description="Only last 4 digits of bank account if visible (masked privacy).")
    is_dbt_seeded: Optional[bool] = Field(None, description="True if NPCI/Aadhaar DBT seeding endorsement is noted.")
    is_photo_or_signature: bool = Field(default=False, description="True if slot is a photo/signature image.")
    image_width: Optional[int] = Field(None, description="Width in pixels for photo/signature slots.")
    image_height: Optional[int] = Field(None, description="Height in pixels for photo/signature slots.")
    size_kb: Optional[float] = Field(None, description="Image payload size in KB.")
    extraction_confidence: float = Field(default=0.95, ge=0.0, le=1.0)

    _ocr_provider: str = PrivateAttr(default="")
    _local_ocr: Dict[str, Any] = PrivateAttr(default_factory=dict)


class HandwrittenFormData(BaseModel):
    """Structured extraction schema for handwritten / stamped enrollment and fee verification slips."""
    institution_name: Optional[str] = Field(
        None,
        description="Name of the educational institution, college, or university.",
    )
    course_name: Optional[str] = Field(
        None,
        description="Course, degree, and semester or academic year enrolled (e.g., B.A. 2nd Year).",
    )
    bank_ifsc: Optional[str] = Field(
        None,
        description="Bank branch IFSC code designated for Direct Benefit Transfer (DBT) scholarship disbursement.",
    )
    declared_scheme: Optional[str] = Field(
        None,
        description="Welfare scheme cited on the document (e.g., UP Post-Matric Scholarship).",
    )
    handwritten_notes: Optional[str] = Field(
        None,
        description="Any handwritten officer notes, principal endorsements, or fee verification remarks.",
    )
    extraction_confidence: float = Field(
        default=0.95,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 regarding handwritten legibility.",
    )

    _ocr_provider: str = PrivateAttr(default="")
    _local_ocr: Dict[str, Any] = PrivateAttr(default_factory=dict)


class SupportingDocData(BaseModel):
    """Structured extraction schema for additional supporting credentials (Caste, Domicile, Passbook)."""
    document_type: str = Field(
        ...,
        description="Type of document (e.g., Caste Certificate, Domicile Certificate, Bank Passbook, Ration Card).",
    )
    holder_name: Optional[str] = Field(
        None,
        description="Full legal name of the beneficiary or credential holder.",
    )
    issuing_authority: Optional[str] = Field(
        None,
        description="Issuing department, tehsildar/officer title, or bank branch.",
    )
    reference_number: Optional[str] = Field(
        None,
        description="Certificate number, registration ID, or account/IFSC identifier.",
    )
    category_or_classification: Optional[str] = Field(
        None,
        description="Caste category (OBC/SC/ST/General), domicile state, or eligibility classification.",
    )
    summary_notes: Optional[str] = Field(
        None,
        description="Official remarks, validity statements, or endorsement notes.",
    )
    extraction_confidence: float = Field(
        default=0.95,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 regarding document legibility.",
    )

    _ocr_provider: str = PrivateAttr(default="")
    _local_ocr: Dict[str, Any] = PrivateAttr(default_factory=dict)


T = TypeVar("T", bound=BaseModel)


def _normalize_date_to_iso(raw: str) -> Optional[str]:
    """Convert DD/MM/YYYY, DD-MM-YYYY, or YYYY-MM-DD into strict ISO YYYY-MM-DD."""
    cleaned = raw.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(cleaned, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _is_failed_precondition(err: Exception) -> bool:
    s = str(err).upper()
    return "FAILED_PRECONDITION" in s


def _is_retryable_or_failover(err: Exception) -> bool:
    s = str(err).upper()
    return any(
        tok in s
        for tok in (
            "FAILED_PRECONDITION",
            "RESOURCE_EXHAUSTED",
            "429",
            "503",
            "UNAVAILABLE",
            "NOT_FOUND",
            "404",
        )
    )


def _parse_local_ocr_regex(raw_text: str, doc_kind: str) -> BaseModel:
    """Deterministic zero-LLM regex parser over local Tesseract OCR text.

    Leaves unparsed fields as None (or empty string for required name) so
    rule_engine.py still fails closed rather than inventing data.
    """
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", raw_text or "")
    # OCR commonly emits the English/bilingual table label and value on successive lines.
    text = re.sub(
        r"(?im)^(Applicant\s*Name|Student\s*Name|Account\s*Holder\s*Name|Issue\s*Date)"
        r"[ \t]*(?:/[ \t\u0900-\u097f]*)?[ \t]*\r?\n", r"\1: ", text,
    )
    low = text.lower()

    if doc_kind in ("id_card", "identity"):
        name_match = re.search(
            r"(?:Full\s*Name|Name|Holder)\s*[:\-]\s*([A-Za-z][A-Za-z .'-]{1,60})",
            text,
            re.IGNORECASE,
        )
        dob_match = re.search(
            r"(?:D\.?[O0]\.?B\.?|Date\s*of\s*Birth|Birth)\s*[:\-]?\s*(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})",
            text,
            re.IGNORECASE,
        )
        gender_match = re.search(r"\b(Male|Female|Transgender|Other)\b", text, re.IGNORECASE)
        dist_match = re.search(
            r"(?:District|Dist\.?)\s*[:\-]\s*([A-Za-z][A-Za-z ]{1,35})",
            text,
            re.IGNORECASE,
        )
        pan_match = re.search(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b", text)
        state = "Uttar Pradesh" if re.search(r"\buttar[\s|<>-]*pradesh\b|\bu\.?p\.?\b|उत्तर\s*प्रदेश", low) else None
        return IdentityDocData(
            full_name=name_match.group(1).strip().splitlines()[0] if name_match else "",
            date_of_birth_iso=_normalize_date_to_iso(dob_match.group(1)) if dob_match else None,
            gender=gender_match.group(1).capitalize() if gender_match else None,
            state=state,
            district=dist_match.group(1).strip().splitlines()[0] if dist_match else None,
            pan_number=pan_match.group(1) if pan_match else None,
            extraction_confidence=0.55,
        )

    if doc_kind == "income_cert":
        # RapidOCR can read the bilingual suffix as "ApplicantName/3".
        # Match the following value line, without treating another field as a name.
        table_name = re.search(
            r"(?im)^Applicant[ \t]*Name[ \t]*/[^\r\n]*\r?\n"
            r"(?!Father\b|Guardian\b|Address\b|District\b|Annual\b|Issue\b)"
            r"([A-Za-z\u0900-\u097f][A-Za-z\u0900-\u097f .'’\-]{1,60})[ \t]*\r?$", text,
        )
        # Certificates also identify the applicant in the attestation above the table.
        name_match = table_name or re.search(
            r"(?:certif(?:ies|ied)\s+that|किया\s+जाता\s+है\s+कि)\s+"
            r"([A-Za-z][A-Za-z .'-]{1,60}?)(?=\s*[,(\n])", text, re.IGNORECASE,
        ) or re.search(
            r"(?:Applicant\s*Name|Applicant|Name|Shri|Smt\.?|Km\.?)\s*[:\-]\s*([A-Za-z][A-Za-z .'-]{1,60})",
            text,
            re.IGNORECASE,
        )
        income_match = re.search(
            r"(?:Annual\s*(?:Family\s*)?Income|Total\s*Income|Income)\s*[:\-]?\s*(?:Rs\.?|INR|₹)?\s*([\d,]{3,10})",
            text,
            re.IGNORECASE,
        )
        if not income_match:
            income_match = re.search(r"(?:Rs\.?|INR\.?|₹)\s*([\d,]{4,10})", text, re.IGNORECASE)
        issue_match = re.search(
            r"(?:Issue\s*Date|Date\s*of\s*Issue|Issued\s*(?:On|Date)?)\s*[:\-]?\s*(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})",
            text,
            re.IGNORECASE,
        )
        if not issue_match:
            issue_match = re.search(
                r"(?:Issue\s*Date|जारी\s*दिनांक)[^A-Za-z0-9\r\n]{0,18}\s*"
                r"(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})", text, re.IGNORECASE,
            )
        if not issue_match:
            # A box-based engine may read the bilingual header and date as separate lines.
            issue_match = re.search(
                r"(?im)^Issue[ \t]*Date[ \t]*/[^\r\n]*\r?\n[ \t]*"
                r"(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})\b", text,
            )
        auth_match = re.search(
            r"(Tehsildar[^\n\r]{0,50}|Sub-Divisional Magistrate[^\n\r]{0,50})",
            text,
            re.IGNORECASE,
        )
        income_val: Optional[int] = None
        if income_match:
            digits = income_match.group(1).replace(",", "").strip()
            if digits.isdigit():
                income_val = int(digits)
        issuing_state = "Uttar Pradesh" if ("uttar pradesh" in low or "edistrict.up" in low) else None
        return IncomeCertData(
            applicant_name=name_match.group(1).strip().splitlines()[0] if name_match else "",
            annual_income_inr=income_val,
            issue_date_iso=_normalize_date_to_iso(issue_match.group(1)) if issue_match else None,
            issuing_state=issuing_state,
            issuing_authority=auth_match.group(1).strip() if auth_match else None,
            extraction_confidence=0.55,
        )

    if doc_kind == "handwritten":
        ifsc_match = re.search(r"\b([A-Z]{4}0[A-Z0-9]{6})\b", text)
        inst_match = re.search(
            r"(?:College|Institute|University|School)\s*[:\-]?\s*([A-Za-z0-9 .,&'-]{3,60})",
            text,
            re.IGNORECASE,
        )
        course_match = re.search(
            r"(?:Course|Class|Semester|Degree)\s*[:\-]\s*([A-Za-z0-9 .,&'-]{2,40})",
            text,
            re.IGNORECASE,
        )
        return HandwrittenFormData(
            institution_name=inst_match.group(1).strip().splitlines()[0] if inst_match else None,
            course_name=course_match.group(1).strip().splitlines()[0] if course_match else None,
            bank_ifsc=ifsc_match.group(1) if ifsc_match else None,
            declared_scheme="UP Post-Matric Scholarship" if "scholarship" in low else None,
            handwritten_notes=text[:240],
            extraction_confidence=0.5,
        )

    if doc_kind == "caste_cert":
        name_match = re.search(
            r"(?:Applicant\s*Name|Holder|Name)\s*[:\-]\s*([A-Za-z][A-Za-z .'-]{1,60})",
            text,
            re.IGNORECASE,
        )
        cat_match = re.search(r"\b(OBC|SC|ST|General|EWS)\b", text, re.IGNORECASE)
        cert_match = re.search(r"(?:Cert(?:ificate)?\s*(?:No\.?|Number)|Ref)\s*[:\-]?\s*([A-Z0-9/-]{5,30})", text, re.IGNORECASE)
        issue_match = re.search(r"(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})", text)
        return CasteCertData(
            applicant_name=name_match.group(1).strip().splitlines()[0] if name_match else None,
            caste_category=cat_match.group(1).upper() if cat_match else None,
            certificate_number=cert_match.group(1).strip() if cert_match else None,
            issue_date_iso=_normalize_date_to_iso(issue_match.group(1)) if issue_match else None,
            issuing_state="Uttar Pradesh" if ("uttar pradesh" in low or "edistrict.up" in low) else None,
            extraction_confidence=0.5,
        )

    if doc_kind == "academic_or_skill":
        name_match = re.search(r"(?:Student|Applicant|Name)\s*[:\-]\s*([A-Za-z][A-Za-z .'-]{1,60})", text, re.IGNORECASE)
        ifsc_match = re.search(r"\b([A-Z]{4}0[A-Z0-9]{6})\b", text)
        inst_match = re.search(r"(?:College|Institute|University|School)\s*[:\-]?\s*([A-Za-z0-9 .,&'-]{3,60})", text, re.IGNORECASE)
        cls_match = re.search(r"\b(Class\s*(?:8|9|10|11|12)|8th|10th|12th|B\.?A\.?|B\.?Sc\.?|B\.?Tech|M\.?A\.?|Polytechnic|ITI)\b", text, re.IGNORECASE)
        pass_match = re.search(r"\b(Passed|Pass|Promoted|Completed|Fail(?:ed)?)\b", text, re.IGNORECASE)
        cert_match = re.search(r"(?:Skill|RSETI|PMKVY|Cert(?:ificate)?)\s*(?:No\.?|ID)?\s*[:\-]?\s*([A-Z0-9/-]{4,30})", text, re.IGNORECASE)
        return AcademicOrSkillData(
            student_or_applicant_name=name_match.group(1).strip().splitlines()[0] if name_match else None,
            institution_name=inst_match.group(1).strip().splitlines()[0] if inst_match else None,
            course_or_class=cls_match.group(1).strip() if cls_match else None,
            highest_class_passed=cls_match.group(1).strip() if cls_match else None,
            passed_status=pass_match.group(1).capitalize() if pass_match else None,
            skill_certificate_number=cert_match.group(1).strip() if cert_match else None,
            bank_ifsc=ifsc_match.group(1) if ifsc_match else None,
            notes=text[:200],
            extraction_confidence=0.5,
        )

    if doc_kind == "vital_or_medical":
        name_match = re.search(r"(?:Name|Subject|Widow|Child|Deceased)\s*[:\-]\s*([A-Za-z][A-Za-z .'-]{1,60})", text, re.IGNORECASE)
        pct_match = re.search(r"(\d{1,3})\s*%", text)
        date_matches = re.findall(r"\b(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})\b", text)
        acc_match = re.search(r"(?:Accident|Incident|DOD|Death)\s*(?:Date)?\s*[:\-]?\s*(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})", text, re.IGNORECASE)
        subtype = "Disability Certificate" if ("disability" in low or "udid" in low or "divyang" in low) else (
            "Death Certificate" if "death" in low else (
                "Birth Certificate" if "birth" in low else (
                    "FIR / Post-Mortem Report" if ("fir" in low or "post" in low or "accident" in low) else "Vital Certificate"
                )
            )
        )
        return VitalOrMedicalData(
            subject_name=name_match.group(1).strip().splitlines()[0] if name_match else None,
            document_subtype=subtype,
            event_date_iso=_normalize_date_to_iso(date_matches[0]) if date_matches else None,
            accident_date_iso=_normalize_date_to_iso(acc_match.group(1)) if acc_match else None,
            disability_percent=int(pct_match.group(1)) if pct_match and int(pct_match.group(1)) <= 100 else None,
            is_leprosy_cured=("leprosy" in low or "kushtha" in low),
            notes=text[:200],
            extraction_confidence=0.5,
        )

    if doc_kind == "land_or_business":
        name_match = re.search(
            r"(?:खातेदार\s*का\s*नाम|खातेदार|Khatedar(?:\s*Name)?|Landholder|Applicant|Artisan|Name|Entrepreneur)\s*[:\-]\s*([^\n\r,;]{2,60})",
            text,
            re.IGNORECASE,
        )
        khata_match = re.search(r"(?:खाता\s*संख्या|Khata\s*(?:No\.?)?)\s*[:\-]?\s*([A-Za-z0-9/-]{1,20})", text, re.IGNORECASE)
        gata_match = re.search(r"(?:खसरा|गाटा|Gata|Khasra)\s*(?:संख्या|No\.?)?\s*[:\-]?\s*([A-Za-z0-9/-]{1,25})", text, re.IGNORECASE)
        area_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:हेक्टेयर|हे\.|hectares?|ha\b)", text, re.IGNORECASE)
        trade_match = re.search(r"(?:Trade|Craft|Skill|Artisan)\s*[:\-]\s*([A-Za-z][A-Za-z &-]{2,40})", text, re.IGNORECASE)
        cost_match = re.search(r"(?:Project\s*Cost|Capital|Outlay)\s*[:\-]?\s*(?:Rs\.?|INR)?\s*([\d,]{4,10})", text, re.IGNORECASE)
        return LandOrBusinessData(
            applicant_or_khatedar_name=name_match.group(1).strip().splitlines()[0] if name_match else None,
            document_subtype="Khatauni RoR (Bhulekh UP)" if ("khatauni" in low or "खतौनी" in text or khata_match or gata_match) else None,
            khata_number=khata_match.group(1).strip() if khata_match else None,
            gata_khasra_number=gata_match.group(1).strip() if gata_match else None,
            land_area_hectares=float(area_match.group(1)) if area_match else None,
            trade_name=trade_match.group(1).strip().splitlines()[0] if trade_match else None,
            project_cost_inr=int(cost_match.group(1).replace(",", "")) if cost_match else None,
            summary_notes=text[:200],
            extraction_confidence=0.5,
        )

    if doc_kind == "bank_or_photo":
        name_match = re.search(r"(?:खाताधारक|Account\s*Holder(?:\s*Name)?|Holder|Name)[ \t]*[:|\-][ \t]*"
                               r"([^\n\r,;|+:]{2,60})", text, re.IGNORECASE)
        ifsc_match = re.search(r"\b([A-Z]{4}0[A-Z0-9]{6})\b", text)
        # IFSC position five is always a zero. Only correct an O beside an explicit IFSC label.
        ifsc = ifsc_match.group(1) if ifsc_match else None
        if not ifsc:
            labelled = re.search(r"(?:IFSC|FSC)\s*(?:Code)?(?:/[^\n]*)?[\s:.-]*([A-Z]{4})O([A-Z0-9]{6})\b", text)
            if labelled:
                ifsc = labelled[1] + "0" + labelled[2]
        bank_match = re.search(r"(?:Bank\s*(?:Name)?|बैंक)\s*[:\-]\s*([^\n\r]{3,60})", text, re.IGNORECASE)
        acct_match = re.search(r"(?:Last\s*4|ACCT-SPECIMEN|Account\s*(?:No\.?|Number)|खाता\s*संख्या)"
                               r"\s*[:\-]?\s*[A-Za-z0-9X*-]*?(\d{4})\b", text, re.IGNORECASE)
        return BankOrPhotoData(
            account_holder_name=name_match.group(1).strip().splitlines()[0] if name_match else None,
            bank_name=bank_match.group(1).strip().splitlines()[0] if bank_match else None,
            bank_ifsc=ifsc,
            account_last4=acct_match.group(1) if acct_match else None,
            is_dbt_seeded=("dbt" in low or "npci" in low),
            extraction_confidence=0.5,
        )

    # supporting (legacy)
    doc_type = "Supporting Document"
    if "caste" in low:
        doc_type = "Caste Certificate"
    elif "domicile" in low or "niwas" in low:
        doc_type = "Domicile Certificate"
    elif "passbook" in low or "ifsc" in low or "bank" in low:
        doc_type = "Bank Passbook"
    elif "ration" in low:
        doc_type = "Ration Card"

    holder_match = re.search(
        r"(?:Holder|Name|Applicant)\s*[:\-]\s*([A-Za-z][A-Za-z .'-]{1,60})",
        text,
        re.IGNORECASE,
    )
    cat_match = re.search(r"\b(OBC|SC|ST|General|EWS)\b", text, re.IGNORECASE)
    return SupportingDocData(
        document_type=doc_type,
        holder_name=holder_match.group(1).strip().splitlines()[0] if holder_match else None,
        category_or_classification=cat_match.group(1).upper() if cat_match else None,
        summary_notes=text[:240],
        extraction_confidence=0.5,
    )


def _compact_schema_hint(schema: Type[BaseModel]) -> str:
    """Build a compact ~60-token schema specification instead of verbose Pydantic JSON Schema."""
    fields_desc = []
    for fname, finfo in schema.model_fields.items():
        ann = getattr(finfo.annotation, "__name__", str(finfo.annotation)).replace("typing.", "")
        desc = (finfo.description or "").strip()
        fields_desc.append(f"- {fname} ({ann}): {desc}" if desc else f"- {fname} ({ann})")
    return "\n".join(fields_desc)


def _clean_json_text(raw: str) -> str:
    """Strip accidental <think>...</think> blocks or markdown fences from model JSON output."""
    text = (raw or "").strip()
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE).strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


class DocumentExtractor:
    """Hybrid multimodal extractor and speech transcriber.

    Pipeline:
    1. Local Tesseract-OCR (eng+hin) in RAM.
    2. Primary Vision (Gemini 3.5 Flash-Lite -> 2.5 Flash, or Groq Qwen3.8-27B if OCR_PRIMARY_PROVIDER=groq).
    3. Automatic cross-provider failover on FAILED_PRECONDITION / 429 / 503 / 404.
    4. Local Tesseract regex fallback when readable text (>= 25 chars) was extracted.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        groq_api_key: Optional[str] = None,
        proxy_url: Optional[str] = None,
        primary_provider: Optional[str] = None,
    ):
        self.api_key = (
            api_key.strip()
            if api_key is not None
            else os.getenv("GEMINI_API_KEY", "").strip()
        )
        self.groq_api_key = (
            groq_api_key.strip()
            if groq_api_key is not None
            else os.getenv("GROQ_API_KEY", "").strip()
        )
        self.proxy_url = (
            proxy_url.strip()
            if proxy_url is not None
            else (
                os.getenv("GEMINI_PROXY_URL", "").strip()
                or os.getenv("HTTPS_PROXY", "").strip()
            )
        )
        self.primary_provider = (
            primary_provider.strip().lower()
            if primary_provider is not None
            else (os.getenv("OCR_PRIMARY_PROVIDER", "gemini") or "gemini").strip().lower()
        )

        if not self.api_key:
            self.client = None
        else:
            http_opts: Dict[str, Any] = {"api_version": "v1beta"}
            if self.proxy_url:
                http_opts["client_args"] = {"proxy": self.proxy_url}
            self.client = genai.Client(
                api_key=self.api_key,
                http_options=http_opts,
            )

    def is_available(self) -> bool:
        return bool(self.client is not None or self.groq_api_key or is_local_ocr_available())

    def _generate_with_retry(self, **kwargs) -> Tuple[Any, str]:
        """Fast-fail across Gemini models cleanly (zero sleeping on 429; immediate abort on geo-block)."""
        provider_errors: Optional[Dict[str, str]] = kwargs.pop("provider_errors", None)
        primary_model = kwargs.get("model", PRIMARY_GEMINI_MODEL)
        models_to_try = list(dict.fromkeys([primary_model, *FALLBACK_GEMINI_MODELS]))

        last_exc: Optional[Exception] = None
        for m in models_to_try:
            curr_kwargs = dict(kwargs, model=m)
            try:
                return self.client.models.generate_content(**curr_kwargs), m
            except Exception as e:
                last_exc = e
                if provider_errors is not None:
                    provider_errors[_model_error_key("gemini", m)] = str(e)[:300]
                if _is_failed_precondition(e):
                    raise e
                # Immediately advance across independent per-model quota/error buckets (no sleeping)
                continue

        assert last_exc is not None
        raise last_exc

    @staticmethod
    def _groq_retry_wait(resp: requests.Response, attempt: int) -> Tuple[Optional[float], bool]:
        """Return (sleep_seconds, is_tpd_exhausted) for Groq HTTP 429 responses without stalling HTTP proxies."""
        if resp.status_code != 429:
            return None, False
        body = resp.text or ""
        lowered = body.lower()
        if "tokens per day" in lowered or "(tpd)" in lowered or re.search(r"try again in \d+m", body, re.IGNORECASE):
            return None, True
        if attempt >= 2:
            return None, False

        wait_s = 10.0 * (attempt + 1)
        hdr_wait = resp.headers.get("retry-after")
        if hdr_wait:
            try:
                wait_s = float(hdr_wait) + 1.0
            except ValueError:
                pass
        else:
            m_wait = re.search(r"try again in (\d+(?:\.\d+)?)s", body, re.IGNORECASE)
            if m_wait:
                wait_s = float(m_wait.group(1)) + 1.2

        if wait_s > 18.0:
            return None, False
        return min(18.0, max(2.0, wait_s)), False

    def _extract_via_groq(
        self,
        image_bytes: bytes,
        mime_type: str,
        schema: Type[T],
        prompt: str,
        local_hint: str,
        provider_errors: Optional[Dict[str, str]] = None,
    ) -> Tuple[T, str]:
        """Fast-fail Groq Vision cascade (llama-4-scout -> qwen3.8-27b) with 1200px JPEG q=82 and zero 429 sleep."""
        schema_hint = _compact_schema_hint(schema)
        encoded_bytes, out_mime = _prepare_vision_jpeg(image_bytes, mime_type, max_width=1200, quality=82)

        b64_img = base64.b64encode(encoded_bytes).decode("ascii")
        data_url = f"data:{out_mime};base64,{b64_img}"

        full_prompt = (
            f"{prompt}\n\n"
            f"Return ONLY one valid JSON object matching these fields:\n{schema_hint}"
        )
        if local_hint:
            full_prompt += f"\n\nOCR Hint:\n{_normalize_ifsc_ocr_text(local_hint)[:800]}"

        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json",
            "User-Agent": "esathi-up-copilot/3.0",
        }

        last_err = ""
        for model_name in GROQ_VISION_MODELS:
            err_key = _model_error_key("groq", model_name)
            payload: Dict[str, Any] = {
                "model": model_name,
                "temperature": 0.0,
                "max_completion_tokens": 500,
                "response_format": {"type": "json_object"},
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": full_prompt},
                            {"type": "image_url", "image_url": {"url": data_url}},
                        ],
                    }
                ],
            }
            if model_name.startswith("qwen/qwen3"):
                payload["reasoning_format"] = "hidden"

            try:
                resp = requests.post(GROQ_CHAT_URL, json=payload, headers=headers, timeout=30.0)
            except Exception as exc:
                last_err = f"Groq ({model_name}) request error: {exc}"
                if provider_errors is not None:
                    provider_errors[err_key] = last_err
                continue

            if resp.status_code >= 400:
                last_err = f"Groq HTTP {resp.status_code}: {resp.text[:300]}"
                if provider_errors is not None:
                    provider_errors[err_key] = last_err
                continue

            data = resp.json()
            raw_content = data["choices"][0]["message"]["content"]
            cleaned_json = _clean_json_text(raw_content)
            parsed = schema.model_validate_json(cleaned_json)
            usage = data.get("usage") or {}
            if usage:
                parsed._token_usage = {
                    "prompt_tokens": int(usage.get("prompt_tokens") or 0),
                    "completion_tokens": int(usage.get("completion_tokens") or 0),
                    "estimated": False,
                }
            return parsed, model_name

        raise RuntimeError(last_err or "Groq Vision cascade exhausted")

    def _call_groq_text_json(self, prompt: str, max_tokens: int = 900) -> Tuple[str, str]:
        """Execute structured JSON extraction against Groq text models (independent quota from Vision TPD)."""
        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json",
            "User-Agent": "esathi-up-copilot/3.0",
        }
        last_err = ""
        for model_name in GROQ_TEXT_MODELS:
            payload: Dict[str, Any] = {
                "model": model_name,
                "temperature": 0.0,
                "max_completion_tokens": max(1600, max_tokens),
                "response_format": {"type": "json_object"},
                "messages": [{"role": "user", "content": prompt}],
            }
            if model_name.startswith("openai/gpt-oss"):
                payload["reasoning_effort"] = "low"
            for attempt in range(2):
                resp = requests.post(GROQ_CHAT_URL, json=payload, headers=headers, timeout=25.0)
                wait_s, _ = self._groq_retry_wait(resp, attempt)
                if wait_s is not None:
                    time.sleep(wait_s)
                    continue
                if resp.status_code >= 400:
                    last_err = f"Groq Text ({model_name}) HTTP {resp.status_code}: {resp.text[:250]}"
                    break
                raw_content = resp.json()["choices"][0]["message"]["content"]
                return _clean_json_text(raw_content), model_name
        raise RuntimeError(last_err or "Groq Text structured extraction failed")

    def _extract_text_via_groq(self, schema: Type[T], prompt: str, local_hint: str) -> Tuple[T, str]:
        """Parse local RapidOCR/Tesseract text into a validated Pydantic schema via Groq Text LLM."""
        schema_hint = _compact_schema_hint(schema)
        cleaned_ocr = _normalize_ifsc_ocr_text(local_hint)[:3500]
        full_prompt = (
            f"{prompt}\n\n"
            f"Extract ONLY values explicitly grounded in the OCR text below. Return ONE valid JSON object matching:\n"
            f"{schema_hint}\n\n"
            "Rules: convert dates to YYYY-MM-DD, integers for currency/income/fee/disability_percent, "
            "extract bank_ifsc and trailing 4 digits from masked account refs (e.g. 'ACCT-SPECIMEN-4102' -> account_last4: '4102'), "
            "if text mentions 'Govt. of Uttar Pradesh' or 'edistrict.up.gov.in' set issuing_state to 'Uttar Pradesh', "
            "leave missing fields null, NEVER invent values or output 12-digit Aadhaar numbers.\n\n"
            f"OCR Text:\n{cleaned_ocr}"
        )
        cleaned_json, model_used = self._call_groq_text_json(full_prompt, max_tokens=1600)
        return schema.model_validate_json(cleaned_json), model_used

    def _extract_structured(
        self,
        image_bytes: bytes,
        mime_type: str,
        schema: Type[T],
        prompt: str,
        doc_kind: str,
    ) -> T:
        """Execute Hybrid OCR Pipeline with ordered provider failover and unmasked error chaining."""
        # Keep Tesseract-OCR strictly as zero-token final failover (Step 6) so primary Vision
        # requests never pay 6-12s/image CPU overhead on shared 0.1 vCPU containers.
        local_ocr: Optional[Dict[str, Any]] = None
        local_hint = ""
        augmented_prompt = prompt

        def _ensure_local_ocr() -> Dict[str, Any]:
            nonlocal local_ocr, local_hint
            if local_ocr is None:
                local_ocr = extract_raw_text_local(image_bytes, sparse_layout=doc_kind in ("id_card", "identity"))
                local_hint = local_ocr.get("raw_text", "")
            return local_ocr

        vision_bytes, vision_mime = _prepare_vision_jpeg(image_bytes, mime_type, max_width=1200, quality=82)
        provider_errors: Dict[str, str] = {}
        saw_failed_precondition = False

        def _try_gemini() -> Optional[T]:
            nonlocal saw_failed_precondition
            if self.client is None:
                provider_errors["gemini"] = "GEMINI_API_KEY not configured"
                return None
            try:
                part = types.Part.from_bytes(data=vision_bytes, mime_type=vision_mime)
                response, used_model = self._generate_with_retry(
                    model=PRIMARY_GEMINI_MODEL,
                    contents=[part, augmented_prompt],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=schema,
                        temperature=0.0,
                    ),
                    provider_errors=provider_errors,
                )
                parsed = schema.model_validate_json(_clean_json_text(response.text))
                parsed._ocr_provider = f"gemini:{used_model}"
                parsed._local_ocr = local_ocr or {"deferred": True}
                um = getattr(response, "usage_metadata", None)
                if um is not None:
                    p_tok = getattr(um, "prompt_token_count", None)
                    c_tok = getattr(um, "candidates_token_count", None)
                    if p_tok is not None or c_tok is not None:
                        parsed._token_usage = {
                            "prompt_tokens": int(p_tok or 0),
                            "completion_tokens": int(c_tok or 0),
                            "estimated": False,
                        }
                return parsed
            except Exception as exc:
                if _is_failed_precondition(exc):
                    saw_failed_precondition = True
                if not any(k.startswith("gemini_") for k in provider_errors):
                    provider_errors["gemini_3_5_flash_lite"] = str(exc)[:300]
                return None

        def _try_groq() -> Optional[T]:
            if not self.groq_api_key:
                provider_errors["groq_llama4_scout"] = "GROQ_API_KEY not configured"
                return None
            try:
                parsed, used_groq_model = self._extract_via_groq(
                    image_bytes=vision_bytes,
                    mime_type=vision_mime,
                    schema=schema,
                    prompt=prompt,
                    local_hint=local_hint,
                    provider_errors=provider_errors,
                )
                parsed._ocr_provider = f"groq:{used_groq_model}"
                parsed._local_ocr = local_ocr or {"deferred": True}
                return parsed
            except Exception as exc:
                if not any(k.startswith("groq_") for k in provider_errors):
                    provider_errors["groq_llama4_scout"] = str(exc)[:300]
                return None

        # 1 & 2. Execute multi-model Vision cascades in configured order
        if self.primary_provider == "groq" and self.groq_api_key:
            res = _try_groq()
            if res is not None:
                return res
            res = _try_gemini()
            if res is not None:
                return res
        else:
            res = _try_gemini()
            if res is not None:
                return res
            res = _try_groq()
            if res is not None:
                return res

        # 3. Failover Final: Zero-token Local Tesseract-OCR + Deterministic Parser
        local_ocr = _ensure_local_ocr()
        if local_ocr.get("char_count", 0) >= 25:
            parsed = _parse_local_ocr_regex(local_hint, doc_kind)
            parsed._ocr_provider = "rapidocr:local" if "rapidocr" in local_ocr.get("engine", "").lower() else "tesseract:local"
            parsed._local_ocr = local_ocr
            parsed._token_usage = {"prompt_tokens": 0, "completion_tokens": 0, "estimated": False}
            return parsed  # type: ignore[return-value]

        provider_errors["tesseract"] = (
            f"available={local_ocr.get('available')}, char_count={local_ocr.get('char_count', 0)}"
        )

        # 4. Transparent unmasked error reporting across all attempted providers
        if self.client is None and not self.groq_api_key:
            raise ValueError(
                f"No OCR Vision API keys configured and local Tesseract returned insufficient text. Details: {json.dumps(provider_errors)}"
            )

        if saw_failed_precondition:
            raise RuntimeError(
                "Gemini API blocked this network's IP/location (400 FAILED_PRECONDITION) and all OCR failovers failed. "
                f"Provider errors: {json.dumps(provider_errors)}"
            )

        raise RuntimeError(f"All OCR providers failed: {json.dumps(provider_errors)}")

    def extract_identity_card(self, image_bytes: bytes, mime_type: str = "image/png") -> IdentityDocData:
        """Extract structured fields from Identity Card image using hybrid OCR pipeline."""
        prompt = (
            "You are a specialized government document OCR assistant. "
            "Examine this official citizen identity card. "
            "Extract ONLY the citizen's legal name, date of birth (convert to YYYY-MM-DD), gender, state, and district. "
            "Do NOT attempt to look for, read, or output any national identity or citizen card numbers (e.g., Aadhaar digits) "
            "as they are masked for citizen privacy. "
            "Return valid JSON adhering strictly to the schema."
        )
        return self._extract_structured(
            image_bytes=image_bytes,
            mime_type=mime_type,
            schema=IdentityDocData,
            prompt=prompt,
            doc_kind="id_card",
        )

    def extract_income_certificate(self, image_bytes: bytes, mime_type: str = "image/png") -> IncomeCertData:
        """Extract structured fields from Income Certificate image using hybrid OCR pipeline."""
        prompt = (
            "You are a specialized government revenue document OCR assistant. "
            "Examine this official income certificate. "
            "Extract applicant_name, annual_income_inr (integer numbers only), "
            "issue_date_iso (converted strictly to YYYY-MM-DD format), issuing_state, issuing_authority, "
            "certificate_number (serial/application reference number), and tehsil. "
            "Even if the scan has phone shadows, stamps, or slight tilt, read the official text accurately. "
            "Return valid JSON adhering strictly to the schema."
        )
        return self._extract_structured(
            image_bytes=image_bytes,
            mime_type=mime_type,
            schema=IncomeCertData,
            prompt=prompt,
            doc_kind="income_cert",
        )

    def extract_handwritten_form(self, image_bytes: bytes, mime_type: str = "image/png") -> HandwrittenFormData:
        """Extract structured fields from handwritten or stamped student fee / enrollment verification slip."""
        prompt = (
            "You are a specialized educational document OCR assistant. "
            "Examine this handwritten or stamped college fee receipt and student enrollment slip. "
            "Extract the educational institution name, course and semester enrolled, bank IFSC code, declared scheme, "
            "and any handwritten or stamped endorsement notes. "
            "Return valid JSON adhering strictly to the schema."
        )
        return self._extract_structured(
            image_bytes=image_bytes,
            mime_type=mime_type,
            schema=HandwrittenFormData,
            prompt=prompt,
            doc_kind="handwritten",
        )

    def extract_supporting_doc(self, image_bytes: bytes, mime_type: str = "image/png") -> SupportingDocData:
        """Extract structured fields from supporting citizen credentials (Caste, Domicile, Passbook)."""
        prompt = (
            "You are a specialized government document OCR assistant. "
            "Examine this official citizen supporting credential (such as a Caste Certificate, Domicile Certificate, Bank Passbook, or Ration Card). "
            "Extract the document type, card/certificate holder name, issuing authority or bank branch, reference or certificate number, "
            "caste category or classification, and any summary remarks. "
            "Do NOT attempt to look for or output sensitive national identity numbers (e.g. Aadhaar digits). "
            "Return valid JSON adhering strictly to the schema."
        )
        return self._extract_structured(
            image_bytes=image_bytes,
            mime_type=mime_type,
            schema=SupportingDocData,
            prompt=prompt,
            doc_kind="supporting",
        )

    def extract_slot(
        self,
        slot_spec: Dict[str, Any],
        image_bytes: bytes,
        mime_type: str = "image/png",
    ) -> BaseModel:
        """Scheme-driven extractor dispatch using document_slots[*].extractor_type.

        Photo/signature slots (`is_photo=True`) skip LLM OCR completely and perform only
        in-memory image dimension and size verification.
        """
        extractor_type = (slot_spec or {}).get("extractor_type", "supporting")
        slot_label = (slot_spec or {}).get("label_en") or (slot_spec or {}).get("label") or extractor_type
        slot_desc = (slot_spec or {}).get("description", "")

        if (slot_spec or {}).get("is_photo"):
            with Image.open(io.BytesIO(image_bytes)) as img:
                w, h = img.size
            size_kb = round(len(image_bytes) / 1024.0, 2)
            res = BankOrPhotoData(
                is_photo_or_signature=True,
                image_width=w,
                image_height=h,
                size_kb=size_kb,
                extraction_confidence=0.99,
            )
            res._ocr_provider = "Image Pre-flight Only (Photo/Signature)"
            res._local_ocr = {"available": True, "char_count": 0, "skipped_reason": "is_photo=true"}
            return res

        slot_hint = f"Slot: '{slot_label}'. Context: {slot_desc}"

        if extractor_type == "identity":
            prompt = (
                "You are a specialized UP government document OCR assistant. "
                f"{slot_hint}. "
                "Extract the legal name, date of birth (YYYY-MM-DD), gender, state, district, relation name, "
                "PAN number (if PAN card), and only masked last 4 digits if any ID number appears (never full Aadhaar digits). "
                "Leave fields null if not explicitly printed. Return valid JSON."
            )
            return self._extract_structured(image_bytes, mime_type, IdentityDocData, prompt, doc_kind="identity")

        if extractor_type == "income_cert":
            prompt = (
                "You are a specialized UP revenue document OCR assistant. "
                f"{slot_hint}. "
                "Extract applicant_name, annual_income_inr (integer), issue_date_iso (YYYY-MM-DD), "
                "issuing_state, issuing_authority, certificate_number, and tehsil. "
                "Leave unprinted fields null. Return valid JSON."
            )
            return self._extract_structured(image_bytes, mime_type, IncomeCertData, prompt, doc_kind="income_cert")

        if extractor_type == "caste_cert":
            prompt = (
                "You are a specialized UP e-District Caste Certificate OCR assistant. "
                f"{slot_hint}. "
                "Extract applicant_name, caste_category (OBC/SC/ST/General/EWS), sub_caste, certificate_number, "
                "issue_date_iso (YYYY-MM-DD), issuing_state, and issuing_authority. Return valid JSON."
            )
            return self._extract_structured(image_bytes, mime_type, CasteCertData, prompt, doc_kind="caste_cert")

        if extractor_type == "academic_or_skill":
            prompt = (
                "You are a specialized academic, skill, and scholarship document OCR assistant. "
                f"{slot_hint}. "
                "Extract student_or_applicant_name, institution_name, course_or_class, highest_class_passed, "
                "passed_status, skill_certificate_number, otr_number, application_mode, fee_amount_inr (integer), "
                "issuing_body, bank_ifsc, and notes. Return valid JSON."
            )
            return self._extract_structured(image_bytes, mime_type, AcademicOrSkillData, prompt, doc_kind="academic_or_skill")

        if extractor_type == "vital_or_medical":
            prompt = (
                "You are a specialized UP vital/medical certificate OCR assistant (Birth, Death, UDID/Disability, FIR/Postmortem). "
                f"{slot_hint}. "
                "Extract subject_name, relation_or_spouse_name, document_subtype, event_date_iso (YYYY-MM-DD), "
                "accident_date_iso (YYYY-MM-DD if FIR/postmortem/accident claim), disability_percent (integer if disability cert), "
                "is_leprosy_cured (boolean), registration_or_udid_number, issuing_authority, and notes. Return valid JSON."
            )
            return self._extract_structured(image_bytes, mime_type, VitalOrMedicalData, prompt, doc_kind="vital_or_medical")

        if extractor_type == "land_or_business":
            prompt = (
                "You are a specialized UP land record (Bhulekh Khatauni), MSME DPR, and artisan trade OCR assistant. "
                f"{slot_hint}. "
                "Read both English and Hindi/Devanagari labels carefully (e.g. खातेदार का नाम -> applicant_or_khatedar_name, "
                "खतौनी -> Khatauni RoR, कुल क्षेत्रफल / Hectares -> land_area_hectares float, गाटा/खसरा -> gata_khasra_number, "
                "खाता संख्या -> khata_number). Extract applicant_or_khatedar_name, document_subtype, khata_number, gata_khasra_number, "
                "land_area_hectares, district, tehsil, trade_name, project_cost_inr, declared_scheme, and summary_notes. "
                "Return valid JSON."
            )
            return self._extract_structured(image_bytes, mime_type, LandOrBusinessData, prompt, doc_kind="land_or_business")

        if extractor_type == "bank_or_photo":
            prompt = (
                "You are a specialized DBT bank passbook OCR assistant. "
                f"{slot_hint}. "
                "Extract account_holder_name (Account Holder / खाताधारक), bank_name (full bank & branch name), "
                "bank_ifsc (11-character IFSC code), account_last4 (last 4 digits/chars of account reference/number), "
                "and is_dbt_seeded. Never output full unmasked 12-16 digit account numbers. Return valid JSON."
            )
            return self._extract_structured(image_bytes, mime_type, BankOrPhotoData, prompt, doc_kind="bank_or_photo")

        return self.extract_supporting_doc(image_bytes=image_bytes, mime_type=mime_type)

    def _schema_for_extractor_type(self, extractor_type: str) -> Type[BaseModel]:
        mapping: Dict[str, Type[BaseModel]] = {
            "identity": IdentityDocData,
            "income_cert": IncomeCertData,
            "caste_cert": CasteCertData,
            "academic_or_skill": AcademicOrSkillData,
            "vital_or_medical": VitalOrMedicalData,
            "land_or_business": LandOrBusinessData,
            "bank_or_photo": BankOrPhotoData,
            "handwritten": HandwrittenFormData,
        }
        return mapping.get(extractor_type, SupportingDocData)

    def extract_slots_batch(
        self,
        items: List[Tuple[str, Dict[str, Any], bytes, str]],
    ) -> Dict[str, BaseModel]:
        """Stitch multiple supporting slot images into one labeled composite sheet and extract all in 1 Vision call.

        Cuts multi-document Groq/Gemini vision tokens & latency by ~4-5x while keeping photo slots zero-LLM.
        Falls back cleanly to individual `extract_slot()` calls if batch parsing fails.
        """
        results: Dict[str, BaseModel] = {}
        ocr_items: List[Tuple[str, Dict[str, Any], bytes, str]] = []

        for sl_id, spec, img_b, mime in items:
            if (spec or {}).get("is_photo"):
                results[sl_id] = self.extract_slot(spec, img_b, mime)
            else:
                ocr_items.append((sl_id, spec, img_b, mime))

        if not ocr_items:
            return results
        if len(ocr_items) == 1:
            sl_id, spec, img_b, mime = ocr_items[0]
            results[sl_id] = self.extract_slot(spec, img_b, mime)
            return results

        # Build vertically stacked composite JPEG with crisp blue header labels per slot_id
        panels: List[Image.Image] = []
        schema_lines: List[str] = []
        schemas_by_slot: Dict[str, Type[BaseModel]] = {}

        for sl_id, spec, img_b, _ in ocr_items:
            ex_type = (spec or {}).get("extractor_type", "supporting")
            sch = self._schema_for_extractor_type(ex_type)
            schemas_by_slot[sl_id] = sch
            field_keys = ", ".join(sch.model_fields.keys())
            schema_lines.append(f'- "{sl_id}" ({ex_type}): {{{field_keys}}}')

            with Image.open(io.BytesIO(img_b)) as im:
                im_rgb = im.convert("RGB")
                im_rgb.thumbnail((880, 640), Image.Resampling.LANCZOS)
                hdr = Image.new("RGB", (im_rgb.width, 30), (30, 58, 138))
                draw = ImageDraw.Draw(hdr)
                draw.text((10, 8), f"=== SLOT_ID: {sl_id} ({ex_type}) ===", fill=(255, 255, 255))
                panels.extend([hdr, im_rgb])

        max_w = max(p.width for p in panels)
        total_h = sum(p.height for p in panels)
        sheet = Image.new("RGB", (max_w, total_h), (255, 255, 255))
        y_off = 0
        for p in panels:
            sheet.paste(p, (0, y_off))
            y_off += p.height

        buf = io.BytesIO()
        sheet.save(buf, format="JPEG", quality=80, optimize=True)
        sheet_bytes = buf.getvalue()

        prompt = (
            "This composite image contains multiple UP citizen documents stacked vertically with blue "
            "'=== SLOT_ID: <id> ===' banners.\n"
            "Extract fields for EVERY panel and return ONE JSON object whose top-level keys are the exact slot_ids:\n"
            + "\n".join(schema_lines)
            + "\nRules: read both English and Hindi/Devanagari labels (e.g. खातेदार का नाम -> applicant_or_khatedar_name, "
            "खतौनी -> Khatauni RoR), convert dates to YYYY-MM-DD, integers for annual_income_inr/project_cost_inr/fee_amount_inr/disability_percent, "
            "extract bank_name, bank_ifsc, and account_last4 (last 4 digits/chars only) for bank passbooks, "
            "leave unprinted fields null, NEVER output 12-digit Aadhaar numbers."
        )

        raw_dict: Optional[Dict[str, Any]] = None
        used_provider = ""
        batch_errors: Dict[str, str] = {}
        groq_tpd_exhausted = False
        gemini_precondition = False

        # Try configured primary provider cleanly
        def _run_groq_batch() -> Optional[Dict[str, Any]]:
            nonlocal used_provider, groq_tpd_exhausted
            if not self.groq_api_key:
                batch_errors["groq_llama4_scout"] = "GROQ_API_KEY not configured"
                return None
            b64_img = base64.b64encode(sheet_bytes).decode("ascii")
            headers = {
                "Authorization": f"Bearer {self.groq_api_key}",
                "Content-Type": "application/json",
                "User-Agent": "esathi-up-copilot/3.0",
            }
            for model_name in GROQ_VISION_MODELS:
                err_key = _model_error_key("groq", model_name)
                payload: Dict[str, Any] = {
                    "model": model_name,
                    "temperature": 0.0,
                    "max_completion_tokens": 900,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}},
                            ],
                        }
                    ],
                }
                if model_name.startswith("qwen/qwen3"):
                    payload["reasoning_format"] = "hidden"
                try:
                    resp = requests.post(GROQ_CHAT_URL, json=payload, headers=headers, timeout=35.0)
                except Exception as exc:
                    batch_errors[err_key] = f"Groq ({model_name}) request error: {exc}"
                    continue
                if resp.status_code >= 400:
                    low = (resp.text or "").lower()
                    if "tokens per day" in low or "(tpd)" in low:
                        groq_tpd_exhausted = True
                    batch_errors[err_key] = f"Groq HTTP {resp.status_code}: {resp.text[:300]}"
                    continue
                content = resp.json()["choices"][0]["message"]["content"]
                used_provider = f"groq:{model_name}"
                return json.loads(_clean_json_text(content))
            return None

        def _run_gemini_batch() -> Optional[Dict[str, Any]]:
            nonlocal used_provider, gemini_precondition
            if self.client is None:
                batch_errors["gemini"] = "GEMINI_API_KEY not configured"
                return None
            try:
                part = types.Part.from_bytes(data=sheet_bytes, mime_type="image/jpeg")
                resp, used_m = self._generate_with_retry(
                    model=PRIMARY_GEMINI_MODEL,
                    contents=[part, prompt],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.0,
                    ),
                    provider_errors=batch_errors,
                )
                used_provider = f"gemini:{used_m}"
                return json.loads(_clean_json_text(resp.text))
            except Exception as exc:
                if _is_failed_precondition(exc):
                    gemini_precondition = True
                if not any(k.startswith("gemini_") for k in batch_errors):
                    batch_errors["gemini_3_5_flash_lite"] = str(exc)[:300]
                return None

        try:
            if self.primary_provider == "groq" and self.groq_api_key:
                raw_dict = _run_groq_batch() or _run_gemini_batch()
            else:
                raw_dict = _run_gemini_batch() or _run_groq_batch()
        except Exception as exc:
            batch_errors["batch"] = str(exc)
            raw_dict = None

        if isinstance(raw_dict, dict):
            for sl_id, spec, img_b, mime in ocr_items:
                sub = raw_dict.get(sl_id)
                if isinstance(sub, dict):
                    try:
                        model_obj = schemas_by_slot[sl_id].model_validate(sub)
                        model_obj._ocr_provider = used_provider
                        model_obj._local_ocr = {"batched": True, "slots": len(ocr_items)}
                        results[sl_id] = model_obj
                        continue
                    except Exception:
                        pass
                results[sl_id] = self.extract_slot(spec, img_b, mime)
            return results

        # Failover: Local OCR (RapidOCR / Tesseract) + single Groq Text JSON batch (bypasses Vision TPD exhaustion)
        if self.groq_api_key and "HTTP 401" not in batch_errors.get("groq", "") and is_local_ocr_available():
            local_by_slot: Dict[str, Dict[str, Any]] = {}
            text_blocks: List[str] = []
            engines_used: List[str] = []
            for sl_id, spec, img_b, _mime in ocr_items:
                loc = extract_raw_text_local(img_b, sparse_layout=spec.get("extractor_type") == "identity")
                local_by_slot[sl_id] = loc
                txt = (loc.get("raw_text") or "").strip()
                if txt:
                    engines_used.append(str(loc.get("engine") or "Local OCR"))
                    ex_type = (spec or {}).get("extractor_type", "supporting")
                    text_blocks.append(
                        f"=== SLOT_ID: {sl_id} ({ex_type}) ===\n{_normalize_ifsc_ocr_text(txt)[:2200]}"
                    )

            if text_blocks:
                text_prompt = (
                    "Below is raw in-memory OCR text extracted from multiple UP citizen documents.\n"
                    "Extract fields for EVERY slot_id and return ONE JSON object whose top-level keys are the exact slot_ids:\n"
                    + "\n".join(schema_lines)
                    + "\nRules: convert dates to YYYY-MM-DD, integers for annual_income_inr/project_cost_inr/fee_amount_inr/disability_percent, "
                    "extract bank_name, bank_ifsc (11-char IFSC), and account_last4 (trailing 4 digits/chars, e.g. 'ACCT-SPECIMEN-4102' -> '4102'), "
                    "if text mentions 'Govt. of Uttar Pradesh' or 'edistrict.up.gov.in' set issuing_state to 'Uttar Pradesh', "
                    "leave missing fields null, NEVER invent unprinted values or output 12-digit Aadhaar numbers.\n\n"
                    + "\n\n".join(text_blocks)
                )
                try:
                    cleaned_batch, text_model = self._call_groq_text_json(text_prompt, max_tokens=1600)
                    raw_text_dict = json.loads(cleaned_batch)
                    eng_label = engines_used[0] if engines_used else "Local OCR"
                    if isinstance(raw_text_dict, dict):
                        for sl_id, spec, img_b, mime in ocr_items:
                            sub = raw_text_dict.get(sl_id)
                            if isinstance(sub, dict):
                                try:
                                    model_obj = schemas_by_slot[sl_id].model_validate(sub)
                                    model_obj._ocr_provider = f"{eng_label} + Groq Text ({text_model}) (Batch Failover)"
                                    model_obj._local_ocr = local_by_slot.get(sl_id, {"batched": True})
                                    results[sl_id] = model_obj
                                    continue
                                except Exception:
                                    pass
                            # Fall back safely for any single missing sub-dict using already-computed local text / regex
                            ex_type = (spec or {}).get("extractor_type", "supporting")
                            doc_k = {"identity": "id_card"}.get(ex_type, ex_type)
                            loc_hint = (local_by_slot.get(sl_id) or {}).get("raw_text", "")
                            if len(loc_hint) >= 25:
                                fallback_obj = _parse_local_ocr_regex(loc_hint, doc_k)
                                fallback_obj._ocr_provider = f"{eng_label} (Regex Fallback)"
                                fallback_obj._local_ocr = local_by_slot[sl_id]
                                results[sl_id] = fallback_obj
                            else:
                                results[sl_id] = self.extract_slot(spec, img_b, mime)
                        return results
                except Exception as exc:
                    batch_errors["groq_text"] = str(exc)

        if groq_tpd_exhausted and (self.client is None or gemini_precondition) and not is_local_ocr_available():
            batch_errors["tesseract"] = "available=False, char_count=0"
            if gemini_precondition:
                raise RuntimeError(
                    "Gemini API blocked this network's IP/location (400 FAILED_PRECONDITION) and all OCR failovers failed. "
                    f"Provider errors: {json.dumps(batch_errors)}"
                )
            raise RuntimeError(f"All OCR providers failed: {json.dumps(batch_errors)}")

        # Fallback to individual extraction cleanly
        for sl_id, spec, img_b, mime in ocr_items:
            results[sl_id] = self.extract_slot(spec, img_b, mime)
        return results

    def transcribe_vernacular_audio(self, audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
        """Transcribe spoken citizen vernacular audio (Awadhi, Bhojpuri, Hindi, Urdu) using Gemini."""
        if self.client is None:
            raise ValueError(
                "GEMINI_API_KEY is not configured. Please set GEMINI_API_KEY in your environment or .env file."
            )

        prompt = (
            "You are an expert vernacular transcription assistant for Uttar Pradesh citizen services. "
            "Listen to this citizen's spoken voice clip (which may be in Hindi, Bhojpuri, Awadhi, or Urdu). "
            "Transcribe the spoken words accurately and faithfully in the speaker's language "
            "(using Devanagari script for Hindi/Bhojpuri/Awadhi, or Nastaliq/Arabic script for Urdu). "
            "Output ONLY the transcribed text without extra preamble, quotation marks, or commentary."
        )

        part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
        try:
            response, _ = self._generate_with_retry(
                model=PRIMARY_GEMINI_MODEL,
                contents=[part, prompt],
            )
            return response.text.strip()
        except Exception as exc:
            if _is_failed_precondition(exc):
                raise RuntimeError(
                    "Gemini API blocked this network's IP/location — disable VPN/WARP or try mobile hotspot."
                ) from exc
            raise
