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
from typing import Any, Dict, List, Optional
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
    message_localized: Optional[str] = None
    fix_localized: Optional[str] = None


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


def load_schemes_config(config_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Load declarative scheme rules from JSON."""
    if config_path is None:
        base_dir = Path(__file__).resolve().parent.parent
        config_path = str(base_dir / "rules" / "up_schemes.json")
    
    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("schemes", [])


def audit_citizen_application(
    id_doc: IdentityDocData,
    income_doc: IncomeCertData,
    user_category: str = "OBC",
    residence_area: str = "Rural",
    as_of_date: Optional[date] = None,
    schemes_config_path: Optional[str] = None,
    target_scheme_id: Optional[str] = None,
) -> AuditResult:
    """
    Execute 100% deterministic cross-document validation and welfare scheme matching.
    
    Fail-Closed Policy:
    Fails closed if date_of_birth_iso, annual_income_inr, state, or issuing_state is missing/None.
    """
    today = as_of_date or date.today()
    doc_checks: List[RuleCheck] = []
    
    # =========================================================================
    # CHECK 1: Cross-Document Name Audit (NAME_MISMATCH)
    # =========================================================================
    name_id = (id_doc.full_name or "").strip()
    name_inc = (income_doc.applicant_name or "").strip()
    
    if not name_id or not name_inc:
        doc_checks.append(
            RuleCheck(
                rule_id="NAME_MISMATCH",
                label="Cross-Document Name Verification",
                passed=False,
                expected="Valid applicant name on both documents",
                actual=f"ID: '{name_id or 'Missing'}' | Cert: '{name_inc or 'Missing'}'",
                severity="CRITICAL",
                message_en="Applicant name is missing on one or both credentials. Cannot execute cross-document verification.",
                fix_en="Ensure both documents clearly display the applicant's full legal name.",
            )
        )
    else:
        fuzz_score = fuzz.token_sort_ratio(name_id, name_inc)
        name_passed = fuzz_score >= 85.0
        
        if name_passed:
            doc_checks.append(
                RuleCheck(
                    rule_id="NAME_MISMATCH",
                    label="Cross-Document Name Verification",
                    passed=True,
                    expected="Name similarity ≥ 85.0%",
                    actual=f"{fuzz_score:.1f}% ('{name_id}' vs '{name_inc}')",
                    severity="INFO",
                    message_en=f"Name verification passed. RapidFuzz match score: {fuzz_score:.1f}%.",
                    fix_en="No action required.",
                )
            )
        else:
            doc_checks.append(
                RuleCheck(
                    rule_id="NAME_MISMATCH",
                    label="Cross-Document Name Verification",
                    passed=False,
                    expected="Name similarity ≥ 85.0%",
                    actual=f"{fuzz_score:.1f}% ('{name_id}' vs '{name_inc}')",
                    severity="CRITICAL",
                    message_en=(
                        f"Name mismatch detected between Identity Card ('{name_id}') and "
                        f"Income Certificate ('{name_inc}') (Match score: {fuzz_score:.1f}% < 85.0%). "
                        "Government portals automatically reject applications with divergent name spellings."
                    ),
                    fix_en=(
                        f"Get your Income Certificate updated with the exact name '{name_id}' "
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
    # CHECK 3: Annual Income Assessment (Fail-Closed if None)
    # =========================================================================
    income = income_doc.annual_income_inr
    if income is None:
        doc_checks.append(
            RuleCheck(
                rule_id="INCOME_MISSING",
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
                actual=f"₹{income:,} / year",
                severity="INFO",
                message_en=f"Assessed family annual income verified as ₹{income:,}.",
                fix_en="No action required.",
            )
        )

    # =========================================================================
    # CHECK 4: Certificate Validity Audit (CERT_EXPIRED)
    # =========================================================================
    inc_issue_date = _parse_date(income_doc.issue_date_iso)
    if inc_issue_date is None:
        doc_checks.append(
            RuleCheck(
                rule_id="CERT_EXPIRED",
                label="Income Certificate Validity Period",
                passed=False,
                expected="Valid issuance date within last 1095 days (3 years)",
                actual="Unreadable or missing issuance date",
                severity="CRITICAL",
                message_en="Could not determine the issuance date of the Income Certificate.",
                fix_en="Please upload a legible Income Certificate with a clearly visible date of issue.",
            )
        )
    else:
        cert_age_days = (today - inc_issue_date).days
        cert_valid = 0 <= cert_age_days <= 1095
        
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
                    actual=f"Issued on {inc_issue_date} ({cert_age_days} days ago ≈ {years_old} yrs)",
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
    inc_state = (income_doc.issuing_state or "").strip().lower()
    
    is_up_id = bool(id_state and ("uttar pradesh" in id_state or id_state == "up"))
    is_up_inc = bool(inc_state and ("uttar pradesh" in inc_state or inc_state == "up"))
    state_passed = is_up_id and is_up_inc
    
    if state_passed:
        doc_checks.append(
            RuleCheck(
                rule_id="STATE_MISMATCH",
                label="Domicile & Issuing State Verification",
                passed=True,
                expected="Uttar Pradesh",
                actual=f"ID: {id_doc.state} | Cert: {income_doc.issuing_state}",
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
                expected="Uttar Pradesh on both documents",
                actual=f"ID: {id_doc.state or 'Missing'} | Cert: {income_doc.issuing_state or 'Missing'}",
                severity="CRITICAL",
                message_en="State jurisdiction verification failed. Both documents must explicitly belong to Uttar Pradesh.",
                fix_en="UP state welfare schemes require state-issued domicile and income credentials.",
            )
        )

    # =========================================================================
    # SCHEME ELIGIBILITY EVALUATION (Pure Deterministic Python)
    # =========================================================================
    schemes = load_schemes_config(schemes_config_path)
    all_doc_checks_passed = all(c.passed for c in doc_checks if c.severity == "CRITICAL")
    gender = (id_doc.gender or "").strip().capitalize()
    
    scheme_matches: List[SchemeEvaluation] = []
    
    for s in schemes:
        s_id = s["scheme_id"]
        s_name = s["scheme_name"]
        dept = s.get("department", "")
        b_type = s.get("benefit_type", "")
        failed_criteria = []
        details = {}
        
        # 1. Category check
        allowed_cats = s.get("allowed_categories", [])
        details["user_category"] = user_category
        details["allowed_categories"] = allowed_cats
        if user_category not in allowed_cats:
            failed_criteria.append(
                f"Caste category '{user_category}' not eligible (requires {', '.join(allowed_cats)})"
            )
            
        # 2. Gender check (e.g. MKSY reserved for female child; fail closed if missing)
        target_gender = s.get("required_gender") or s.get("target_gender")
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
        min_age = s.get("min_age")
        max_age = s.get("max_age")
        details["applicant_age"] = applicant_age
        details["age_range"] = f"{min_age}-{max_age}"
        if applicant_age is None:
            failed_criteria.append("Applicant age cannot be determined due to missing Date of Birth")
        else:
            if min_age is not None and applicant_age < min_age:
                failed_criteria.append(f"Age {applicant_age} is below minimum requirement of {min_age} years")
            if max_age is not None and applicant_age > max_age:
                failed_criteria.append(f"Age {applicant_age} exceeds maximum limit of {max_age} years")
                
        # 4. Income cap check (Fail if income is None)
        details["annual_income_inr"] = income
        if income is None:
            failed_criteria.append("Cannot verify income cap due to missing income figure on certificate")
        else:
            if "max_annual_income_inr" in s:
                cap = s["max_annual_income_inr"]
                details["income_cap"] = cap
                if income > cap:
                    failed_criteria.append(f"Annual income ₹{income:,} exceeds statutory cap of ₹{cap:,}")
            elif "max_annual_income_rural_inr" in s:
                cap = s["max_annual_income_rural_inr"] if residence_area == "Rural" else s["max_annual_income_urban_inr"]
                details["income_cap"] = cap
                details["residence_area"] = residence_area
                if income > cap:
                    failed_criteria.append(f"Annual income ₹{income:,} exceeds {residence_area.lower()} limit of ₹{cap:,}")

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
        "cert_name": income_doc.applicant_name,
        "annual_income_inr": income,
        "cert_issue_date": income_doc.issue_date_iso,
        "user_category": user_category,
        "residence_area": residence_area,
    }

    return AuditResult(
        overall_status=overall_status,
        readiness_score=score,
        document_checks=doc_checks,
        scheme_matches=scheme_matches,
        summary_message_en=summary_message_en,
        extracted_summary=extracted_summary,
    )
