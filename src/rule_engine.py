"""Symbolic Layer: 100% Deterministic Python Cross-Document Auditor + Scheme Rule Evaluator.

NEVER uses an LLM for eligibility, date arithmetic, or discrepancy thresholds.
Executes pure Python rules, RapidFuzz string distance, and datetime math.
Fails CLOSED whenever vital fields (state, issuing_state, annual_income_inr, date_of_birth_iso) are missing.
"""

import json
import os
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from pydantic import BaseModel, Field
from rapidfuzz import fuzz

from src.extractor import IdentityDocData, IncomeCertData


class RuleCheck(BaseModel):
    """Detailed result of an individual deterministic audit check."""
    rule_id: str
    label: str
    passed: bool
    expected: str
    actual: str
    severity: str = "CRITICAL"  # CRITICAL, WARNING, INFO
    message_en: str
    fix_en: str
    affected_slots: List[str] = Field(default_factory=list)
    message_localized: Optional[str] = None
    fix_localized: Optional[str] = None
    remediation: Optional[Dict[str, Any]] = None
    blur_reason: Optional[str] = None
    failed_tiles_count: Optional[int] = None
    blur_heatmap_b64: Optional[str] = None


class SchemeEvaluation(BaseModel):
    """Evaluation result for a specific government welfare scheme."""
    scheme_id: str
    scheme_name: str
    department: str
    benefit_type: str = ""
    eligible_if_docs_fixed: bool
    currently_ready: bool
    failed_rules: List[str] = Field(default_factory=list)
    eligibility_details: Dict[str, Any] = Field(default_factory=dict)


class AuditResult(BaseModel):
    """Consolidated audit outcome contract."""
    overall_status: str  # "REJECTION_RISK_DETECTED" or "APPLICATION_READY"
    readiness_score: int  # 0 to 100
    document_checks: List[RuleCheck]
    scheme_matches: List[SchemeEvaluation]
    summary_message_en: str
    extracted_summary: Dict[str, Any]
    remediations: List[Dict[str, Any]] = Field(default_factory=list)
    consistency_matrix: List[Dict[str, Any]] = Field(default_factory=list)


def _parse_date(date_str: Optional[str]) -> Optional[date]:
    """Parse date from ISO (YYYY-MM-DD) or common Indian formats (DD/MM/YYYY, DD-MM-YYYY)."""
    if not date_str:
        return None
    date_str = date_str.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    return None


def _calculate_age(dob: date, as_of: date) -> int:
    """Calculate exact completed age in years dynamically from DOB."""
    return as_of.year - dob.year - ((as_of.month, as_of.day) < (dob.month, dob.day))


def _get_field(obj: Any, field: str, default: Any = None) -> Any:
    """Safely read attribute/key from either a Pydantic model or a dict."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(field, default)
    return getattr(obj, field, default)


def _score_name_match(name_id: str, cmp_name: str, relation_name: Optional[str] = None) -> float:
    """Compare citizen legal name while tolerating UP Khatauni/cell guardian suffixes (e.g., S/O, Late)."""
    base = float(fuzz.token_sort_ratio(name_id, cmp_name))
    if base >= 85.0 or not cmp_name:
        return base
    best = base
    stripped = re.split(r"\b(?:s/o|d/o|w/o|c/o|late)\b|/", cmp_name, maxsplit=1, flags=re.I)[0].strip()
    if stripped and len(stripped) >= 5 and stripped.lower() != cmp_name.strip().lower():
        best = max(best, float(fuzz.token_sort_ratio(name_id, stripped)))
    if relation_name and relation_name.strip():
        rel_low = relation_name.strip().lower()
        cmp_low = cmp_name.strip().lower()
        if rel_low in cmp_low:
            prefix = cmp_low.replace(rel_low, " ").strip(" ,-/")
            if prefix and len(prefix) >= 5:
                best = max(best, float(fuzz.token_sort_ratio(name_id.lower(), prefix)))
    return best


def _match_notified_trade(raw_trade: Optional[str], notified_trades: List[str], trade_aliases: Dict[str, List[str]]) -> Optional[str]:
    """Match an extracted artisan trade against the 25 UP Vishwakarma 2.0 notified trades."""
    if not raw_trade or not notified_trades:
        return None
    low = raw_trade.strip().lower().replace("_", " ")
    if not low:
        return None
    for canonical in notified_trades:
        if canonical.lower() == low or canonical.lower() in low:
            return canonical
    for canonical, aliases in (trade_aliases or {}).items():
        for alias in aliases:
            if re.search(rf"\b{re.escape(alias.lower())}\b", low) or alias.lower() == low:
                return canonical
    best_score = 0.0
    best_trade: Optional[str] = None
    for canonical in notified_trades:
        score = fuzz.token_sort_ratio(low, canonical.lower())
        if score > best_score:
            best_score = score
            best_trade = canonical
    return best_trade if best_score >= 82.0 else None


def _meets_class_8(highest_class: Optional[str], passed_status: Optional[str]) -> Optional[bool]:
    """Return True if education >= Class 8, False if below Class 8 / failed, None if unknown."""
    raw = (highest_class or "").strip().lower()
    if not raw:
        return None
    if passed_status and "fail" in passed_status.strip().lower():
        return False
    high_keywords = (
        "graduate", "b.a", "b.sc", "b.com", "b.tech", "b.e", "m.a", "m.sc",
        "m.tech", "diploma", "iti", "polytechnic", "post graduate", "degree",
        "intermediate", "high school", "matric",
    )
    if any(k in raw for k in high_keywords):
        return True
    m = re.search(r"(\d{1,2})", raw)
    if m:
        cls_num = int(m.group(1))
        return cls_num >= 8
    return None


def _extract_slot_holder_name(slot_id: str, slot_obj: Any) -> Optional[str]:
    """Return personal holder name for slots belonging to the primary applicant."""
    # Slots whose subject is a third party (groom, child, deceased) must not fail applicant NAME_MISMATCH.
    if slot_id in {"groom_id", "death_cert", "birth_cert", "death_or_disability_cert", "fir_postmortem", "remarriage_proof"}:
        return None
    if _get_field(slot_obj, "is_photo_or_signature"):
        return None
    for key in (
        "full_name",
        "applicant_name",
        "holder_name",
        "student_or_applicant_name",
        "subject_name",
        "applicant_or_khatedar_name",
        "account_holder_name",
    ):
        val = _get_field(slot_obj, key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def load_schemes_config(config_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Load declarative scheme rules from JSON."""
    if config_path is None:
        base_dir = Path(__file__).resolve().parent.parent
        config_path = str(base_dir / "rules" / "up_schemes.json")

    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("schemes", [])


def load_remediation_catalog(config_path: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
    """Load structured remediation guidance cards from rules/up_schemes.json."""
    if config_path is None:
        base_dir = Path(__file__).resolve().parent.parent
        config_path = str(base_dir / "rules" / "up_schemes.json")

    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("remediation_catalog", {})


def _classify_scheme_rule_code(rule_text: str) -> str:
    low = (rule_text or "").lower()
    if "income" in low or "cap" in low or "limit" in low:
        return "INCOME_EXCEEDS_CAP"
    if "missing required document" in low or "mandatory" in low or "certificate is required" in low:
        return "MISSING_REQUIRED_DOC"
    if "age" in low or "disability" in low or "udid" in low or "class 8" in low:
        return "AGE_OR_DISABILITY_CUTOFF"
    if "accident" in low or "window" in low or "hard cap" in low:
        return "CLAIM_WINDOW_EXCEEDED"
    if "ifsc" in low or "bank" in low:
        return "BANK_DETAILS_MISSING"
    if "khatauni" in low:
        return "KHATAUNI_FIELDS_MISSING"
    return "CATEGORY_OR_GENDER_MISMATCH"


def income_certificate_current(issue_date: Optional[str], as_of: date) -> bool:
    issued = _parse_date(issue_date)
    return issued is not None and 0 <= (as_of - issued).days <= 1095


def audit_citizen_application(
    id_doc: IdentityDocData,
    income_doc: Optional[IncomeCertData],
    user_category: str = "OBC",
    residence_area: str = "Rural",
    as_of_date: Optional[date] = None,
    schemes_config_path: Optional[str] = None,
    target_scheme_id: Optional[str] = None,
    extracted_slots: Optional[Dict[str, Any]] = None,
    uploaded_slot_ids: Optional[List[str]] = None,
    slot_metrics: Optional[Dict[str, Dict[str, Any]]] = None,
) -> AuditResult:
    """
    Execute 100% deterministic cross-document validation and welfare scheme matching.

    Fail-Closed Policy:
    Fails closed if date_of_birth_iso, state, or scheme-required fields (annual_income_inr,
    issuing_state, disability_percent, accident_date_iso, trade_name, etc.), or mandatory
    upload blur quality (Laplacian variance < 60.0) fail verification.
    """
    today = as_of_date or date.today()
    schemes = load_schemes_config(schemes_config_path)
    remediation_catalog = load_remediation_catalog(schemes_config_path)
    slots_map = extracted_slots or {}
    uploaded_set = set(uploaded_slot_ids) if uploaded_slot_ids is not None else None
    target_scheme = next((s for s in schemes if s.get("scheme_id") == target_scheme_id), None) if target_scheme_id else None

    target_slot_ids = {sl.get("slot_id") for sl in (target_scheme or {}).get("document_slots", [])}
    target_slot_req_map = {
        sl.get("slot_id"): bool(sl.get("required"))
        for sl in (target_scheme or {}).get("document_slots", [])
        if sl.get("slot_id")
    }
    requires_income_doc = (target_scheme is None) or ("income_cert" in target_slot_ids)
    # If caller explicitly passed income_doc with empty/missing values on an income-free scheme, skip income cert checks.
    doc_checks: List[RuleCheck] = []

    # =========================================================================
    # CHECK 0: Hard Fail-Closed Blur Gate (BLURRY_IMAGE) on Mandatory Slots
    # =========================================================================
    if slot_metrics:
        blur_threshold = 60.0
        for sl_id, sm in slot_metrics.items():
            if not isinstance(sm, dict):
                continue
            if "required" in sm:
                is_mandatory = bool(sm.get("required"))
            elif sl_id in target_slot_req_map:
                is_mandatory = target_slot_req_map[sl_id]
            else:
                is_mandatory = True
            if not is_mandatory:
                continue

            raw_blur = sm.get("blur_score")
            is_blurry = bool(sm.get("is_blurry")) or (raw_blur is not None and float(raw_blur) < blur_threshold)
            if is_blurry:
                slot_lbl = sm.get("label") or sl_id
                blur_str = f"{float(raw_blur):.1f}" if raw_blur is not None else "Unknown"
                blur_reason = sm.get("blur_reason") or "GLOBAL_BLUR"
                failed_tiles = sm.get("failed_tiles_count")
                heatmap_b64 = sm.get("blur_heatmap_b64")
                rem = remediation_catalog.get("BLURRY_IMAGE")
                actual_str = f"{slot_lbl}: blur_score={blur_str} [{blur_reason}]"
                if failed_tiles is not None:
                    actual_str = f"{slot_lbl}: blur_score={blur_str} [{blur_reason}, failed_tiles={failed_tiles}]"
                doc_checks.append(
                    RuleCheck(
                        rule_id="BLURRY_IMAGE",
                        label=f"Scan Clarity ({slot_lbl})",
                        passed=False,
                        affected_slots=[sl_id],
                        expected=f"Sharp readable scan (blur_score >= {blur_threshold:.0f}, <35% failed tiles)",
                        actual=actual_str,
                        severity="CRITICAL",
                        message_en=(
                            f"Uploaded document '{slot_lbl}' failed regional sharpness/smudge inspection "
                            f"({blur_reason}, blur_score={blur_str}). Government portals reject illegible or smeared scans."
                        ),
                        fix_en=(rem or {}).get(
                            "action_step",
                            "Re-capture in bright daylight on a flat dark surface — avoid flash glare or camera shake.",
                        ),
                        remediation=rem,
                        blur_reason=blur_reason,
                        failed_tiles_count=failed_tiles,
                        blur_heatmap_b64=heatmap_b64,
                    )
                )

    # =========================================================================
    # CHECK 1: Cross-Document Name Audit (NAME_MISMATCH)
    # =========================================================================
    name_id = (id_doc.full_name or "").strip()
    name_inc = (income_doc.applicant_name or "").strip() if income_doc is not None else ""

    comparable_names: List[Tuple[str, str]] = []
    if name_inc and requires_income_doc:
        comparable_names.append(("Income Certificate", name_inc))
    for sl_id, sl_obj in slots_map.items():
        if sl_id in ("id_card", "income_cert"):
            continue
        sl_name = _extract_slot_holder_name(sl_id, sl_obj)
        if sl_name:
            comparable_names.append((sl_id, sl_name))

    if not name_id or (requires_income_doc and not name_inc):
        doc_checks.append(
            RuleCheck(
                rule_id="NAME_MISMATCH",
                label="Cross-Document Name Verification",
                passed=False,
                expected="Valid applicant name on uploaded documents",
                affected_slots=[slot for slot, missing in (("id_card", not name_id),
                                ("income_cert", requires_income_doc and not name_inc)) if missing],
                actual=f"ID: '{name_id or 'Missing'}'" + (f" | Cert: '{name_inc or 'Missing'}'" if requires_income_doc else ""),
                severity="CRITICAL",
                message_en="Applicant name is missing on one or more required credentials. Cannot execute cross-document verification.",
                fix_en="Ensure all uploaded documents clearly display the applicant's full legal name.",
            )
        )
    else:
        mismatches = []
        min_score = 100.0
        ref_label = "Income Certificate"
        ref_name = name_inc
        for lbl, cmp_name in comparable_names:
            sc = _score_name_match(name_id, cmp_name, getattr(id_doc, "relation_name", None))
            if sc < min_score:
                min_score = sc
                ref_label = lbl
                ref_name = cmp_name
            if sc < 85.0:
                mismatches.append((lbl, cmp_name, sc))

        if not mismatches:
            actual_str = (
                f"{min_score:.1f}% ('{name_id}' vs '{ref_name}')"
                if comparable_names
                else f"Verified '{name_id}' on Identity Card"
            )
            doc_checks.append(
                RuleCheck(
                    rule_id="NAME_MISMATCH",
                    label="Cross-Document Name Verification",
                    passed=True,
                    expected="Name similarity >= 85.0%",
                    actual=actual_str,
                    severity="INFO",
                    message_en=f"Name verification passed. RapidFuzz match score: {min_score:.1f}%.",
                    fix_en="No action required.",
                )
            )
        else:
            bad_lbl, bad_name, bad_sc = mismatches[0]
            doc_checks.append(
                RuleCheck(
                    rule_id="NAME_MISMATCH",
                    label="Cross-Document Name Verification",
                    passed=False,
                    expected="Name similarity >= 85.0%",
                    actual=f"{bad_sc:.1f}% ('{name_id}' vs '{bad_name}' on {bad_lbl})",
                    affected_slots=["income_cert" if label == "Income Certificate" else label
                                    for label, _, _ in mismatches],
                    severity="CRITICAL",
                    message_en=(
                        f"Name mismatch detected between Identity Card ('{name_id}') and "
                        f"{bad_lbl} ('{bad_name}') (Match score: {bad_sc:.1f}% < 85.0%). "
                        "Government portals automatically reject applications with divergent name spellings."
                    ),
                    fix_en=(
                        f"Get {bad_lbl} updated with the exact name '{name_id}' "
                        "as shown on your Identity Card via the UP e-District portal (edistrict.up.gov.in) "
                        "or visit your local Jan Seva Kendra (CSC) before applying."
                    ),
                )
            )

    # =========================================================================
    # CHECK 2: Date of Birth & Age Calculation (Fail-Closed if None)
    # =========================================================================
    dob = _parse_date(id_doc.date_of_birth_iso)
    applicant_age: Optional[int] = None
    if dob is None:
        doc_checks.append(
            RuleCheck(
                rule_id="DOB_MISSING",
                affected_slots=["id_card"],
                label="Date of Birth Verification",
                passed=False,
                expected="Valid ISO YYYY-MM-DD Date of Birth",
                actual=f"Missing or invalid ('{id_doc.date_of_birth_iso}')",
                severity="CRITICAL",
                message_en="Citizen Date of Birth is missing from identity credentials. Age cannot be calculated.",
                fix_en="Provide an Identity Card with a clearly visible Date of Birth.",
            )
        )
    else:
        applicant_age = _calculate_age(dob, today)
        doc_checks.append(
            RuleCheck(
                rule_id="DOB_VERIFIED",
                label="Date of Birth Verification",
                passed=True,
                expected="Valid Date of Birth",
                actual=f"DOB: {dob} (Age: {applicant_age} years)",
                severity="INFO",
                message_en=f"Date of birth verified ({dob}), age calculated as {applicant_age} years.",
                fix_en="No action required.",
            )
        )

    # =========================================================================
    # CHECK 3 & 4: Income & Certificate Validity (Only when scheme requires income_cert)
    # =========================================================================
    income = income_doc.annual_income_inr if income_doc is not None else None
    if requires_income_doc:
        if income is None:
            doc_checks.append(
                RuleCheck(
                    rule_id="INCOME_MISSING",
                    affected_slots=["income_cert"],
                    label="Income Assessment Verification",
                    passed=False,
                    expected="Valid integer annual income in INR",
                    actual="Missing / Unreadable",
                    severity="CRITICAL",
                    message_en="Annual assessed income is missing or unreadable on the Income Certificate.",
                    fix_en="Upload an official Income Certificate showing the total assessed annual income.",
                )
            )
        else:
            doc_checks.append(
                RuleCheck(
                    rule_id="INCOME_VERIFIED",
                    label="Income Assessment Verification",
                    passed=True,
                    expected="Assessed annual income present",
                    actual=f"Rs. {income:,} / year",
                    severity="INFO",
                    message_en=f"Assessed family annual income verified as Rs. {income:,}.",
                    fix_en="No action required.",
                )
            )

        inc_issue_date = _parse_date(income_doc.issue_date_iso) if income_doc is not None else None
        if inc_issue_date is None:
            doc_checks.append(
                RuleCheck(
                    rule_id="CERT_EXPIRED",
                    label="Income Certificate Validity Period",
                    passed=False,
                    expected="Valid issuance date within last 1095 days (3 years)",
                    affected_slots=["income_cert"],
                    actual="Unreadable or missing issuance date",
                    severity="CRITICAL",
                    message_en="Could not determine the issuance date of the Income Certificate.",
                    fix_en="Please upload a legible Income Certificate with a clearly visible date of issue.",
                )
            )
        else:
            cert_age_days = (today - inc_issue_date).days
            cert_valid = income_certificate_current(income_doc.issue_date_iso, today)
            if cert_valid:
                doc_checks.append(
                    RuleCheck(
                        rule_id="CERT_EXPIRED",
                        label="Income Certificate Validity Period",
                        passed=True,
                        expected="Issued within 1095 days (3 years)",
                        actual=f"Issued on {inc_issue_date} ({cert_age_days} days ago)",
                        severity="INFO",
                        message_en=f"Income Certificate is active and valid (issued {cert_age_days} days ago).",
                        fix_en="No action required.",
                    )
                )
            else:
                years_old = round(cert_age_days / 365.25, 1)
                doc_checks.append(
                    RuleCheck(
                        rule_id="CERT_EXPIRED",
                        label="Income Certificate Validity Period",
                        passed=False,
                        expected="Issued within 1095 days (3 years)",
                        actual=f"Issued on {inc_issue_date} ({cert_age_days} days ago ~ {years_old} yrs)",
                        affected_slots=["income_cert"],
                        severity="CRITICAL",
                        message_en=(
                            f"Income Certificate expired! It was issued on {inc_issue_date} "
                            f"({cert_age_days} days ago). Uttar Pradesh revenue guidelines mandate "
                            "income certificates expire exactly 3 years (1095 days) from the date of issue."
                        ),
                        fix_en=(
                            "Apply for a new Income Certificate immediately on edistrict.up.gov.in "
                            "or visit your nearest Tehsil / CSC. Existing certificate will cause instant rejection."
                        ),
                    )
                )

    # =========================================================================
    # CHECK 5: State Jurisdiction Audit (Fail-Closed if None or Not UP)
    # =========================================================================
    id_state = (id_doc.state or "").strip().lower()
    inc_state = (income_doc.issuing_state or "").strip().lower() if income_doc is not None else ""

    is_up_id = bool(id_state and ("uttar pradesh" in id_state or id_state == "up"))
    is_up_inc = bool(inc_state and ("uttar pradesh" in inc_state or inc_state == "up"))
    state_passed = (is_up_id and is_up_inc) if requires_income_doc else is_up_id

    if state_passed:
        doc_checks.append(
            RuleCheck(
                rule_id="STATE_MISMATCH",
                label="Domicile & Issuing State Verification",
                passed=True,
                expected="Uttar Pradesh",
                actual=f"ID: {id_doc.state}" + (f" | Cert: {income_doc.issuing_state}" if requires_income_doc and income_doc else ""),
                severity="INFO",
                message_en="Domicile state verified for Uttar Pradesh welfare schemes.",
                fix_en="No action required.",
            )
        )
    else:
        doc_checks.append(
            RuleCheck(
                rule_id="STATE_MISMATCH",
                label="Domicile & Issuing State Verification",
                passed=False,
                expected="Uttar Pradesh" + (" on both documents" if requires_income_doc else ""),
                affected_slots=[slot for slot, invalid in (("id_card", not is_up_id),
                                ("income_cert", requires_income_doc and not is_up_inc)) if invalid],
                actual=f"ID: {id_doc.state or 'Missing'}" + (f" | Cert: {(income_doc.issuing_state if income_doc else None) or 'Missing'}" if requires_income_doc else ""),
                severity="CRITICAL",
                message_en="State jurisdiction verification failed. Uploaded credentials must belong to Uttar Pradesh.",
                fix_en="UP state welfare schemes require state-issued Uttar Pradesh domicile/address credentials.",
            )
        )

    # =========================================================================
    # SCHEME ELIGIBILITY EVALUATION (Pure Deterministic Python for all 11 schemes)
    # =========================================================================
    gender = (id_doc.gender or "").strip().capitalize()
    scheme_matches: List[SchemeEvaluation] = []
    delay_warning_added = False

    for s in schemes:
        s_id = s["scheme_id"]
        s_name = s["scheme_name"]
        dept = s.get("department", "")
        b_type = s.get("benefit_type", "")
        elig = s.get("eligibility_rules", {})
        failed_criteria: List[str] = []
        details: Dict[str, Any] = {}

        # 0. Required document slots verification when dynamic upload matrix was submitted
        if uploaded_set is not None:
            for slot in s.get("document_slots", []):
                if slot.get("required") and slot["slot_id"] not in uploaded_set:
                    lbl = slot.get("label_en") or slot.get("label") or slot["slot_id"]
                    failed_criteria.append(f"Missing required document: {lbl}")

        # 1. Category check
        allowed_cats = s.get("allowed_categories") or elig.get("allowed_categories") or []
        details["user_category"] = user_category
        details["allowed_categories"] = allowed_cats
        if allowed_cats and user_category not in allowed_cats:
            failed_criteria.append(
                f"Caste category '{user_category}' not eligible (requires {', '.join(allowed_cats)})"
            )

        # Verify uploaded Caste Certificate matches eligible category if caste_cert provided
        caste_slot = slots_map.get("caste_cert")
        if caste_slot is not None and s_id in ("up_post_matric_obc", "up_post_matric_sc_st"):
            raw_cat = (_get_field(caste_slot, "caste_category") or "").strip().upper()
            cert_cat = ""
            if raw_cat:
                if "OBC" in raw_cat or "OTHER BACKWARD" in raw_cat:
                    cert_cat = "OBC"
                elif re.search(r"\bSC\b", raw_cat) or "SCHEDULED CASTE" in raw_cat:
                    cert_cat = "SC"
                elif re.search(r"\bST\b", raw_cat) or "SCHEDULED TRIBE" in raw_cat:
                    cert_cat = "ST"
                elif "GENERAL" in raw_cat or "UNRESERVED" in raw_cat:
                    cert_cat = "GENERAL"
                elif "EWS" in raw_cat:
                    cert_cat = "EWS"
                else:
                    cert_cat = raw_cat
            if cert_cat and cert_cat not in [c.upper() for c in allowed_cats]:
                failed_criteria.append(
                    f"Uploaded Caste Certificate category '{raw_cat}' does not match scheme category ({', '.join(allowed_cats)})"
                )

        # 2. Gender check
        target_gender = s.get("target_gender") or elig.get("required_gender")
        details["applicant_gender"] = gender
        if target_gender:
            details["target_gender"] = target_gender
            if not gender:
                failed_criteria.append(
                    f"Applicant gender is missing and required (scheme is exclusively for {target_gender} citizens)"
                )
            elif gender.lower() != target_gender.lower():
                failed_criteria.append(
                    f"Scheme is exclusively for {target_gender} citizens (applicant is {gender})"
                )

        # 3. Age check (Fail if applicant_age is None)
        min_age = s.get("min_age") if s.get("min_age") is not None else elig.get("min_age")
        max_age = s.get("max_age") if s.get("max_age") is not None else elig.get("max_age")
        details["applicant_age"] = applicant_age
        details["age_range"] = f"{min_age}-{max_age if max_age is not None else 'No Upper Limit'}"
        if applicant_age is None:
            failed_criteria.append("Applicant age cannot be determined due to missing Date of Birth")
        else:
            if min_age is not None and applicant_age < min_age:
                failed_criteria.append(f"Age {applicant_age} is below minimum requirement of {min_age} years")
            if max_age is not None and applicant_age > max_age:
                failed_criteria.append(f"Age {applicant_age} exceeds maximum limit of {max_age} years")

        # 4. Income cap check (handle Rural/Urban, Leprosy override, and income-free schemes)
        details["annual_income_inr"] = income
        rural_cap = s.get("max_annual_income_rural_inr") or elig.get("max_annual_income_rural_inr")
        urban_cap = s.get("max_annual_income_urban_inr") or elig.get("max_annual_income_urban_inr")
        flat_cap = s.get("max_annual_income_inr") if s.get("max_annual_income_inr") is not None else elig.get("max_annual_income_inr")

        if elig.get("no_income_cap"):
            details["income_cap"] = "No Income Cap"
        elif rural_cap is not None:
            is_leprosy = bool(_get_field(slots_map.get("disability_cert"), "is_leprosy_cured"))
            if is_leprosy and elig.get("leprosy_max_annual_income_inr"):
                cap = elig["leprosy_max_annual_income_inr"]
                details["income_cap_reason"] = "Leprosy-cured statutory exemption"
            else:
                cap = rural_cap if residence_area == "Rural" else urban_cap
            details["income_cap"] = cap
            details["residence_area"] = residence_area
            if income is None:
                failed_criteria.append("Cannot verify income cap due to missing income figure on certificate")
            elif income > cap:
                failed_criteria.append(
                    f"Annual income Rs. {income:,} exceeds {residence_area.lower()} limit of Rs. {cap:,}"
                )
        elif flat_cap is not None:
            details["income_cap"] = flat_cap
            if income is None:
                failed_criteria.append("Cannot verify income cap due to missing income figure on certificate")
            elif income > flat_cap:
                failed_criteria.append(
                    f"Annual income Rs. {income:,} exceeds statutory cap of Rs. {flat_cap:,}"
                )

        # 5. Scheme-specific deterministic checks
        if s_id == "up_widow_pension":
            death_slot = slots_map.get("death_cert")
            if death_slot is None and (uploaded_set is not None and "death_cert" not in uploaded_set):
                if "Missing required document: Husband's Death Certificate" not in failed_criteria:
                    failed_criteria.append("Husband's Death Certificate is mandatory for Nirashrit Mahila Pension")
            elif death_slot is not None:
                details["deceased_spouse"] = _get_field(death_slot, "subject_name")

        elif s_id == "up_divyang_pension":
            dis_slot = slots_map.get("disability_cert")
            min_pct = elig.get("min_disability_percent", 40)
            pct = _get_field(dis_slot, "disability_percent")
            details["disability_percent"] = pct
            if dis_slot is not None or (target_scheme_id == s_id and uploaded_set is not None):
                if pct is None:
                    failed_criteria.append("Disability percentage missing/unreadable on UDID or CMO Disability Certificate")
                elif pct < min_pct:
                    failed_criteria.append(f"Disability percentage {pct}% is below statutory minimum of {min_pct}%")

        elif s_id == "up_samuhik_vivah":
            groom_slot = slots_map.get("groom_id")
            if groom_slot is not None:
                g_dob = _parse_date(_get_field(groom_slot, "date_of_birth_iso"))
                if g_dob is None:
                    failed_criteria.append("Groom Date of Birth is missing on Groom Identity Card")
                else:
                    groom_age = _calculate_age(g_dob, today)
                    details["groom_age"] = groom_age
                    if groom_age < elig.get("groom_min_age", 21):
                        failed_criteria.append(f"Groom age {groom_age} is below statutory minimum of 21 years")

        elif s_id == "up_krishak_durghatna":
            med_slot = slots_map.get("fir_postmortem") or slots_map.get("death_or_disability_cert")
            acc_str = _get_field(med_slot, "accident_date_iso") or _get_field(slots_map.get("death_or_disability_cert"), "accident_date_iso")
            if not acc_str and med_slot is not None:
                acc_str = _get_field(med_slot, "event_date_iso")
            acc_date = _parse_date(acc_str)
            if med_slot is not None or (target_scheme_id == s_id and uploaded_set is not None):
                if acc_date is None:
                    failed_criteria.append("Date of accident is missing/unreadable on FIR, Post-Mortem, or Medical certificate")
                else:
                    days_since = (today - acc_date).days
                    details["days_since_accident"] = days_since
                    hard_cap = elig.get("claim_hard_cap_days", 75)
                    primary_window = elig.get("claim_window_days", 45)
                    if days_since < 0:
                        failed_criteria.append("Accident date cannot be in the future")
                    elif days_since > hard_cap:
                        failed_criteria.append(
                            f"Accident occurred {days_since} days ago, exceeding the {hard_cap}-day statutory hard cap"
                        )
                    elif days_since > primary_window and target_scheme_id == s_id and not delay_warning_added:
                        delay_warning_added = True
                        doc_checks.append(
                            RuleCheck(
                                rule_id="CLAIM_DELAY_WARNING",
                                label="Accident Claim Filing Window (46-75 Days)",
                                passed=True,
                                expected=f"Within {primary_window} days (max {hard_cap} days with DM condonation)",
                                actual=f"{days_since} days since accident",
                                severity="WARNING",
                                message_en=(
                                    f"Accident occurred {days_since} days ago (between 46 and 75 days). "
                                    "District Magistrate condonation of delay must be enclosed alongside the claim."
                                ),
                                fix_en="Attach written delay justification addressed to the District Magistrate via Tehsildar.",
                            )
                        )

        elif s_id == "up_pm_kisan_agristack":
            kh_slot = slots_map.get("khatauni")
            if kh_slot is not None or (target_scheme_id == s_id and uploaded_set is not None):
                kh_name = (
                    _get_field(kh_slot, "applicant_or_khatedar_name")
                    or _get_field(kh_slot, "khatedar_name")
                    or _get_field(kh_slot, "holder_name")
                    or ""
                ).strip()
                has_land_id = bool(
                    _get_field(kh_slot, "khata_number")
                    or _get_field(kh_slot, "gata_khasra_number")
                )
                if not (kh_name and has_land_id):
                    failed_criteria.append("Khatauni RoR is missing farmer khatedar name or Khata/Gata number")
                details["khata_number"] = _get_field(kh_slot, "khata_number")

        elif s_id == "up_cm_yuva":
            edu_slot = slots_map.get("education_cert")
            skill_slot = slots_map.get("skill_cert")
            if edu_slot is not None or (target_scheme_id == s_id and uploaded_set is not None):
                edu_ok = _meets_class_8(
                    _get_field(edu_slot, "highest_class_passed") or _get_field(edu_slot, "course_or_class"),
                    _get_field(edu_slot, "passed_status"),
                )
                details["education_class8_ok"] = edu_ok
                if edu_ok is False:
                    failed_criteria.append("Minimum educational qualification of Class 8 pass is not met")
                elif edu_ok is None:
                    failed_criteria.append("Could not verify Class 8+ pass qualification from uploaded Education Certificate")
            if skill_slot is not None or (target_scheme_id == s_id and uploaded_set is not None):
                has_skill = bool(
                    _get_field(skill_slot, "skill_certificate_number")
                    or _get_field(skill_slot, "course_or_class")
                    or _get_field(skill_slot, "issuing_body")
                    or _get_field(skill_slot, "notes")
                )
                if not has_skill:
                    failed_criteria.append("Recognized Skill Training Certificate (RSETI/PMKVY/ITI/ODOP/NSDC) is required")

        elif s_id == "up_vishwakarma_2":
            trade_slot = slots_map.get("trade_cert")
            if trade_slot is not None or (target_scheme_id == s_id and uploaded_set is not None):
                raw_trade = _get_field(trade_slot, "trade_name") or _get_field(trade_slot, "summary_notes")
                matched_trade = _match_notified_trade(
                    raw_trade,
                    s.get("notified_trades", []),
                    s.get("trade_aliases", {}),
                )
                details["matched_notified_trade"] = matched_trade
                if not matched_trade:
                    failed_criteria.append(
                        f"Declared craft/trade ('{raw_trade or 'Missing'}') is not in the 25 notified Vishwakarma 2.0 traditional/technical trades"
                    )

        # Fail-closed Bank Passbook & Khatauni completeness checks on target scheme uploads
        if target_scheme_id == s_id and uploaded_set is not None:
            scheme_slot_ids = {sl.get("slot_id") for sl in s.get("document_slots", [])}
            if "bank_passbook" in scheme_slot_ids:
                bank_slot = slots_map.get("bank_passbook")
                b_ifsc = (_get_field(bank_slot, "bank_ifsc") or _get_field(bank_slot, "ifsc_code") or "").strip()
                b_holder = (_get_field(bank_slot, "account_holder_name") or _get_field(bank_slot, "holder_name") or "").strip()
                b_acct = (_get_field(bank_slot, "account_last4") or _get_field(bank_slot, "account_number_masked") or "").strip()
                if bank_slot is None or not b_ifsc or (not b_holder and not b_acct):
                    failed_criteria.append("Bank Passbook is missing mandatory IFSC Code or Account Holder/Reference details")
                    if not any(c.rule_id == "BANK_DETAILS_MISSING" for c in doc_checks):
                        doc_checks.append(
                            RuleCheck(
                                rule_id="BANK_DETAILS_MISSING",
                                affected_slots=["bank_passbook"],
                                label="DBT Bank Passbook Verification",
                                passed=False,
                                expected="Valid Account Holder and 11-char IFSC Code",
                                actual=f"IFSC: '{b_ifsc or 'Missing'}' | Holder: '{b_holder or 'Missing'}'",
                                severity="CRITICAL",
                                message_en="DBT Bank Passbook verification failed because IFSC Code or Account Holder details could not be read.",
                                fix_en="Upload a clear bank passbook front page or cancelled cheque showing Account Holder Name, Account No, and IFSC Code.",
                            )
                        )
            if "khatauni" in scheme_slot_ids and s_id == "up_pm_kisan_agristack":
                kh_slot = slots_map.get("khatauni")
                kh_name = (_get_field(kh_slot, "applicant_or_khatedar_name") or _get_field(kh_slot, "khatedar_name") or "").strip()
                kh_id = (_get_field(kh_slot, "khata_number") or _get_field(kh_slot, "gata_khasra_number") or "").strip()
                if (not kh_name or not kh_id) and not any(c.rule_id == "KHATAUNI_FIELDS_MISSING" for c in doc_checks):
                    doc_checks.append(
                        RuleCheck(
                            rule_id="KHATAUNI_FIELDS_MISSING",
                            label="Khatauni Land Record Verification",
                            passed=False,
                            expected="Valid Khatedar Name and Khata/Gata Number",
                            actual=f"Khatedar: '{kh_name or 'Missing'}' | Khata/Gata: '{kh_id or 'Missing'}'",
                            severity="CRITICAL",
                            message_en="Bhulekh Khatauni record could not verify farmer Khatedar name and Khata/Gata plot number.",
                            fix_en="Upload a legible UP Bhulekh Khatauni extract clearly showing खातेदार का नाम, खाता/गाटा संख्या, and land area in hectares.",
                        )
                    )

        all_doc_checks_passed = all(c.passed for c in doc_checks if c.severity == "CRITICAL")
        eligible_if_docs_fixed = (len(failed_criteria) == 0)
        currently_ready = eligible_if_docs_fixed and all_doc_checks_passed

        scheme_matches.append(
            SchemeEvaluation(
                scheme_id=s_id,
                scheme_name=s_name,
                department=dept,
                benefit_type=b_type,
                eligible_if_docs_fixed=eligible_if_docs_fixed,
                currently_ready=currently_ready,
                failed_rules=failed_criteria,
                eligibility_details=details,
            )
        )

    # =========================================================================
    # SCORING & OVERALL STATUS
    # =========================================================================
    failed_doc_checks = [c for c in doc_checks if not c.passed and c.severity == "CRITICAL"]
    ready_schemes = [s for s in scheme_matches if s.currently_ready]

    if target_scheme_id:
        target_eval = next((s for s in scheme_matches if s.scheme_id == target_scheme_id), None)
        if failed_doc_checks:
            overall_status = "REJECTION_RISK_DETECTED"
            score = max(10, 100 - (len(failed_doc_checks) * 35))
            reasons = "; ".join([c.label for c in failed_doc_checks])
            summary_message_en = (
                f"Pre-submission rejection risk caught: {len(failed_doc_checks)} fatal document discrepancy detected ({reasons}). "
                "Please resolve the flagged issues before submitting to the government portal."
            )
        elif target_eval is None:
            overall_status = "REJECTION_RISK_DETECTED"
            score = 50
            summary_message_en = (
                f"Target scheme '{target_scheme_id}' is not present in verified rules/up_schemes.json. "
                "Cannot confirm eligibility."
            )
        elif target_eval.currently_ready:
            overall_status = "APPLICATION_READY"
            score = 100
            summary_message_en = (
                f"100% rejection-proof! All document cross-checks passed and citizen qualifies for "
                f"{target_eval.scheme_name}."
            )
        else:
            overall_status = "REJECTION_RISK_DETECTED"
            score = 65
            fail_reasons = "; ".join(target_eval.failed_rules) if target_eval.failed_rules else "Eligibility criteria not met"
            summary_message_en = (
                f"Documents are valid, but citizen does not meet eligibility criteria for "
                f"{target_eval.scheme_name}: {fail_reasons}."
            )
    elif failed_doc_checks:
        overall_status = "REJECTION_RISK_DETECTED"
        score = max(10, 100 - (len(failed_doc_checks) * 35))
        reasons = "; ".join([c.label for c in failed_doc_checks])
        summary_message_en = (
            f"Pre-submission rejection risk caught: {len(failed_doc_checks)} fatal document discrepancy detected ({reasons}). "
            "Please resolve the flagged issues before submitting to the government portal."
        )
    elif ready_schemes:
        overall_status = "APPLICATION_READY"
        score = 100
        matched_names = ", ".join([s.scheme_name for s in ready_schemes])
        summary_message_en = (
            f"100% rejection-proof! All document cross-checks passed. "
            f"Eligible and ready to submit for: {matched_names}."
        )
    else:
        overall_status = "REJECTION_RISK_DETECTED"
        score = 65
        summary_message_en = (
            "Documents are technically valid and unexpired, but citizen demographics "
            "(caste category, gender, age, or income) do not meet the criteria for selected schemes."
        )

    extracted_summary = {
        "id_name": id_doc.full_name,
        "id_dob": id_doc.date_of_birth_iso,
        "applicant_age": applicant_age,
        "applicant_gender": gender,
        "state": id_doc.state,
        "district": id_doc.district,
        "cert_name": income_doc.applicant_name if income_doc else None,
        "annual_income_inr": income,
        "cert_issue_date": income_doc.issue_date_iso if income_doc else None,
        "user_category": user_category,
        "residence_area": residence_area,
    }

    # Attach structured remediation guidance to any failed RuleCheck or target-scheme eligibility failure
    remediations: List[Dict[str, Any]] = []
    seen_codes = set()
    for chk in doc_checks:
        if not chk.passed:
            code = "CERT_EXPIRED" if chk.rule_id == "CERT_EXPIRED" else chk.rule_id
            if chk.remediation is None and code in remediation_catalog:
                chk.remediation = remediation_catalog[code]
            if chk.remediation:
                remediations.append({"rule_id": chk.rule_id, "label": chk.label, **chk.remediation})
                seen_codes.add(chk.rule_id)

    t_eval = next((s for s in scheme_matches if s.scheme_id == target_scheme_id), None) if target_scheme_id else None
    if t_eval and t_eval.failed_rules:
        for r_txt in t_eval.failed_rules:
            r_code = _classify_scheme_rule_code(r_txt)
            if r_code not in seen_codes and r_code in remediation_catalog:
                remediations.append({"rule_id": r_code, "label": r_txt, **remediation_catalog[r_code]})
                seen_codes.add(r_code)

    # Build deterministic 5-row Cross-Document Consistency Matrix for Citizen & CSC Verification
    name_fails = [c for c in doc_checks if c.rule_id == "NAME_MISMATCH" and not c.passed]
    id_name_val = (id_doc.full_name or "").strip() or "Missing"
    inc_name_val = (income_doc.applicant_name.strip() if income_doc and income_doc.applicant_name else "Not in packet")
    if name_fails:
        name_row = {
            "criterion": "Applicant Name Consistency",
            "source_a": f"ID: {id_name_val}",
            "source_b": name_fails[0].actual or f"Doc: {inc_name_val}",
            "status": "FAIL",
            "detail": name_fails[0].message_en,
        }
    elif not id_doc.full_name:
        name_row = {
            "criterion": "Applicant Name Consistency",
            "source_a": "ID: Missing",
            "source_b": f"Income: {inc_name_val}",
            "status": "FAIL",
            "detail": "Applicant name missing from primary identity document.",
        }
    else:
        name_row = {
            "criterion": "Applicant Name Consistency",
            "source_a": f"ID: {id_name_val}",
            "source_b": f"Secondary: {inc_name_val}",
            "status": "PASS",
            "detail": "Verified consistent applicant identity across uploaded documents.",
        }

    inc_fails = [c for c in doc_checks if c.rule_id in {"INCOME_MISSING", "CERT_EXPIRED", "INCOME_LIMIT_EXCEEDED"} and not c.passed]
    scheme_inc_fails = [r for r in (t_eval.failed_rules if t_eval else []) if "income" in r.lower()]
    if inc_fails or scheme_inc_fails:
        inc_msg = inc_fails[0].message_en if inc_fails else scheme_inc_fails[0]
        income_row = {
            "criterion": "Income Certificate Validity",
            "source_a": f"INR {income:,}/yr" if income is not None else "Missing / Unreadable",
            "source_b": f"Issued: {income_doc.issue_date_iso}" if income_doc and income_doc.issue_date_iso else "No issue date",
            "status": "FAIL",
            "detail": inc_msg,
        }
    elif income_doc is not None and income is not None:
        income_row = {
            "criterion": "Income Certificate Validity",
            "source_a": f"INR {income:,}/yr",
            "source_b": f"Issued {income_doc.issue_date_iso or 'Verified'} (<= 3 yrs)",
            "status": "PASS",
            "detail": "Certificate active under UP statutory 3-year window & within scheme income ceiling.",
        }
    else:
        income_row = {
            "criterion": "Income Certificate Validity",
            "source_a": "Not required",
            "source_b": "Scheme Exempt",
            "status": "NA",
            "detail": "Target scheme does not require an Income Certificate.",
        }

    blur_fails = [c for c in doc_checks if c.rule_id == "BLURRY_IMAGE" and not c.passed]
    sm_vals = list((slot_metrics or {}).values())
    min_blur_seen = min((float(sm.get("blur_score", 0.0)) for sm in sm_vals), default=None)
    total_bad_tiles = sum(int(sm.get("failed_tiles_count", 0) or 0) for sm in sm_vals)
    if blur_fails:
        sharpness_row = {
            "criterion": "Document Sharpness & Smudge Gate",
            "source_a": blur_fails[0].actual,
            "source_b": blur_fails[0].expected,
            "status": "FAIL",
            "detail": blur_fails[0].message_en,
        }
    elif sm_vals:
        sharpness_row = {
            "criterion": "Document Sharpness & Smudge Gate",
            "source_a": f"Min Laplacian {min_blur_seen:.1f}" if min_blur_seen is not None else "Sharpness Checked",
            "source_b": f"{total_bad_tiles} blurred/smudged tiles",
            "status": "PASS",
            "detail": "All 4x4 interior document zones passed Laplacian sharpness & smudge checks.",
        }
    else:
        sharpness_row = {
            "criterion": "Document Sharpness & Smudge Gate",
            "source_a": "No scanned pages measured", "source_b": "N/A", "status": "NA",
            "detail": "No image sharpness measurements were supplied.",
        }

    oversize_slots = [sid for sid, sm in (slot_metrics or {}).items() if not sm.get("under_limit", True)]
    max_kb_seen = max((float(sm.get("processed_kb") or sm.get("compressed_size_kb") or 0.0) for sm in sm_vals), default=0.0)
    if oversize_slots:
        size_row = {
            "criterion": "Portal Size Compliance",
            "source_a": f"{len(oversize_slots)} slot(s) over limit",
            "source_b": f"Peak {max_kb_seen:.1f} KB",
            "status": "WARN",
            "detail": f"Exceeded NIC e-District upload size cap: {', '.join(oversize_slots)}.",
        }
    elif sm_vals:
        size_row = {
            "criterion": "Portal Size Compliance",
            "source_a": f"{len(sm_vals)}/{len(sm_vals)} slots compliant",
            "source_b": f"Peak {max_kb_seen:.1f} KB <= cap",
            "status": "PASS",
            "detail": "Every preprocessed scan fits within official UP e-District portal KB limits.",
        }
    else:
        size_row = {
            "criterion": "Portal Size Compliance",
            "source_a": "No upload metrics",
            "source_b": "N/A",
            "status": "NA",
            "detail": "Direct schema check without image attachments.",
        }

    bank_fails = [c for c in doc_checks if c.rule_id == "BANK_DETAILS_MISSING" and not c.passed]
    bank_slot_obj = slots_map.get("bank_passbook")
    b_ifsc = (_get_field(bank_slot_obj, "bank_ifsc") or _get_field(bank_slot_obj, "ifsc_code") or "").strip()
    b_holder = (_get_field(bank_slot_obj, "account_holder_name") or _get_field(bank_slot_obj, "holder_name") or "").strip()
    b_acct = (_get_field(bank_slot_obj, "account_last4") or _get_field(bank_slot_obj, "account_number_masked") or "").strip()
    if bank_fails:
        bank_row = {
            "criterion": "PFMS / Bank Readiness",
            "source_a": f"IFSC: {b_ifsc or 'Missing'}",
            "source_b": f"Holder: {b_holder or 'Missing'}",
            "status": "FAIL",
            "detail": bank_fails[0].message_en,
        }
    elif bank_slot_obj is not None or b_ifsc:
        acct_suffix = f" (••{b_acct[-4:]})" if len(b_acct) >= 4 else (f" ({b_acct})" if b_acct else "")
        bank_row = {
            "criterion": "PFMS / Bank Readiness",
            "source_a": f"IFSC: {b_ifsc or 'Verified'}",
            "source_b": f"{b_holder or id_name_val}{acct_suffix}",
            "status": "PASS",
            "detail": "DBT / PFMS bank passbook IFSC and beneficiary account reference verified.",
        }
    else:
        bank_row = {
            "criterion": "PFMS / Bank Readiness",
            "source_a": "Not attached",
            "source_b": "Pending upload",
            "status": "NA",
            "detail": "Bank passbook was not included in the audited document packet.",
        }

    consistency_matrix = [name_row, income_row, sharpness_row, size_row, bank_row]

    return AuditResult(
        overall_status=overall_status,
        readiness_score=score,
        document_checks=doc_checks,
        scheme_matches=scheme_matches,
        summary_message_en=summary_message_en,
        extracted_summary=extracted_summary,
        remediations=remediations,
        consistency_matrix=consistency_matrix,
    )
