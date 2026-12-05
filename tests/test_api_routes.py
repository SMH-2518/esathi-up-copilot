"""Integration and regression tests for refactored FastAPI routes, Sathi, Rule Engine, and Hybrid Extractor."""

from datetime import date
import io
import json
import re
import zlib
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from PIL import Image
import pytest

import server
from src.extractor import DocumentExtractor, IdentityDocData, IncomeCertData
from src.rule_engine import audit_citizen_application
from src.vernacular_client import VernacularClient


def _make_dummy_png_bytes() -> bytes:
    img = Image.new("RGB", (200, 120), color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    import fitz

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    text = "\n".join(page.get_text() for page in doc)
    doc.close()
    return text


def test_get_api_schemes_returns_all_eleven_schemes():
    client = TestClient(server.app)
    resp = client.get("/api/schemes")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 11
    scheme_ids = {s["scheme_id"] for s in data["schemes"]}
    assert scheme_ids == {
        "up_post_matric_obc",
        "up_post_matric_sc_st",
        "up_kanya_sumangala",
        "up_old_age_pension",
        "up_widow_pension",
        "up_divyang_pension",
        "up_samuhik_vivah",
        "up_pm_kisan_agristack",
        "up_krishak_durghatna",
        "up_cm_yuva",
        "up_vishwakarma_2",
    }


def test_pdf_receipt_refuses_non_ready_and_renders_dynamic_name():
    client = TestClient(server.app)

    # 1. Missing / unknown audit_id -> HTTP 400
    resp_missing = client.post("/api/pdf/receipt?audit_id=non-existent-id")
    assert resp_missing.status_code == 400

    # 2. Non-ready audit_id -> HTTP 400
    id_doc = IdentityDocData(
        full_name="Ananya Verma",
        date_of_birth_iso="2005-04-12",
        gender="Female",
        state="Uttar Pradesh",
        district="Varanasi",
    )
    bad_inc = IncomeCertData(
        applicant_name="Completely Different Name",
        annual_income_inr=120000,
        issue_date_iso="2026-06-01",
        issuing_state="Uttar Pradesh",
        issuing_authority="Tehsildar, Varanasi",
    )
    bad_audit = audit_citizen_application(
        id_doc=id_doc,
        income_doc=bad_inc,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=date(2026, 8, 1),
        target_scheme_id="up_post_matric_obc",
    )
    assert bad_audit.overall_status == "REJECTION_RISK_DETECTED"
    bad_id = server._save_audit_session({
        "audit_result": bad_audit,
        "applicant_data": {"full_name": "Ananya Verma", "district": "Varanasi"},
        "family_id": "UP-DIR-BAD",
        "scheme_id": "up_post_matric_obc",
        "scheme_name": "UP Post-Matric Scholarship (OBC)",
        "department": "Backward Classes Welfare Department, Uttar Pradesh",
        "tracking_id": None,
    })
    resp_bad = client.post(f"/api/pdf/receipt?audit_id={bad_id}")
    assert resp_bad.status_code == 400

    # 3. Passing audit_id -> HTTP 200 with dynamic non-Ramesh citizen name
    clean_inc = IncomeCertData(
        applicant_name="Ananya Verma",
        annual_income_inr=120000,
        issue_date_iso="2026-06-01",
        issuing_state="Uttar Pradesh",
        issuing_authority="Tehsildar, Varanasi",
    )
    pass_audit = audit_citizen_application(
        id_doc=id_doc,
        income_doc=clean_inc,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=date(2026, 8, 1),
        target_scheme_id="up_post_matric_obc",
    )
    assert pass_audit.overall_status == "APPLICATION_READY"
    pass_id = server._save_audit_session({
        "audit_result": pass_audit,
        "applicant_data": {
            "full_name": "Ananya Verma",
            "district": "Varanasi",
            "family_id": "UP-DIR-PASS-1",
        },
        "family_id": "UP-DIR-PASS-1",
        "scheme_id": "up_post_matric_obc",
        "scheme_name": "UP Post-Matric Scholarship (OBC)",
        "department": "Backward Classes Welfare Department, Uttar Pradesh",
        "tracking_id": "UP-EDIST-DYN-001",
    })
    resp_ok = client.post(f"/api/pdf/receipt?audit_id={pass_id}")
    assert resp_ok.status_code == 200
    assert resp_ok.content.startswith(b"%PDF")
    pdf_text = _extract_pdf_text(resp_ok.content)
    assert "Ananya Verma" in pdf_text
    assert "Varanasi" in pdf_text
    assert "Ramesh Kumar" not in pdf_text


def test_explain_fine_print_parses_dict_audit_and_multiturn_history():
    vc = VernacularClient(gemini_api_key="", groq_api_key="")
    audit_dict = {
        "overall_status": "REJECTION_RISK_DETECTED",
        "readiness_score": 65,
        "document_checks": [
            {
                "rule_id": "CERT_EXPIRED",
                "passed": False,
                "expected": "Issued within 1095 days (3 years)",
                "actual": "Issued on 2021-01-01 (2000 days ago)",
                "message_en": "Income Certificate expired! Exceeded 1095 days.",
                "fix_en": "Renew via edistrict.up.gov.in.",
            }
        ],
        "scheme_matches": [
            {
                "scheme_name": "UP Post-Matric Scholarship (OBC)",
                "currently_ready": False,
                "eligible_if_docs_fixed": True,
                "failed_rules": [],
            }
        ],
    }
    history = [
        {"role": "citizen", "content": "Why did my audit fail?"},
        {"role": "sathi", "content": "Your certificate expired after 1095 days."},
    ]

    captured_prompts = []

    def fake_llm(prompt: str, json_mode: bool = False):
        captured_prompts.append(prompt)
        return "Your score is 65/100 due to CERT_EXPIRED.", "MockLLM"

    with patch.object(vc, "_call_llm_text", side_effect=fake_llm), patch.object(
        vc, "synthesize_speech", return_value=(None, "Unavailable", None)
    ):
        res = vc.explain_fine_print_conversational(
            citizen_query="What should I fix first?",
            audit_result=audit_dict,
            household_data=None,
            conversation_history=history,
            target_lang="en",
        )

    assert len(captured_prompts) == 1
    prompt_used = captured_prompts[0]
    assert "Overall Status: REJECTION_RISK_DETECTED" in prompt_used
    assert "Readiness Score: 65/100" in prompt_used
    assert "CERT_EXPIRED" in prompt_used
    assert "Overall Status: N/A" not in prompt_used
    assert "Readiness Score: 0/100" not in prompt_used
    assert "Why did my audit fail?" in prompt_used
    assert "Direct Citizen Upload (No Family ID)" in prompt_used
    assert "UP-FID-2026-881942" not in prompt_used
    assert "65/100" in res["reply_text"]


def test_target_scheme_id_fails_22yo_student_for_old_age_pension():
    id_doc = IdentityDocData(
        full_name="Rohan Yadav",
        date_of_birth_iso="2004-06-15",
        gender="Male",
        state="Uttar Pradesh",
        district="Lucknow",
    )
    inc_doc = IncomeCertData(
        applicant_name="Rohan Yadav",
        annual_income_inr=40000,
        issue_date_iso="2026-07-01",
        issuing_state="Uttar Pradesh",
        issuing_authority="Tehsildar, Lucknow",
    )

    # Qualifies for scholarship generally, so without target_scheme_id it passes
    res_general = audit_citizen_application(
        id_doc=id_doc,
        income_doc=inc_doc,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=date(2026, 8, 1),
    )
    assert res_general.overall_status == "APPLICATION_READY"

    # Targeting Old Age Pension MUST fail even though docs are clean & scholarship matches
    res_pension = audit_citizen_application(
        id_doc=id_doc,
        income_doc=inc_doc,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=date(2026, 8, 1),
        target_scheme_id="up_old_age_pension",
    )
    assert res_pension.overall_status == "REJECTION_RISK_DETECTED"
    assert res_pension.readiness_score < 100
    assert "minimum requirement of 60" in res_pension.summary_message_en


def test_mksy_fails_closed_when_gender_missing():
    id_doc = IdentityDocData(
        full_name="Kiran Devi",
        date_of_birth_iso="2009-03-20",
        gender=None,
        state="Uttar Pradesh",
        district="Lucknow",
    )
    inc_doc = IncomeCertData(
        applicant_name="Kiran Devi",
        annual_income_inr=150000,
        issue_date_iso="2026-07-01",
        issuing_state="Uttar Pradesh",
        issuing_authority="Tehsildar, Lucknow",
    )
    res = audit_citizen_application(
        id_doc=id_doc,
        income_doc=inc_doc,
        user_category="General",
        residence_area="Rural",
        as_of_date=date(2026, 8, 1),
        target_scheme_id="up_kanya_sumangala",
    )
    assert res.overall_status == "REJECTION_RISK_DETECTED"
    mksy = next(s for s in res.scheme_matches if s.scheme_id == "up_kanya_sumangala")
    assert mksy.eligible_if_docs_fixed is False
    assert any("gender is missing" in r.lower() for r in mksy.failed_rules)


def test_extractor_handles_400_failed_precondition_failovers_and_error_message():
    png_bytes = _make_dummy_png_bytes()
    precondition_err = RuntimeError("400 FAILED_PRECONDITION: User location is not supported for the API use.")

    # 1. Failover to Groq qwen/qwen3.8-27b when GROQ_API_KEY is set (with reasoning_format=hidden & <think>/fence strip)
    ext_groq = DocumentExtractor(api_key="fake-gem", groq_api_key="fake-groq")
    groq_resp = MagicMock()
    groq_resp.status_code = 200
    groq_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": "<think>internal reasoning</think>\n```json\n"
                    + json.dumps({
                        "full_name": "Sita Devi",
                        "date_of_birth_iso": "2002-01-10",
                        "gender": "Female",
                        "state": "Uttar Pradesh",
                        "district": "Kanpur",
                        "extraction_confidence": 0.91,
                    })
                    + "\n```"
                }
            }
        ]
    }
    with patch("src.extractor.extract_raw_text_local", return_value={"raw_text": "", "char_count": 0, "engine": "Tesseract-OCR (eng+hin)", "available": False}), \
         patch.object(ext_groq, "_generate_with_retry", side_effect=precondition_err), \
         patch("src.extractor.requests.post", return_value=groq_resp) as mock_post:
        id_res = ext_groq.extract_identity_card(png_bytes)
        assert id_res.full_name == "Sita Devi"
        assert "qwen/qwen3.8-27b" in id_res._ocr_provider
        sent_payload = mock_post.call_args.kwargs["json"]
        assert sent_payload["model"] == "qwen/qwen3.8-27b"
        assert sent_payload["reasoning_format"] == "hidden"

    # 1b. OCR_PRIMARY_PROVIDER=groq skips Gemini on primary path
    ext_groq_first = DocumentExtractor(api_key="fake-gem", groq_api_key="fake-groq", primary_provider="groq")
    with patch("src.extractor.extract_raw_text_local", return_value={"raw_text": "", "char_count": 0, "engine": "Tesseract-OCR (eng+hin)", "available": False}), \
         patch.object(ext_groq_first, "_generate_with_retry") as mock_gem, \
         patch("src.extractor.requests.post", return_value=groq_resp):
        id_primary_groq = ext_groq_first.extract_identity_card(png_bytes)
        assert id_primary_groq.full_name == "Sita Devi"
        assert "(Primary)" in id_primary_groq._ocr_provider
        mock_gem.assert_not_called()

    # 2. Failover to Local Tesseract Regex when Vision APIs blocked and local text >= 25 chars
    ext_local = DocumentExtractor(api_key="fake-gem", groq_api_key="")
    sample_local_ocr = {
        "raw_text": "Government of Uttar Pradesh\nName: Meera Kumari\nDOB: 15/05/2003\nGender: Female\nDistrict: Prayagraj",
        "char_count": 98,
        "engine": "Tesseract-OCR (eng+hin)",
        "available": True,
    }
    with patch("src.extractor.extract_raw_text_local", return_value=sample_local_ocr), \
         patch.object(ext_local, "_generate_with_retry", side_effect=precondition_err):
        id_local = ext_local.extract_identity_card(png_bytes)
        assert id_local.full_name == "Meera Kumari"
        assert id_local.date_of_birth_iso == "2003-05-15"
        assert id_local.state == "Uttar Pradesh"
        assert id_local._ocr_provider == "Local Tesseract-OCR (Fallback)"

    # 3. Unmasked provider error chaining when Gemini 400 + Groq 401 + Tesseract unavailable all fail
    ext_chain = DocumentExtractor(api_key="fake-gem", groq_api_key="bad-groq")
    groq_err_resp = MagicMock()
    groq_err_resp.status_code = 401
    groq_err_resp.text = "Invalid Groq API Key"
    with patch("src.extractor.extract_raw_text_local", return_value={"raw_text": "", "char_count": 0, "engine": "Tesseract-OCR (eng+hin)", "available": False}), \
         patch.object(ext_chain, "_generate_with_retry", side_effect=precondition_err), \
         patch("src.extractor.requests.post", return_value=groq_err_resp):
        with pytest.raises(RuntimeError) as exc_info:
            ext_chain.extract_identity_card(png_bytes)
        msg = str(exc_info.value)
        assert "IP/location" in msg
        assert "Groq HTTP 401" in msg
        assert "clear, valid scans" not in msg


def test_ocr_scan_endpoint_runs_in_memory():
    client = TestClient(server.app)
    png_bytes = _make_dummy_png_bytes()
    resp = client.post(
        "/api/ocr/scan",
        files={"file": ("scan.png", png_bytes, "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["engine"] == "Tesseract-OCR (eng+hin)"
    assert isinstance(data["available"], bool)
    assert data["telemetry"]["under_100kb"] is True
