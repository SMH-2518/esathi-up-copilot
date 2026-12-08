"""Sprint 2 v2 Unit & Regression Tests: Consistency Matrix, Simulator, Unit Economics, Live Specimens & UI."""

from __future__ import annotations

from datetime import date
import io
from pathlib import Path
import re
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

import server
from src.extractor import BankOrPhotoData, CasteCertData, IdentityDocData, IncomeCertData
from src.local_ocr import extract_raw_text_local
from src.rule_engine import audit_citizen_application

ROOT = Path(__file__).resolve().parent.parent
SPECIMENS_DIR = ROOT / "frontend" / "specimens"
TWELVE_DIGIT_RE = re.compile(r"(?<!\d)\d{4}[\s\-]?\d{4}[\s\-]?\d{4}(?!\d)")


def _sharp_jpeg_bytes() -> bytes:
    img = Image.new("RGB", (800, 600), "white")
    draw = ImageDraw.Draw(img)
    for y in range(40, 560, 40):
        draw.text((40, y), f"UP Government Official Record Row {y} Verified", fill="black")
        draw.rectangle([30, y + 22, 760, y + 26], fill=(25, 45, 130))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def test_consistency_matrix_pass_and_fail():
    id_doc = IdentityDocData(
        full_name="Ramesh Kumar",
        date_of_birth_iso="2005-05-10",
        gender="Male",
        state="Uttar Pradesh",
        district="Lucknow",
    )
    inc_doc = IncomeCertData(
        applicant_name="Ramesh Kumar",
        annual_income_inr=42000,
        issue_date_iso="2026-08-15",
        issuing_state="Uttar Pradesh",
    )
    slots_ok = {
        "caste_cert": CasteCertData(applicant_name="Ramesh Kumar", caste_category="OBC"),
        "bank_passbook": BankOrPhotoData(account_holder_name="Ramesh Kumar", bank_ifsc="SBIN0001234", account_last4="4102"),
    }
    metrics_ok = {
        "id_card": {"blur_score": 140.0, "is_blurry": False, "failed_tiles_count": 0, "processed_kb": 74.0, "max_kb": 100, "under_limit": True},
        "income_cert": {"blur_score": 160.0, "is_blurry": False, "failed_tiles_count": 0, "processed_kb": 72.5, "max_kb": 100, "under_limit": True},
        "bank_passbook": {"blur_score": 150.0, "is_blurry": False, "failed_tiles_count": 0, "processed_kb": 85.7, "max_kb": 100, "under_limit": True},
    }
    res_ok = audit_citizen_application(
        id_doc=id_doc,
        income_doc=inc_doc,
        user_category="OBC",
        residence_area="Urban",
        as_of_date=date(2026, 12, 8),
        target_scheme_id="up_post_matric_obc",
        extracted_slots=slots_ok,
        uploaded_slot_ids=["id_card", "income_cert", "caste_cert", "prev_marksheet", "fee_bonafide", "bank_passbook"],
        slot_metrics=metrics_ok,
    )
    assert res_ok.overall_status == "APPLICATION_READY"
    assert len(res_ok.consistency_matrix) == 5
    assert all(row["status"] == "PASS" for row in res_ok.consistency_matrix)

    metrics_blur = {
        **metrics_ok,
        "income_cert": {"blur_score": 3.9, "is_blurry": True, "failed_tiles_count": 13, "processed_kb": 24.8, "max_kb": 100, "under_limit": True},
    }
    res_fail = audit_citizen_application(
        id_doc=id_doc,
        income_doc=IncomeCertData(applicant_name="Ramesh Kumar", annual_income_inr=42000, issue_date_iso="2020-01-01", issuing_state="Uttar Pradesh"),
        user_category="OBC",
        residence_area="Urban",
        as_of_date=date(2026, 12, 8),
        target_scheme_id="up_post_matric_obc",
        extracted_slots=slots_ok,
        uploaded_slot_ids=["id_card", "income_cert", "caste_cert", "prev_marksheet", "fee_bonafide", "bank_passbook"],
        slot_metrics=metrics_blur,
    )
    assert res_fail.overall_status == "REJECTION_RISK_DETECTED"
    by_crit = {r["criterion"]: r for r in res_fail.consistency_matrix}
    assert by_crit["Income Certificate Validity"]["status"] == "FAIL"
    assert by_crit["Document Sharpness & Smudge Gate"]["status"] == "FAIL"


def test_what_if_policy_simulator_exact_boundaries():
    client = TestClient(server.app)

    r_pass = client.post("/api/simulate-eligibility", json={"age": 65, "annual_income_inr": 46080, "residence_area": "Rural", "is_student": False})
    r_fail = client.post("/api/simulate-eligibility", json={"age": 65, "annual_income_inr": 46081, "residence_area": "Rural", "is_student": False})
    assert r_pass.status_code == 200 and r_fail.status_code == 200
    d_pass = r_pass.json()
    d_fail = r_fail.json()
    assert d_pass["zero_llm"] is True
    assert d_pass["total_schemes"] == 11
    assert d_pass["eval_ms"] < 50.0
    oap_pass = next(s for s in d_pass["schemes"] if s["scheme_id"] == "up_old_age_pension")
    oap_fail = next(s for s in d_fail["schemes"] if s["scheme_id"] == "up_old_age_pension")
    assert oap_pass["eligible"] is True
    assert oap_fail["eligible"] is False

    k_pass = client.post("/api/simulate-eligibility", json={"age": 45, "has_land_record": True, "accident_days_ago": 75, "is_student": False}).json()
    k_fail = client.post("/api/simulate-eligibility", json={"age": 45, "has_land_record": True, "accident_days_ago": 76, "is_student": False}).json()
    assert next(s for s in k_pass["schemes"] if s["scheme_id"] == "up_krishak_durghatna")["eligible"] is True
    assert next(s for s in k_fail["schemes"] if s["scheme_id"] == "up_krishak_durghatna")["eligible"] is False

    v_fail = client.post("/api/simulate-eligibility", json={"age": 34, "trade": "Tailor", "months_since_last_toolkit": 23, "is_student": False}).json()
    v_pass = client.post("/api/simulate-eligibility", json={"age": 34, "trade": "Tailor", "months_since_last_toolkit": 25, "is_student": False}).json()
    assert next(s for s in v_fail["schemes"] if s["scheme_id"] == "up_vishwakarma_2")["eligible"] is False
    assert next(s for s in v_pass["schemes"] if s["scheme_id"] == "up_vishwakarma_2")["eligible"] is True

    expired = client.post("/api/simulate-eligibility", json={"age": 20, "annual_income_inr": 42000, "income_cert_age_years": 3.5}).json()
    assert expired["income_cert_valid"] is False
    assert next(s for s in expired["schemes"] if s["scheme_id"] == "up_post_matric_obc")["eligible"] is False


def test_audit_endpoint_returns_unit_economics_and_consistency_matrix():
    client = TestClient(server.app)
    sharp_bytes = _sharp_jpeg_bytes()

    id_m = IdentityDocData(full_name="Ramesh Kumar", date_of_birth_iso="2005-05-10", gender="Male", state="Uttar Pradesh", district="Lucknow")
    id_m._token_usage = {"prompt_tokens": 1150, "completion_tokens": 180, "estimated": False}
    inc_m = IncomeCertData(applicant_name="Ramesh Kumar", annual_income_inr=42000, issue_date_iso="2026-08-15", issuing_state="Uttar Pradesh")
    inc_m._token_usage = {"prompt_tokens": 1050, "completion_tokens": 160, "estimated": False}
    bank_m = BankOrPhotoData(account_holder_name="Ramesh Kumar", bank_ifsc="SBIN0001234", account_last4="4102")
    bank_m._token_usage = {"prompt_tokens": 900, "completion_tokens": 140, "estimated": False}

    with patch.object(server.extractor, "is_available", return_value=True), \
         patch.object(server.extractor, "extract_identity_card", return_value=id_m), \
         patch.object(server.extractor, "extract_income_certificate", return_value=inc_m), \
         patch.object(server.extractor, "extract_slot", return_value=bank_m), \
         patch.object(server.vernacular, "translate_checks_batch", side_effect=lambda checks, target_lang="hi": (checks, "MockMT")), \
         patch.object(server.vernacular, "process_vernacular_advisory", return_value={"translated_text": "Ready", "audio_bytes": None, "mt_provider": "MockMT", "tts_provider": "Unavailable"}):
        resp = client.post(
            "/api/audit",
            data={"scheme_id": "up_post_matric_obc", "family_id": "UP-FID-2026-881942", "user_category": "OBC", "residence_area": "Urban", "target_lang": "en"},
            files=[
                ("slot_id_card", ("id.jpg", sharp_bytes, "image/jpeg")),
                ("slot_income_cert", ("inc.jpg", sharp_bytes, "image/jpeg")),
                ("slot_bank_passbook", ("bank.jpg", sharp_bytes, "image/jpeg")),
            ],
        )

    assert resp.status_code == 200
    body = resp.json()
    assert len(body["audit_result"]["consistency_matrix"]) == 5
    ue = body["unit_economics"]
    assert ue["prompt_tokens"] == 3100
    assert ue["completion_tokens"] == 480
    assert ue["total_tokens"] == 3580
    assert ue["tokens_estimated"] is False
    assert ue["estimated_api_cost_inr"] > 0
    assert ue["cost_per_10k_citizens_inr"] > 0


def test_frontend_specimens_bundle_size_pii_free_and_served():
    assert SPECIMENS_DIR.exists(), "frontend/specimens must exist"
    files = list(SPECIMENS_DIR.rglob("*.jpg"))
    assert len(files) >= 16
    total_bytes = sum(f.stat().st_size for f in files)
    assert total_bytes <= 1_258_291, f"frontend/specimens exceeds 1.2 MB budget: {total_bytes} bytes"

    client = TestClient(server.app)
    for rel in [
        "/specimens/ramesh_blurry/02_income_cert_BLURRY.jpg",
        "/specimens/ramesh_valid/02_income_cert_VALID.jpg",
        "/specimens/sunita_widow/04_death_cert_form6.jpg",
    ]:
        r = client.get(rel)
        assert r.status_code == 200, f"Expected HTTP 200 for {rel}"
        assert len(r.content) > 5000

    for fp in files:
        if fp.name.startswith("01_identity"):
            ocr = extract_raw_text_local(fp.read_bytes())
            txt = ocr.get("raw_text", "")
            assert not TWELVE_DIGIT_RE.search(txt), f"12-digit leak detected in {fp}"


def test_v2_ui_markers_present_in_html_and_js():
    html_src = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    js_src = (ROOT / "frontend" / "app.js").read_text(encoding="utf-8")

    for marker in [
        "jurySandboxStrip",
        "loadJurySpecimen('ramesh_blurry')",
        "consistencyMatrixCard",
        "voiceGuideToggleBtn",
        "Voice Guide: OFF",
        "auditProgressStepper",
        "unitEconomicsCard",
        "policySimulatorModal",
        'src="/app.js?',
    ]:
        assert marker in html_src, f"Missing marker in frontend/index.html: {marker}"

    for marker in [
        "JURY_SPECIMEN_PRESETS",
        "renderConsistencyMatrix",
        "setupVoiceGuideControls",
        "startAuditProgressStepper",
        "renderUnitEconomics",
        "copyHindiFixSlip",
        "runPolicySimulator",
        "/api/simulate-eligibility",
        "blur_heatmap_b64",
        "ai_input_preview_b64",
    ]:
        assert marker in js_src, f"Missing marker in frontend/app.js: {marker}"


def test_khatauni_guardian_suffix_name_matches_while_different_person_fails():
    from src.extractor import LandOrBusinessData

    id_doc = IdentityDocData(
        full_name="Mahendra Singh Yadav",
        date_of_birth_iso="1979-04-16",
        gender="Male",
        state="Uttar Pradesh",
        district="Jhansi",
        relation_name="Late Ram Saran Yadav",
    )
    slots_ok = {
        "khatauni": LandOrBusinessData(
            applicant_or_khatedar_name="Mahendra Singh Yadav Late Ram Saran Yadav",
            khata_number="0000720",
            gata_khasra_number="418 / 2K",
            district="Jhansi",
            tehsil="Moth",
        ),
        "bank_passbook": BankOrPhotoData(
            account_holder_name="Mahendra Singh Yadav",
            bank_ifsc="PUNB0061400",
            account_last4="4720",
        ),
    }
    res_ok = audit_citizen_application(
        id_doc=id_doc,
        income_doc=None,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=date(2026, 12, 8),
        target_scheme_id="up_pm_kisan_agristack",
        extracted_slots=slots_ok,
        uploaded_slot_ids=["id_card", "khatauni", "bank_passbook"],
    )
    assert res_ok.overall_status == "APPLICATION_READY"

    slots_bad = {
        **slots_ok,
        "khatauni": LandOrBusinessData(
            applicant_or_khatedar_name="Rameshwar Prasad Late Shyam Yadav",
            khata_number="0000720",
            gata_khasra_number="418 / 2K",
            district="Jhansi",
            tehsil="Moth",
        ),
    }
    res_bad = audit_citizen_application(
        id_doc=id_doc,
        income_doc=None,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=date(2026, 12, 8),
        target_scheme_id="up_pm_kisan_agristack",
        extracted_slots=slots_bad,
        uploaded_slot_ids=["id_card", "khatauni", "bank_passbook"],
    )
    assert res_bad.overall_status == "REJECTION_RISK_DETECTED"
    assert any(c.rule_id == "NAME_MISMATCH" and not c.passed for c in res_bad.document_checks)
