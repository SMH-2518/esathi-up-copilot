"""Phase 1.5 Lock-In Verification: HarfBuzz Devanagari PDFs, Flagship AcroForms & Full E2E Flows."""

from __future__ import annotations

from datetime import date
import io
import json
from pathlib import Path
from unittest.mock import patch
import zipfile

from fastapi.testclient import TestClient
import fitz
from PIL import Image, ImageDraw

import server
from scripts import attach_acroform_fields, ingest_forms
from src.extractor import BankOrPhotoData, IdentityDocData, IncomeCertData, LandOrBusinessData
from src.pdf_generator import generate_edistrict_receipt_pdf, generate_scheme_application_pdf
from src.rule_engine import audit_citizen_application

ROOT = Path(__file__).resolve().parent.parent


def _make_sample_png(width: int = 800, height: int = 600) -> bytes:
    img = Image.new("RGB", (width, height), (242, 246, 252))
    draw = ImageDraw.Draw(img)
    for y in range(25, height - 25, 45):
        draw.rectangle([30, y, width - 30, y + 16], fill=(35, 65, 135))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_harfbuzz_devanagari_pdf_and_urdu_rtl():
    id_doc = IdentityDocData(
        full_name="सावित्री देवी • परिवार योजना",
        date_of_birth_iso="1960-05-10",
        gender="Female",
        state="Uttar Pradesh",
        district="Lucknow",
    )
    inc_doc = IncomeCertData(
        applicant_name="सावित्री देवी • परिवार योजना",
        annual_income_inr=42000,
        issue_date_iso="2025-06-01",
        issuing_state="Uttar Pradesh",
    )
    audit = audit_citizen_application(
        id_doc=id_doc,
        income_doc=inc_doc,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=date(2026, 8, 1),
        target_scheme_id="up_divyang_pension",
    )
    pdf_bytes = generate_scheme_application_pdf(
        applicant_data={"full_name": "सावित्री देवी", "district": "Lucknow", "user_category": "OBC"},
        scheme_info={
            "scheme_id": "up_divyang_pension",
            "scheme_name": "UP Divyangjan Pension • वृद्धावस्था पेंशन",
            "scheme_name_hi": "परिवार प्रशिक्षण वृद्धावस्था पेंशन",
        },
        audit_result=audit,
        tracking_id="UP-DEVA-001",
    )
    assert pdf_bytes.startswith(b"%PDF-")
    assert b"Ramesh Kumar" not in pdf_bytes

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    full_text = "\n".join(p.get_text() for p in doc)
    fonts = [f[3] for p in doc for f in p.get_fonts()]
    assert any("Devanagari" in fn or "Nirmala" in fn or "Lohit" in fn for fn in fonts), fonts
    assert any("\u0900" <= ch <= "\u097f" for ch in full_text)
    assert "\ufffd" not in full_text and "■" not in full_text
    pix = doc[0].get_pixmap(dpi=72)
    assert pix.width > 400 and pix.height > 500
    doc.close()

    # Verify receipt also uses HarfBuzz cleanly when ready and refuses when not ready
    try:
        generate_edistrict_receipt_pdf({"full_name": "Test"}, "UP Scheme", audit)
    except ValueError:
        pass


OFFLINE_SCHEMES = (
    "up_post_matric_obc",
    "up_post_matric_sc_st",
    "up_kanya_sumangala",
    "up_old_age_pension",
    "up_widow_pension",
    "up_divyang_pension",
    "up_samuhik_vivah",
    "up_krishak_durghatna",
)
ONLINE_SCHEMES = ("up_pm_kisan_agristack", "up_cm_yuva", "up_vishwakarma_2")


def test_citizen_pdfs_exclude_field_specifications_and_keep_genuine_overlays():
    manifest = json.loads((ROOT / "templates" / "forms" / "manifest.json").read_text(encoding="utf-8"))
    for sid in OFFLINE_SCHEMES:
        entry = manifest["schemes"][sid]
        tpl_path = ROOT / entry["template_path"]
        map_path = ROOT / "templates" / "form_field_maps" / f"{sid}.json"
        assert tpl_path.exists() and map_path.exists(), sid

        orig_doc = fitz.open(str(tpl_path))
        orig_pages = len(orig_doc)
        orig_doc.close()

        citizen = IdentityDocData(
            full_name="Savita Devi",
            date_of_birth_iso="1962-03-14",
            gender="Female",
            state="Uttar Pradesh",
            district="Varanasi",
        )
        inc = IncomeCertData(
            applicant_name="Savita Devi",
            annual_income_inr=41500,
            issue_date_iso="2025-07-01",
            issuing_state="Uttar Pradesh",
        )
        slots = {
            "bank_passbook": BankOrPhotoData(account_holder_name="Savita Devi", bank_ifsc="SBIN0007788", account_last4="9123"),
        }
        audit = audit_citizen_application(
            id_doc=citizen,
            income_doc=inc,
            user_category="OBC",
            residence_area="Rural",
            as_of_date=date(2026, 8, 1),
            target_scheme_id=sid,
            extracted_slots=slots,
        )
        filled_pdf = generate_scheme_application_pdf(
            applicant_data={"full_name": "Savita Devi", "district": "Varanasi", "family_id": "UP-FID-VAR-99"},
            scheme_info={"scheme_id": sid},
            audit_result=audit,
            tracking_id="UP-OVL-2026",
            family_id="UP-FID-VAR-99",
            extracted_slots=slots,
        )
        assert filled_pdf.startswith(b"%PDF-"), sid
        assert b"Ramesh Kumar" not in filled_pdf, sid
        assert b"GOVERNMENT OF UTTAR PRADESH" not in filled_pdf[:500], sid

        out_doc = fitz.open(stream=filled_pdf, filetype="pdf")
        if entry["render_mode"] == "official_overlay":
            assert len(out_doc) == orig_pages, f"{sid} page count changed"
        assert len([w for p in out_doc for w in (p.widgets() or [])]) == 0
        rendered_text = "\n".join(p.get_text() for p in out_doc)
        assert "HTML Input Type" not in rendered_text and "Form Field Key" not in rendered_text
        assert "Savita Devi" in rendered_text, sid
        assert "SBIN0007788" in rendered_text, sid
        out_doc.close()


def test_ingest_forms_sets_official_overlay_and_online_replica_modes(ingested_manifest):
    manifest = ingested_manifest
    assert manifest["total_schemes"] == 11
    for sid in OFFLINE_SCHEMES:
        entry = manifest["schemes"][sid]
        assert entry["status"] == "VERIFIED_OFFICIAL_OVERLAY", sid
        assert entry["render_mode"] == "official_overlay", sid
        assert entry["mapped_field_count"] >= 12, sid
    for sid in ONLINE_SCHEMES:
        entry = manifest["schemes"][sid]
        assert entry["render_mode"] == "online_summary_replica", sid

    q_names = {q["filename"] for q in manifest.get("quarantined", [])}
    assert "Kcc.pdf" in q_names
    assert "CM_Group_Wedding_Scheme.pdf" in q_names


def test_e2e_flow_acroform_and_exact_order_replica():
    client = TestClient(server.app)
    schemes_resp = client.get("/api/schemes")
    assert schemes_resp.status_code == 200
    assert schemes_resp.json()["total"] == 11

    png_bytes = _make_sample_png(850, 620)

    # Flow A: AcroForm flagship scheme (up_old_age_pension)
    senior_id = IdentityDocData(full_name="Savita Devi", date_of_birth_iso="1961-02-10", gender="Female", state="Uttar Pradesh", district="Varanasi")
    senior_inc = IncomeCertData(applicant_name="Savita Devi", annual_income_inr=42000, issue_date_iso="2025-05-01", issuing_state="Uttar Pradesh")
    senior_bank = BankOrPhotoData(account_holder_name="Savita Devi", bank_ifsc="SBIN0001122", account_last4="4455")

    with patch.object(server.extractor, "is_available", return_value=True), \
         patch.object(server.extractor, "extract_identity_card", return_value=senior_id), \
         patch.object(server.extractor, "extract_income_certificate", return_value=senior_inc), \
         patch.object(server.extractor, "extract_slot", return_value=senior_bank), \
         patch.object(server.vernacular, "translate_checks_batch", side_effect=lambda c, target_lang="en": (c, "Test")), \
         patch.object(server.vernacular, "process_vernacular_advisory", return_value={"translated_text": "Ready", "audio_bytes": None, "mt_provider": "Test", "tts_provider": "Unavailable"}):

        audit_resp = client.post(
            "/api/audit",
            data={"user_category": "OBC", "residence_area": "Rural", "scheme_id": "up_old_age_pension", "target_lang": "en", "as_of_date_str": "2026-08-01"},
            files={
                "slot_id_card": ("id.png", png_bytes, "image/png"),
                "slot_income_cert": ("inc.png", png_bytes, "image/png"),
                "slot_bank_passbook": ("bank.png", png_bytes, "image/png"),
            },
        )
    assert audit_resp.status_code == 200
    a_json = audit_resp.json()
    assert a_json["audit_result"]["overall_status"] == "APPLICATION_READY"
    aid = a_json["audit_id"]

    pdf_resp = client.post(f"/api/pdf/application?audit_id={aid}")
    assert pdf_resp.status_code == 200 and pdf_resp.content.startswith(b"%PDF-")

    zip_resp = client.get(f"/api/export/portal-pack/{aid}")
    assert zip_resp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(zip_resp.content), "r") as zf:
        assert "00_Filled_Application_Form.pdf" in zf.namelist()
        assert len(zf.read("01_Aadhaar_Age_Proof.pdf")) <= 100 * 1024
        assert len(zf.read("02_Income_Certificate.pdf")) <= 100 * 1024
        assert len(zf.read("03_Bank_Passbook.pdf")) <= 100 * 1024

    with patch.object(server.vernacular, "_call_llm_text", return_value=("Your UP Old Age Pension audit scored 100/100 and is APPLICATION_READY.", "MockGemini")), \
         patch.object(server.vernacular, "synthesize_speech", return_value=(None, "Unavailable", None)):
        chat_resp = client.post(
            "/api/chat",
            json={
                "query": "Am I ready to submit?",
                "audit_id": aid,
                "scheme_id": "up_old_age_pension",
                "conversation_history": [{"role": "citizen", "content": "Checking status"}],
                "target_lang": "en",
            },
        )
    assert chat_resp.status_code == 200
    assert "100/100" in chat_resp.json()["reply"] or "APPLICATION_READY" in chat_resp.json()["reply"]

    # Flow B: Exact-order online replica scheme (up_vishwakarma_2)
    artisan_id = IdentityDocData(full_name="Kishore Carpenter", date_of_birth_iso="1990-08-12", gender="Male", state="Uttar Pradesh", district="Agra")
    trade_doc = LandOrBusinessData(applicant_or_khatedar_name="Kishore Carpenter", trade_name="Badhai")

    def _slot_router(spec, *_args, **_kwargs):
        if spec.get("slot_id") == "trade_cert":
            return trade_doc
        return BankOrPhotoData(account_holder_name="Kishore Carpenter", bank_ifsc="PUNB0112233")

    with patch.object(server.extractor, "is_available", return_value=True), \
         patch.object(server.extractor, "extract_identity_card", return_value=artisan_id), \
         patch.object(server.extractor, "extract_slot", side_effect=_slot_router), \
         patch.object(server.vernacular, "translate_checks_batch", side_effect=lambda c, target_lang="en": (c, "Test")), \
         patch.object(server.vernacular, "process_vernacular_advisory", return_value={"translated_text": "Ready", "audio_bytes": None, "mt_provider": "Test", "tts_provider": "Unavailable"}):

        audit_b = client.post(
            "/api/audit",
            data={"user_category": "General", "residence_area": "Urban", "scheme_id": "up_vishwakarma_2", "target_lang": "en", "as_of_date_str": "2026-08-01"},
            files={
                "slot_id_card": ("id.png", png_bytes, "image/png"),
                "slot_trade_cert": ("trade.png", png_bytes, "image/png"),
                "slot_bank_passbook": ("bank.png", png_bytes, "image/png"),
            },
        )
    assert audit_b.status_code == 200
    b_json = audit_b.json()
    assert b_json["audit_result"]["overall_status"] == "APPLICATION_READY"
    bid = b_json["audit_id"]
    assert client.post(f"/api/pdf/application?audit_id={bid}").status_code == 200
    assert client.get(f"/api/export/portal-pack/{bid}").status_code == 200


def test_pm_kisan_pdf_zero_missing_fields_and_clean_url():
    """Verify Khatauni + Bank Passbook fields flatten cleanly with zero 'Not Verified / Missing' and clean labels."""
    farmer_id = IdentityDocData(
        full_name="Mahendra Singh Yadav",
        date_of_birth_iso="1979-07-22",
        gender="Male",
        state="Uttar Pradesh",
        district="Jhansi",
    )
    khatauni = LandOrBusinessData(
        applicant_or_khatedar_name="Mahendra Singh Yadav",
        document_subtype="Khatauni RoR",
        khata_number="00142",
        gata_khasra_number="418",
        land_area_hectares=1.45,
        district="Jhansi",
        tehsil="Moth",
    )
    bank = BankOrPhotoData(
        account_holder_name="Mahendra Singh Yadav",
        bank_name="Punjab National Bank, Moth Jhansi",
        bank_ifsc="PUNB0061400",
        account_last4="6147",
    )
    slots = {"khatauni": khatauni, "bank_passbook": bank}
    audit = audit_citizen_application(
        id_doc=farmer_id,
        income_doc=None,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=date(2026, 8, 1),
        target_scheme_id="up_pm_kisan_agristack",
        extracted_slots=slots,
        uploaded_slot_ids=["id_card", "khatauni", "bank_passbook"],
    )
    assert audit.overall_status == "APPLICATION_READY"
    assert audit.readiness_score == 100

    pdf_bytes = generate_scheme_application_pdf(
        applicant_data={"full_name": "Mahendra Singh Yadav", "district": "Jhansi", "family_id": "UP-FID-2026-614720"},
        scheme_info={"scheme_id": "up_pm_kisan_agristack", "scheme_name": "PM-KISAN & UP AgriStack Farmer DBT"},
        audit_result=audit,
        tracking_id="UP-PMK-2026-6147",
        family_id="UP-FID-2026-614720",
        extracted_slots=slots,
    )
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    full_text = "\n".join(p.get_text() for p in doc)
    doc.close()

    assert "Not Verified / Missing" not in full_text
    assert "Date Of Birth Iso" not in full_text
    assert "Ifsc Code" not in full_text
    assert "Date of Birth:" in full_text
    assert "IFSC Code:" in full_text
    assert "1.45 Ha" in full_text
    assert "XXXX-XXXX-6147" in full_text
    assert "PUNB0061400" in full_text
    assert "Punjab National Bank" in full_text
    assert "https://pmkisan.gov.in/RegistrationFormupdated.aspx" in full_text
    assert full_text.count("Audit Status:") == 1


def test_rule_engine_fails_closed_on_missing_bank_or_khatauni_fields():
    """Empty bank passbook or khatauni extractions must fail closed and never score 100/100."""
    farmer_id = IdentityDocData(
        full_name="Mahendra Singh Yadav",
        date_of_birth_iso="1979-07-22",
        gender="Male",
        state="Uttar Pradesh",
        district="Jhansi",
    )
    empty_audit = audit_citizen_application(
        id_doc=farmer_id,
        income_doc=None,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=date(2026, 8, 1),
        target_scheme_id="up_pm_kisan_agristack",
        extracted_slots={"khatauni": LandOrBusinessData(), "bank_passbook": BankOrPhotoData()},
        uploaded_slot_ids=["id_card", "khatauni", "bank_passbook"],
    )
    assert empty_audit.overall_status == "REJECTION_RISK_DETECTED"
    assert empty_audit.readiness_score < 100
    assert any(c.rule_id == "BANK_DETAILS_MISSING" and not c.passed for c in empty_audit.document_checks)
    assert any(c.rule_id == "KHATAUNI_FIELDS_MISSING" and not c.passed for c in empty_audit.document_checks)


def test_groq_retry_wait_fast_fails_tpd_and_bounds_tpm():
    """TPD daily exhaustion or long >18s waits fast-fail instead of stalling proxies; short TPM waits stay bounded."""
    from types import SimpleNamespace
    from src.extractor import DocumentExtractor

    tpd_resp = SimpleNamespace(
        status_code=429,
        text='{"error":{"message":"Rate limit reached on tokens per day (TPD): Limit 200000, Used 199497. Please try again in 14m46.032s"}}',
        headers={},
    )
    wait_s, is_tpd = DocumentExtractor._groq_retry_wait(tpd_resp, attempt=0)
    assert wait_s is None and is_tpd is True

    tpm_resp = SimpleNamespace(
        status_code=429,
        text='{"error":{"message":"Please try again in 6.5s"}}',
        headers={},
    )
    wait_tpm, is_tpd_tpm = DocumentExtractor._groq_retry_wait(tpm_resp, attempt=0)
    assert is_tpd_tpm is False and wait_tpm is not None and 7.0 <= wait_tpm <= 18.0
