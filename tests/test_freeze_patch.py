"""Regression tests for pre-recording freeze patch (6 bug fixes + 4 upgrades)."""

from __future__ import annotations

from datetime import date
import io
import json
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse
import zipfile

import cv2
from fastapi.testclient import TestClient
import numpy as np
from PIL import Image, ImageDraw

import server
from src.extractor import BankOrPhotoData, IdentityDocData, IncomeCertData, VitalOrMedicalData
from src.preprocessor import detect_blur
from src.rule_engine import audit_citizen_application
from src.verify_token import build_verify_url

ROOT = Path(__file__).resolve().parent.parent


def _make_sharp_doc_bytes() -> bytes:
    img = Image.new("RGB", (720, 480), "white")
    draw = ImageDraw.Draw(img)
    for y in range(40, 440, 36):
        draw.text((40, y), f"UP e-District Specimen Row {y} - Income Verified", fill="black")
        draw.rectangle([30, y + 20, 680, y + 24], fill=(20, 40, 120))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def test_blur_gate_fails_closed_with_remediation_and_blocks_pdf():
    sharp_bytes = _make_sharp_doc_bytes()
    sharp_score, sharp_blurry = detect_blur(sharp_bytes)
    assert sharp_score >= 60.0 and not sharp_blurry

    arr = cv2.imdecode(np.frombuffer(sharp_bytes, np.uint8), cv2.IMREAD_COLOR)
    blurred_arr = cv2.GaussianBlur(arr, (21, 21), 5.0)
    _, enc = cv2.imencode(".jpg", blurred_arr, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    blur_bytes = enc.tobytes()
    blur_score, is_blurry = detect_blur(blur_bytes)
    assert blur_score < 60.0 and is_blurry

    id_doc = IdentityDocData(
        full_name="Ramesh Kumar",
        date_of_birth_iso="2004-05-14",
        gender="Male",
        state="Uttar Pradesh",
        district="Lucknow",
    )
    inc_doc = IncomeCertData(
        applicant_name="Ramesh Kumar",
        annual_income_inr=185000,
        issue_date_iso="2026-11-06",
        issuing_state="Uttar Pradesh",
    )

    audit = audit_citizen_application(
        id_doc=id_doc,
        income_doc=inc_doc,
        user_category="OBC",
        residence_area="Urban",
        as_of_date=date(2026, 12, 7),
        target_scheme_id="up_post_matric_obc",
        slot_metrics={
            "income_cert": {
                "label": "e-District Income Certificate",
                "blur_score": blur_score,
                "is_blurry": is_blurry,
                "required": True,
            }
        },
    )
    assert audit.overall_status == "REJECTION_RISK_DETECTED"
    assert audit.readiness_score < 100
    blur_checks = [c for c in audit.document_checks if c.rule_id == "BLURRY_IMAGE"]
    assert len(blur_checks) == 1
    assert blur_checks[0].affected_slots == ["income_cert"]
    assert not blur_checks[0].passed
    assert str(round(blur_score, 1)) in blur_checks[0].actual
    assert blur_checks[0].remediation is not None
    assert "action_step" in blur_checks[0].remediation

    client = TestClient(server.app)
    sid = server._save_audit_session({
        "audit_result": audit,
        "applicant_data": {"full_name": "Ramesh Kumar", "district": "Lucknow"},
        "family_id": "UP-FID-2026-881942",
        "scheme_id": "up_post_matric_obc",
        "scheme_name": "UP Post-Matric Scholarship (OBC)",
        "department": "Backward Classes Welfare Department, Uttar Pradesh",
        "tracking_id": None,
    })
    pdf_resp = client.get(f"/api/pdf/application?audit_id={sid}")
    assert pdf_resp.status_code == 400


def test_widow_pension_returns_all_four_slots_in_metrics_and_zip():
    client = TestClient(server.app)
    sharp_bytes = _make_sharp_doc_bytes()

    id_m = IdentityDocData(
        full_name="Sunita Devi",
        date_of_birth_iso="1984-03-10",
        gender="Female",
        state="Uttar Pradesh",
        district="Varanasi",
    )
    inc_m = IncomeCertData(
        applicant_name="Sunita Devi",
        annual_income_inr=44000,
        issue_date_iso="2026-11-11",
        issuing_state="Uttar Pradesh",
    )
    death_m = VitalOrMedicalData(
        subject_name="Mohan Ram",
        event_date_iso="2025-08-15",
        document_subtype="Death Certificate Form-6",
    )
    bank_m = BankOrPhotoData(
        account_holder_name="Sunita Devi",
        bank_name="Bank of Baroda",
        bank_ifsc="BARB0VARANA",
        account_last4="4102",
    )

    def fake_extract_slot(spec, img_b, mime):
        sid = spec.get("slot_id")
        if sid == "death_cert":
            return death_m
        if sid == "bank_passbook":
            return bank_m
        return {}

    with patch.object(server.extractor, "is_available", return_value=True), \
         patch.object(server.extractor, "extract_identity_card", return_value=id_m), \
         patch.object(server.extractor, "extract_income_certificate", return_value=inc_m), \
         patch.object(server.extractor, "extract_slot", side_effect=fake_extract_slot), \
         patch.object(server.vernacular, "translate_checks_batch", side_effect=lambda checks, target_lang="hi": (checks, "MockMT")), \
         patch.object(server.vernacular, "process_vernacular_advisory", return_value={"translated_text": "Verified", "audio_bytes": None, "mt_provider": "MockMT", "tts_provider": "Unavailable"}):
        resp = client.post(
            "/api/audit",
            data={
                "scheme_id": "up_widow_pension",
                "family_id": "UP-FID-2026-410285",
                "user_category": "SC",
                "residence_area": "Rural",
                "target_lang": "en",
            },
            files=[
                ("slot_id_card", ("id.jpg", sharp_bytes, "image/jpeg")),
                ("slot_income_cert", ("inc.jpg", sharp_bytes, "image/jpeg")),
                ("slot_death_cert", ("death.jpg", sharp_bytes, "image/jpeg")),
                ("slot_bank_passbook", ("bank.jpg", sharp_bytes, "image/jpeg")),
            ],
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["audit_result"]["overall_status"] == "APPLICATION_READY"
    assert list(body["preprocessor_metrics"]["slot_metrics"].keys()) == [
        "id_card",
        "income_cert",
        "death_cert",
        "bank_passbook",
    ]
    assert "pipeline_telemetry" in body
    assert body["pipeline_telemetry"]["retention_seconds"] == 600
    assert body["pipeline_telemetry"]["raw_uploads_stored"] is False

    z_resp = client.get(f"/api/export/portal-pack/{body['audit_id']}")
    assert z_resp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(z_resp.content)) as zf:
        names = zf.namelist()
    assert "01_Aadhaar_Identity_Proof.pdf" in names
    assert "02_Income_Certificate.pdf" in names
    assert "03_Husband_Death_Certificate.pdf" in names
    assert "04_Bank_Passbook.pdf" in names


def test_family_kpis_and_stateless_verify_badge_and_frontend_assets():
    client = TestClient(server.app)

    f1 = client.get("/api/family/UP-FID-2026-881942").json()
    assert f1["matched_schemes_count"] == 4
    assert f1["total_benefit_unlocked_inr"] == 70000
    assert f1["blocked_schemes_count"] >= 1
    assert f1["total_benefit_unlocked_formatted"].startswith("₹70,000")

    f19 = client.get("/api/family/UP-FID-2026-307925").json()
    assert f19["matched_schemes_count"] == 2
    assert f19["blocked_schemes_count"] >= 3
    assert f19["total_benefit_unlocked_inr"] == 40000

    # Signed stateless /verify badge (Zero PII)
    url = build_verify_url(
        tracking_id="UP-APP-TEST01",
        scheme="up_post_matric_obc",
        score=100,
        status="APPLICATION_READY",
    )
    assert "Ramesh" not in url and "Sunita" not in url
    qs = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    v_ok = client.get("/verify", params=qs)
    assert v_ok.status_code == 200
    assert "Pre-Submission Audit Verified" in v_ok.text

    bad_qs = {**qs, "sig": "tampered0000"}
    v_bad = client.get("/verify", params=bad_qs)
    assert v_bad.status_code == 200
    assert "Verification Signature Invalid" in v_bad.text

    # MKSY milestone text & frontend anchors
    schemes = json.loads((ROOT / "rules" / "up_schemes.json").read_text(encoding="utf-8"))["schemes"]
    mksy = next(s for s in schemes if s["scheme_id"] == "up_kanya_sumangala")
    stage_slot = next(sl for sl in mksy["document_slots"] if sl["slot_id"] == "stage_proof")
    assert "Birth / Immunization Proof OR School Admission / Marksheet" in stage_slot["label_en"]

    app_js = (ROOT / "frontend" / "app.js").read_text(encoding="utf-8")
    index_html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "resetVerificationState" in app_js
    assert "SpeechRecognition" in app_js
    assert "pipeline_telemetry" in app_js
    assert "Verify Another Member" in index_html
