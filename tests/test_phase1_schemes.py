"""Phase 1 Verification Suite: 11 UP Welfare Schemes, Ingestion, Dynamic Matrix, Portal Pack & Floating Sathi."""

from __future__ import annotations

from datetime import date, timedelta
import io
import json
from pathlib import Path
import zipfile

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

import server
from src.extractor import (
    AcademicOrSkillData,
    BankOrPhotoData,
    IdentityDocData,
    IncomeCertData,
    LandOrBusinessData,
    VitalOrMedicalData,
)
from src.rule_engine import audit_citizen_application

ROOT = Path(__file__).resolve().parent.parent


def _make_sample_image(width: int = 800, height: int = 600, noise: bool = True) -> bytes:
    img = Image.new("RGB", (width, height), (240, 245, 250))
    draw = ImageDraw.Draw(img)
    for y in range(20, height - 20, 40):
        draw.rectangle([30, y, width - 30, y + 18], fill=(40, 70, 140))
    if noise:
        for x in range(40, width - 40, 25):
            draw.line([(x, 10), (x + 15, height - 10)], fill=(180, 90, 90), width=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_manifest_ingestion_quarantine_and_online_direct(ingested_manifest):
    manifest = ingested_manifest
    assert manifest["total_schemes"] == 11
    schemes = manifest["schemes"]
    assert len(schemes) == 11

    for sid in ("up_pm_kisan_agristack", "up_cm_yuva", "up_vishwakarma_2"):
        assert schemes[sid]["status"] == "ONLINE_PORTAL_DIRECT"
        assert str(schemes[sid]["official_portal_url"]).startswith("https://")
        assert str(schemes[sid]["direct_apply_url"]).startswith("https://")

    quarantined_names = {q["filename"] for q in manifest.get("quarantined", [])}
    assert "Kcc.pdf" in quarantined_names
    assert "CM_Group_Wedding_Scheme.pdf" in quarantined_names


def test_api_schemes_returns_11_schemes_with_slots_and_25_trades():
    client = TestClient(server.app)
    resp = client.get("/api/schemes")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 11
    by_id = {s["scheme_id"]: s for s in data["schemes"]}

    for sid, s in by_id.items():
        assert s.get("official_portal_url", "").startswith("https://"), sid
        assert len(s.get("document_slots", [])) >= 3, sid
        assert len(s.get("form_sections", [])) >= 4, sid

    vw = by_id["up_vishwakarma_2"]
    assert len(vw.get("notified_trades", [])) == 25

    detail = client.get("/api/schemes/up_divyang_pension")
    assert detail.status_code == 200
    assert detail.json()["scheme_id"] == "up_divyang_pension"


def test_widow_and_divyang_leprosy_override_rules():
    today = date(2026, 8, 1)
    id_widow = IdentityDocData(
        full_name="Sunita Devi",
        date_of_birth_iso="1985-04-10",
        gender="Female",
        state="Uttar Pradesh",
        district="Prayagraj",
    )
    inc_widow = IncomeCertData(
        applicant_name="Sunita Devi",
        annual_income_inr=140000,
        issue_date_iso="2025-02-01",
        issuing_state="Uttar Pradesh",
    )

    # Missing death_cert fails closed
    res_missing = audit_citizen_application(
        id_doc=id_widow,
        income_doc=inc_widow,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=today,
        target_scheme_id="up_widow_pension",
        extracted_slots={},
        uploaded_slot_ids=["id_card", "income_cert", "bank_passbook"],
    )
    assert res_missing.overall_status == "REJECTION_RISK_DETECTED"

    # Valid widow with deceased husband death_cert passes without false NAME_MISMATCH
    res_ok = audit_citizen_application(
        id_doc=id_widow,
        income_doc=inc_widow,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=today,
        target_scheme_id="up_widow_pension",
        extracted_slots={
            "death_cert": VitalOrMedicalData(
                subject_name="Late Mahesh Prasad",
                document_subtype="Death Certificate",
                event_date_iso="2024-06-12",
            ),
            "bank_passbook": BankOrPhotoData(account_holder_name="Sunita Devi", bank_ifsc="SBIN0001234"),
        },
        uploaded_slot_ids=["id_card", "income_cert", "death_cert", "bank_passbook"],
    )
    assert res_ok.overall_status == "APPLICATION_READY"

    # Divyangjan 35% (<40%) fails
    res_low_dis = audit_citizen_application(
        id_doc=id_widow,
        income_doc=IncomeCertData(
            applicant_name="Sunita Devi",
            annual_income_inr=40000,
            issue_date_iso="2025-02-01",
            issuing_state="Uttar Pradesh",
        ),
        user_category="OBC",
        residence_area="Rural",
        as_of_date=today,
        target_scheme_id="up_divyang_pension",
        extracted_slots={
            "disability_cert": VitalOrMedicalData(subject_name="Sunita Devi", disability_percent=35, is_leprosy_cured=False),
            "bank_passbook": BankOrPhotoData(account_holder_name="Sunita Devi", bank_ifsc="SBIN0001234"),
        },
        uploaded_slot_ids=["id_card", "income_cert", "disability_cert", "bank_passbook"],
    )
    assert res_low_dis.overall_status == "REJECTION_RISK_DETECTED"

    # Leprosy-cured exempt cap Rs 2,00,000 allows Rs 1,80,000 even in Rural area
    res_leprosy = audit_citizen_application(
        id_doc=id_widow,
        income_doc=IncomeCertData(
            applicant_name="Sunita Devi",
            annual_income_inr=180000,
            issue_date_iso="2025-02-01",
            issuing_state="Uttar Pradesh",
        ),
        user_category="OBC",
        residence_area="Rural",
        as_of_date=today,
        target_scheme_id="up_divyang_pension",
        extracted_slots={
            "disability_cert": VitalOrMedicalData(subject_name="Sunita Devi", disability_percent=45, is_leprosy_cured=True),
            "bank_passbook": BankOrPhotoData(account_holder_name="Sunita Devi", bank_ifsc="SBIN0001234"),
        },
        uploaded_slot_ids=["id_card", "income_cert", "disability_cert", "bank_passbook"],
    )
    assert res_leprosy.overall_status == "APPLICATION_READY"


def test_samuhik_vivah_and_krishak_durghatna_windows():
    today = date(2026, 8, 1)
    bride = IdentityDocData(full_name="Pooja Sharma", date_of_birth_iso="2005-01-15", gender="Female", state="Uttar Pradesh", district="Agra")
    inc = IncomeCertData(applicant_name="Pooja Sharma", annual_income_inr=190000, issue_date_iso="2025-05-01", issuing_state="Uttar Pradesh")

    # Underage groom (20yo) fails even if bride is 21yo
    groom_young = IdentityDocData(full_name="Rohit Verma", date_of_birth_iso="2006-05-10", gender="Male", state="Uttar Pradesh", district="Agra")
    res_young = audit_citizen_application(
        id_doc=bride,
        income_doc=inc,
        user_category="General",
        residence_area="Urban",
        as_of_date=today,
        target_scheme_id="up_samuhik_vivah",
        extracted_slots={
            "groom_id": groom_young,
            "bank_passbook": BankOrPhotoData(account_holder_name="Pooja Sharma", bank_ifsc="PUNB0123400"),
        },
        uploaded_slot_ids=["id_card", "groom_id", "income_cert", "bank_passbook"],
    )
    assert res_young.overall_status == "REJECTION_RISK_DETECTED"

    # Eligible groom (23yo) passes with zero false NAME_MISMATCH
    groom_ok = IdentityDocData(full_name="Rohit Verma", date_of_birth_iso="2003-02-10", gender="Male", state="Uttar Pradesh", district="Agra")
    res_vivah_ok = audit_citizen_application(
        id_doc=bride,
        income_doc=inc,
        user_category="General",
        residence_area="Urban",
        as_of_date=today,
        target_scheme_id="up_samuhik_vivah",
        extracted_slots={
            "groom_id": groom_ok,
            "bank_passbook": BankOrPhotoData(account_holder_name="Pooja Sharma", bank_ifsc="PUNB0123400"),
        },
        uploaded_slot_ids=["id_card", "groom_id", "income_cert", "bank_passbook"],
    )
    assert res_vivah_ok.overall_status == "APPLICATION_READY"

    # Krishak Durghatna: 80 days -> reject (>75); 55 days -> pass with WARNING
    claimant = IdentityDocData(full_name="Geeta Yadav", date_of_birth_iso="1980-06-15", gender="Female", state="Uttar Pradesh", district="Etawah")
    acc_80 = (today - timedelta(days=80)).isoformat()
    res_expired_claim = audit_citizen_application(
        id_doc=claimant,
        income_doc=None,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=today,
        target_scheme_id="up_krishak_durghatna",
        extracted_slots={
            "khatauni": LandOrBusinessData(applicant_or_khatedar_name="Geeta Yadav", khata_number="00214"),
            "death_or_disability_cert": VitalOrMedicalData(subject_name="Late Suresh Yadav", accident_date_iso=acc_80),
            "fir_postmortem": VitalOrMedicalData(subject_name="Late Suresh Yadav", accident_date_iso=acc_80),
            "bank_passbook": BankOrPhotoData(account_holder_name="Geeta Yadav", bank_ifsc="SBIN0004321"),
        },
        uploaded_slot_ids=["id_card", "khatauni", "death_or_disability_cert", "fir_postmortem", "bank_passbook"],
    )
    assert res_expired_claim.overall_status == "REJECTION_RISK_DETECTED"

    acc_55 = (today - timedelta(days=55)).isoformat()
    res_warn_claim = audit_citizen_application(
        id_doc=claimant,
        income_doc=None,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=today,
        target_scheme_id="up_krishak_durghatna",
        extracted_slots={
            "khatauni": LandOrBusinessData(applicant_or_khatedar_name="Geeta Yadav", khata_number="00214"),
            "death_or_disability_cert": VitalOrMedicalData(subject_name="Late Suresh Yadav", accident_date_iso=acc_55),
            "fir_postmortem": VitalOrMedicalData(subject_name="Late Suresh Yadav", accident_date_iso=acc_55),
            "bank_passbook": BankOrPhotoData(account_holder_name="Geeta Yadav", bank_ifsc="SBIN0004321"),
        },
        uploaded_slot_ids=["id_card", "khatauni", "death_or_disability_cert", "fir_postmortem", "bank_passbook"],
    )
    assert res_warn_claim.overall_status == "APPLICATION_READY"
    assert any(c.rule_id == "CLAIM_DELAY_WARNING" and c.severity == "WARNING" for c in res_warn_claim.document_checks)


def test_cm_yuva_and_vishwakarma_25_trades():
    today = date(2026, 8, 1)
    youth = IdentityDocData(full_name="Ankit Tiwari", date_of_birth_iso="1999-03-20", gender="Male", state="Uttar Pradesh", district="Kanpur")

    # CM-YUVA fails below Class 8
    res_low_edu = audit_citizen_application(
        id_doc=youth,
        income_doc=None,
        user_category="General",
        as_of_date=today,
        target_scheme_id="up_cm_yuva",
        extracted_slots={
            "pan_card": youth,
            "education_cert": AcademicOrSkillData(student_or_applicant_name="Ankit Tiwari", highest_class_passed="Class 6", passed_status="Pass"),
            "skill_cert": AcademicOrSkillData(student_or_applicant_name="Ankit Tiwari", skill_certificate_number="RSETI-882"),
            "project_report": LandOrBusinessData(applicant_or_khatedar_name="Ankit Tiwari", project_cost_inr=350000),
            "bank_passbook": BankOrPhotoData(account_holder_name="Ankit Tiwari", bank_ifsc="BARB0KANPUR"),
        },
        uploaded_slot_ids=["id_card", "pan_card", "education_cert", "skill_cert", "project_report", "bank_passbook"],
    )
    assert res_low_edu.overall_status == "REJECTION_RISK_DETECTED"

    # Vishwakarma accepts alias "Badhai" (-> Carpenter), rejects "Software Engineer"
    res_bad_trade = audit_citizen_application(
        id_doc=youth,
        income_doc=None,
        user_category="General",
        as_of_date=today,
        target_scheme_id="up_vishwakarma_2",
        extracted_slots={
            "trade_cert": LandOrBusinessData(applicant_or_khatedar_name="Ankit Tiwari", trade_name="Software Engineer"),
            "bank_passbook": BankOrPhotoData(account_holder_name="Ankit Tiwari", bank_ifsc="BARB0KANPUR"),
        },
        uploaded_slot_ids=["id_card", "trade_cert", "bank_passbook"],
    )
    assert res_bad_trade.overall_status == "REJECTION_RISK_DETECTED"

    res_good_trade = audit_citizen_application(
        id_doc=youth,
        income_doc=None,
        user_category="General",
        as_of_date=today,
        target_scheme_id="up_vishwakarma_2",
        extracted_slots={
            "trade_cert": LandOrBusinessData(applicant_or_khatedar_name="Ankit Tiwari", trade_name="Badhai Woodcraft"),
            "bank_passbook": BankOrPhotoData(account_holder_name="Ankit Tiwari", bank_ifsc="BARB0KANPUR"),
        },
        uploaded_slot_ids=["id_card", "trade_cert", "bank_passbook"],
    )
    assert res_good_trade.overall_status == "APPLICATION_READY"


def test_portal_pack_zip_enforces_kb_limits_and_blocks_non_ready():
    client = TestClient(server.app)

    # Unknown session -> HTTP 400
    assert client.get("/api/export/portal-pack/unknown-id-999").status_code == 400

    # Non-ready session -> HTTP 400
    bad_audit = audit_citizen_application(
        id_doc=IdentityDocData(full_name="Kavita Singh", date_of_birth_iso="1995-01-01", gender="Female", state="Uttar Pradesh", district="Meerut"),
        income_doc=IncomeCertData(applicant_name="Wrong Name", annual_income_inr=100000, issue_date_iso="2025-01-01", issuing_state="Uttar Pradesh"),
    )
    bad_id = server._save_audit_session({"audit_result": bad_audit, "target_scheme_id": "up_widow_pension"})
    assert client.get(f"/api/export/portal-pack/{bad_id}").status_code == 400

    # Ready session for up_vishwakarma_2 -> valid ZIP strictly under KB caps + Devanagari-safe PDF
    img_bytes = _make_sample_image(900, 700, noise=True)
    artisan = IdentityDocData(full_name="Kavita Vishwakarma", date_of_birth_iso="1992-07-14", gender="Female", state="Uttar Pradesh", district="Meerut")
    slots = {
        "id_card": artisan,
        "trade_cert": LandOrBusinessData(applicant_or_khatedar_name="Kavita Vishwakarma", trade_name="Tailor"),
        "bank_passbook": BankOrPhotoData(account_holder_name="Kavita Vishwakarma", bank_ifsc="SBIN0005566"),
    }
    good_audit = audit_citizen_application(
        id_doc=artisan,
        income_doc=None,
        user_category="OBC",
        as_of_date=date(2026, 8, 1),
        target_scheme_id="up_vishwakarma_2",
        extracted_slots=slots,
        uploaded_slot_ids=["id_card", "trade_cert", "bank_passbook", "passport_photo"],
    )
    assert good_audit.overall_status == "APPLICATION_READY"

    good_id = server._save_audit_session({
        "audit_result": good_audit,
        "applicant_data": {"full_name": "Kavita Vishwakarma", "district": "Meerut", "user_category": "OBC"},
        "family_id": "UP-DIR-TEST",
        "scheme_id": "up_vishwakarma_2",
        "target_scheme_id": "up_vishwakarma_2",
        "scheme_name": "Vishwakarma Shram Samman Yojana 2.0",
        "department": "Department of MSME & Export Promotion, Uttar Pradesh",
        "extracted_slots": slots,
        "slot_files": {
            "id_card": img_bytes,
            "trade_cert": img_bytes,
            "bank_passbook": img_bytes,
            "passport_photo": img_bytes,
        },
    })

    zip_resp = client.get(f"/api/export/portal-pack/{good_id}")
    assert zip_resp.status_code == 200
    assert zip_resp.headers["content-type"].startswith("application/zip")

    with zipfile.ZipFile(io.BytesIO(zip_resp.content), "r") as zf:
        names = set(zf.namelist())
        assert "00_Filled_Application_Form.pdf" in names
        assert "00_Portal_Upload_Order_Guide.txt" in names
        assert len(zf.read("01_Aadhaar_Residence_Proof.pdf")) <= 100 * 1024
        assert len(zf.read("02_Trade_Verification_Certificate.pdf")) <= 200 * 1024
        assert len(zf.read("03_Bank_Passbook.pdf")) <= 100 * 1024
        assert len(zf.read("06_Passport_Photo.jpg")) <= 50 * 1024

    # Verify /api/pdf/application renders dynamic non-Ramesh PDF
    pdf_resp = client.post(f"/api/pdf/application?audit_id={good_id}")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF")
    assert b"Ramesh Kumar" not in pdf_resp.content


def test_frontend_floating_sathi_and_dark_mode_css():
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "frontend" / "styles.css").read_text(encoding="utf-8")

    assert 'id="sathiDockedPanel"' not in html
    assert 'id="sathiFab"' in html
    assert 'id="sathiPopover"' in html
    # Floating Sathi must live outside #stepSection2 and outside </main>
    assert html.index("</main>") < html.index('id="sathiFab"') < html.index('id="sathiPopover"')
    assert "[dir=\"rtl\"] .sathi-fab" in css
    assert 'class="dark-mode ' in html
    assert 'data-theme-toggle' not in html and 'id="darkModeBtn"' not in html
    assert 'class="dark-mode"' in (ROOT / "frontend" / "consent-gateway.html").read_text(encoding="utf-8")
    assert 'color-scheme:dark' in (ROOT / "frontend" / "filing.css").read_text(encoding="utf-8")
    for removed in ("homeStartDirectBtn", "Check Documents Directly", "bandSchemeSearchInput",
                    "UP Government Schemes", "Launch Citizen Portal", "Start Now"):
        assert removed not in html
    assert "body.dark-mode #sathiFab" in css
    assert "body.dark-mode #sathiPopover" in css

    js = (ROOT / "frontend" / "app.js").read_text(encoding="utf-8")
    assert "sathiThinkingBubble" in js
    assert "Sathi is thinking..." in js
    assert "साथी सोच रहा है..." in js
    assert "ساتھی سوچ رہا ہے..." in js
    assert "साथी सोचत बा..." in js
    assert "साथी सोचत अहै..." in js
    assert "@keyframes sathiDotPulse" in css
    assert "body.dark-mode #sathiThinkingBubble" in css
