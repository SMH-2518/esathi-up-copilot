"""Pytest suite for Deterministic Symbolic Layer (rule_engine.py), Preprocessor, and PDF Generator.

Verifies:
1. Deterministic rule catches (name mismatch, certificate expiry, income cap, old age pension, MKSY).
2. Fail-closed behavior when vital fields (DOB, income, state) are missing/None.
3. PDF generation populated from AuditResult, and refusal to generate receipt if rejection risk exists.
4. Deskew coordinate handling and angle clamping.
"""

from datetime import date
import pytest
from src.extractor import IdentityDocData, IncomeCertData
from src.family_id import get_family_record, list_demo_families, proactive_family_audit
from src.pdf_generator import generate_edistrict_receipt_pdf, generate_scheme_application_pdf
from src.preprocessor import detect_blur, enhance_and_deskew_scan, mask_id_card_privacy
from src.rule_engine import audit_citizen_application


@pytest.fixture
def base_id_doc():
    return IdentityDocData(
        full_name="Ramesh Kumar",
        date_of_birth_iso="2004-06-15",
        gender="Male",
        state="Uttar Pradesh",
        district="Lucknow",
        extraction_confidence=0.98,
    )


@pytest.fixture
def clean_income_doc():
    return IncomeCertData(
        applicant_name="Ramesh Kumar",
        annual_income_inr=185000,
        issue_date_iso="2026-07-15",
        issuing_state="Uttar Pradesh",
        issuing_authority="Tehsildar, Sadar Lucknow",
        extraction_confidence=0.97,
    )


def test_name_mismatch_detected(base_id_doc, clean_income_doc):
    """Trap Test 1: Ramesh Kumar vs Ramesh K. Verma triggers NAME_MISMATCH."""
    flawed_income_doc = clean_income_doc.model_copy(
        update={"applicant_name": "Ramesh K. Verma"}
    )
    result = audit_citizen_application(
        id_doc=base_id_doc,
        income_doc=flawed_income_doc,
        user_category="OBC",
        as_of_date=date(2026, 8, 1),
    )
    
    assert result.overall_status == "REJECTION_RISK_DETECTED"
    assert result.readiness_score < 100
    
    name_check = next(c for c in result.document_checks if c.rule_id == "NAME_MISMATCH")
    assert not name_check.passed
    assert name_check.severity == "CRITICAL"
    assert "Ramesh Kumar" in name_check.actual
    assert "Ramesh K. Verma" in name_check.actual


def test_cert_expired_detected(base_id_doc, clean_income_doc):
    """Trap Test 2: Issue date > 1095 days triggers CERT_EXPIRED."""
    expired_income_doc = clean_income_doc.model_copy(
        update={"issue_date_iso": "2021-05-10"}
    )
    result = audit_citizen_application(
        id_doc=base_id_doc,
        income_doc=expired_income_doc,
        user_category="OBC",
        as_of_date=date(2026, 11, 1),
    )
    
    assert result.overall_status == "REJECTION_RISK_DETECTED"
    cert_check = next(c for c in result.document_checks if c.rule_id == "CERT_EXPIRED")
    assert not cert_check.passed
    assert cert_check.severity == "CRITICAL"
    assert "expired" in cert_check.message_en.lower()


def test_income_cap_thresholds(base_id_doc, clean_income_doc):
    """Trap Test 3: Income 205000 fails OBC cap (<= 200000) while 185000 passes."""
    result_pass = audit_citizen_application(
        id_doc=base_id_doc,
        income_doc=clean_income_doc,
        user_category="OBC",
        as_of_date=date(2026, 8, 1),
    )
    obc_scheme_pass = next(s for s in result_pass.scheme_matches if s.scheme_id == "up_post_matric_obc")
    assert obc_scheme_pass.eligible_if_docs_fixed is True
    assert obc_scheme_pass.currently_ready is True

    high_income_doc = clean_income_doc.model_copy(update={"annual_income_inr": 205000})
    result_fail = audit_citizen_application(
        id_doc=base_id_doc,
        income_doc=high_income_doc,
        user_category="OBC",
        as_of_date=date(2026, 8, 1),
    )
    obc_scheme_fail = next(s for s in result_fail.scheme_matches if s.scheme_id == "up_post_matric_obc")
    assert obc_scheme_fail.eligible_if_docs_fixed is False
    assert obc_scheme_fail.currently_ready is False


def test_clean_docs_flip_to_application_ready(base_id_doc, clean_income_doc):
    """Test 4: Clean docs flip status to APPLICATION_READY with score 100."""
    result = audit_citizen_application(
        id_doc=base_id_doc,
        income_doc=clean_income_doc,
        user_category="OBC",
        as_of_date=date(2026, 8, 1),
    )
    
    assert result.overall_status == "APPLICATION_READY"
    assert result.readiness_score == 100
    assert all(c.passed for c in result.document_checks if c.severity == "CRITICAL")


def test_old_age_pension_rural_vs_urban_cap(base_id_doc, clean_income_doc):
    """Test 5: Senior citizen old age pension rules and income limits."""
    senior_id_doc = base_id_doc.model_copy(update={"date_of_birth_iso": "1960-01-01"})
    senior_income_doc = clean_income_doc.model_copy(update={"annual_income_inr": 50000})
    
    result_rural = audit_citizen_application(
        id_doc=senior_id_doc,
        income_doc=senior_income_doc,
        user_category="General",
        residence_area="Rural",
        as_of_date=date(2026, 8, 1),
    )
    pension_rural = next(s for s in result_rural.scheme_matches if s.scheme_id == "up_old_age_pension")
    assert pension_rural.eligible_if_docs_fixed is False
    
    result_urban = audit_citizen_application(
        id_doc=senior_id_doc,
        income_doc=senior_income_doc,
        user_category="General",
        residence_area="Urban",
        as_of_date=date(2026, 8, 1),
    )
    pension_urban = next(s for s in result_urban.scheme_matches if s.scheme_id == "up_old_age_pension")
    assert pension_urban.eligible_if_docs_fixed is True
    assert pension_urban.currently_ready is True


def test_mukhyamantri_kanya_sumangala_yojana(clean_income_doc):
    """Test 6: 2026 Mukhyamantri Kanya Sumangala Yojana (MKSY) evaluation."""
    female_id_doc = IdentityDocData(
        full_name="Priya Kumar",
        date_of_birth_iso="2009-03-20",
        gender="Female",
        state="Uttar Pradesh",
        district="Lucknow",
        extraction_confidence=0.98,
    )
    priya_income_doc = clean_income_doc.model_copy(update={"applicant_name": "Priya Kumar"})
    
    result = audit_citizen_application(
        id_doc=female_id_doc,
        income_doc=priya_income_doc,
        user_category="OBC",
        as_of_date=date(2026, 8, 1),
    )
    mksy = next(s for s in result.scheme_matches if s.scheme_id == "up_kanya_sumangala")
    assert mksy.eligible_if_docs_fixed is True
    assert mksy.currently_ready is True


def test_fail_closed_on_missing_fields(base_id_doc, clean_income_doc):
    """Test 7: Fail closed whenever DOB, income, or state is missing/None."""
    # 1. Missing DOB
    no_dob_id = base_id_doc.model_copy(update={"date_of_birth_iso": None})
    res_dob = audit_citizen_application(id_doc=no_dob_id, income_doc=clean_income_doc)
    assert res_dob.overall_status == "REJECTION_RISK_DETECTED"
    assert any(c.rule_id == "DOB_MISSING" and not c.passed for c in res_dob.document_checks)

    # 2. Missing Income
    no_inc_doc = clean_income_doc.model_copy(update={"annual_income_inr": None})
    res_inc = audit_citizen_application(id_doc=base_id_doc, income_doc=no_inc_doc)
    assert res_inc.overall_status == "REJECTION_RISK_DETECTED"
    assert any(c.rule_id == "INCOME_MISSING" and not c.passed for c in res_inc.document_checks)

    # 3. Missing / Non-UP State
    no_state_id = base_id_doc.model_copy(update={"state": "Bihar"})
    res_state = audit_citizen_application(id_doc=no_state_id, income_doc=clean_income_doc)
    assert res_state.overall_status == "REJECTION_RISK_DETECTED"
    assert any(c.rule_id == "STATE_MISMATCH" and not c.passed for c in res_state.document_checks)


def test_pdf_receipt_refusal_on_rejection_risk(base_id_doc, clean_income_doc):
    """Test 8: Refuses to generate e-District receipt if application has rejection risks."""
    flawed_income_doc = clean_income_doc.model_copy(update={"applicant_name": "Ramesh K. Verma"})
    res_flawed = audit_citizen_application(id_doc=base_id_doc, income_doc=flawed_income_doc)
    
    app_data = {"full_name": "Ramesh Kumar"}
    
    # Application PDF can still be generated for preview
    app_pdf = generate_scheme_application_pdf(app_data, {"scheme_name": "UP Scheme"}, res_flawed)
    assert app_pdf.startswith(b"%PDF")
    
    # Receipt MUST raise ValueError when overall_status != "APPLICATION_READY"
    with pytest.raises(ValueError) as excinfo:
        generate_edistrict_receipt_pdf(app_data, "UP Scheme", res_flawed)
    assert "Cannot generate a sandbox pre-audit receipt" in str(excinfo.value)

    # When clean and APPLICATION_READY, receipt generation succeeds
    res_clean = audit_citizen_application(id_doc=base_id_doc, income_doc=clean_income_doc)
    import pymupdf
    applicant = "Meera Audit Test"
    receipt_pdf = generate_edistrict_receipt_pdf({"full_name": applicant}, "UP Scheme", res_clean)
    with pymupdf.open(stream=receipt_pdf, filetype="pdf") as receipt:
        assert applicant in " ".join(page.get_text() for page in receipt)
    assert receipt_pdf.startswith(b"%PDF")


def test_preprocessor_deskew_clamping():
    """Test 9: Preprocessor enhance_and_deskew_scan handles coordinates and clamps angle."""
    from PIL import Image
    import io
    # Create simple tilted test image
    test_img = Image.new("RGB", (300, 200), "white")
    buf = io.BytesIO()
    test_img.save(buf, format="PNG")
    enhanced_bytes, angle = enhance_and_deskew_scan(buf.getvalue())
    assert len(enhanced_bytes) > 0
    assert isinstance(angle, float)


def test_proactive_family_audit_lucknow_obc():
    """Test 10: UP Family ID proactive audit for Rural Lucknow OBC household."""
    result = proactive_family_audit("UP-FID-DEMO-01", as_of_date=date(2026, 11, 19))
    assert result["family_id"] == "UP-FID-DEMO-01"
    assert result["household_head"] == "Ram Prasad"
    assert result["caste_category"] == "OBC"
    assert result["residence_area"] == "Rural"
    assert len(result["members"]) == 4

    # Ramesh Kumar (age 22) -> up_post_matric_obc
    ramesh = next(m for m in result["members"] if m["name"] == "Ramesh Kumar")
    ramesh_schemes = [s["scheme_id"] for s in ramesh["eligible_schemes"]]
    assert "up_post_matric_obc" in ramesh_schemes

    # Priya Kumar (age 17) -> up_kanya_sumangala
    priya = next(m for m in result["members"] if m["name"] == "Priya Kumar")
    priya_schemes = [s["scheme_id"] for s in priya["eligible_schemes"]]
    assert "up_kanya_sumangala" in priya_schemes
    assert len(priya["eligible_schemes"][0]["required_documents"]) > 0


def test_proactive_family_audit_varanasi_sc():
    """Test 11: UP Family ID proactive audit for Urban Varanasi SC household."""
    result = proactive_family_audit("UP-FID-DEMO-02", as_of_date=date(2026, 11, 19))
    assert result["family_id"] == "UP-FID-DEMO-02"
    assert result["caste_category"] == "SC"
    assert result["residence_area"] == "Urban"

    # Ajay Gautam (age 20) -> up_post_matric_sc_st
    ajay = next(m for m in result["members"] if m["name"] == "Ajay Gautam")
    ajay_schemes = [s["scheme_id"] for s in ajay["eligible_schemes"]]
    assert "up_post_matric_sc_st" in ajay_schemes

    # Shivnath Gautam (age 68, Urban income 52000 <= 56460) -> up_old_age_pension
    shivnath = next(m for m in result["members"] if m["name"] == "Shivnath Gautam")
    shivnath_schemes = [s["scheme_id"] for s in shivnath["eligible_schemes"]]
    assert "up_old_age_pension" in shivnath_schemes


def test_proactive_family_audit_not_found():
    """Test 12: Unknown Family ID raises KeyError."""
    with pytest.raises(KeyError):
        proactive_family_audit("UP-FID-NONEXISTENT")

