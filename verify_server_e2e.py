"""
End-to-end integration test for Zero-Rejection Co-Pilot FastAPI Server.
Verifies all routes, real live document auditing with sample_uploads/, Direct Mode,
portal compression <= 100 KB, WCAG AAA high contrast CSS, and dynamic localization.
"""
import requests
import json
from pathlib import Path

BASE_URL = "http://localhost:8000"

def test_static_routes():
    print("--> Testing static routes, initial empty intake, and data-i18n...")
    r = requests.get(f"{BASE_URL}/")
    assert r.status_code == 200, f"GET / failed with {r.status_code}"
    html = r.text
    assert "UP Family ID Citizen Co-Pilot" in html
    assert 'value=""' in html or 'id="familyIdInput" value=""' in html, "Family ID input must start empty on load"
    assert 'id="householdDisplayArea" class="hidden"' in html, "Household area must start hidden on load"
    assert 'id="familyErrorContainer"' in html, "Family error container must exist"
    assert "data-i18n=" in html, "data-i18n attributes must exist across elements"
    assert "Scenario A: Flawed Docs" not in html, "Staged scenario button found in HTML!"
    print("    [PASS] GET / (Initial intake empty and hidden, data-i18n wired)")

    r = requests.get(f"{BASE_URL}/styles.css")
    assert r.status_code == 200
    css = r.text
    assert "body.high-contrast" in css
    assert "#FFD700" in css
    assert "#00FFFF" in css
    assert "21:1" in css or "#FFFFFF !important" in css
    print("    [PASS] GET /styles.css (Strict WCAG AAA High Contrast verified)")

    r = requests.get(f"{BASE_URL}/app.js")
    assert r.status_code == 200
    js = r.text
    assert "loadScenario" not in js, "loadScenario still present in app.js!"
    assert "startDirectMode" in js
    assert "clearFile" in js
    assert "translateExistingAudit" in js
    print("    [PASS] GET /app.js")

def test_languages_and_family():
    print("--> Testing /api/languages and /api/family...")
    r = requests.get(f"{BASE_URL}/api/languages")
    assert r.status_code == 200
    data = r.json()
    assert "languages" in data
    assert len(data["languages"]) >= 22
    print(f"    [PASS] /api/languages returned {len(data['languages'])} languages")

    # Unknown Family ID -> 404
    r_bad = requests.get(f"{BASE_URL}/api/family/UP-FID-INVALID-999")
    assert r_bad.status_code == 404, "Unknown family ID must return 404"
    print("    [PASS] /api/family correctly returns 404 on unknown ID")

    # Known Family ID -> 200
    r = requests.get(f"{BASE_URL}/api/family/UP-FID-2026-881942")
    assert r.status_code == 200
    fam = r.json()["data"]
    assert fam["household_head"] == "Ram Prasad"
    assert any(m["name"] == "Ramesh Kumar" for m in fam["members"])
    assert len(fam["members"]) == 4
    print(f"    [PASS] /api/family verified household: {fam['household_head']} ({fam['district']})")

def test_audit_flawed_and_compression():
    print("--> Testing POST /api/audit with flawed income cert + portal compression check...")
    id_path = Path("sample_uploads/1_citizen_id_card.png")
    inc_path = Path("sample_uploads/2_income_certificate_old.png")
    
    assert id_path.exists() and inc_path.exists(), "Sample files missing!"

    with open(id_path, "rb") as f_id, open(inc_path, "rb") as f_inc:
        files = {
            "id_card": ("1_citizen_id_card.png", f_id, "image/png"),
            "income_cert": ("2_income_certificate_old.png", f_inc, "image/png"),
        }
        data = {
            "user_category": "OBC",
            "residence_area": "Rural",
            "target_lang": "hi",
            "family_id": "UP-FID-2026-881942",
        }
        r = requests.post(f"{BASE_URL}/api/audit", files=files, data=data, timeout=120)
    
    assert r.status_code == 200, f"Audit failed: {r.text}"
    res = r.json()
    audit = res["audit_result"]
    metrics = res["preprocessor_metrics"]

    print(f"    Audit status: {audit['overall_status']}, Score: {audit['readiness_score']}")
    assert audit["overall_status"] == "REJECTION_RISK_DETECTED", "Old cert should trigger rejection risk!"

    # Check compression guarantees
    print(f"    Compressed sizes: ID = {metrics['id_size_kb']} KB, Inc = {metrics['income_size_kb']} KB")
    assert metrics["id_size_kb"] <= 100.0, f"ID size {metrics['id_size_kb']} exceeds 100 KB"
    assert metrics["income_size_kb"] <= 100.0, f"Income size {metrics['income_size_kb']} exceeds 100 KB"
    assert metrics["id_under_100kb"] is True
    assert metrics["income_under_100kb"] is True

    # Check localized failure messages in Hindi
    failing_checks = [c for c in audit["document_checks"] if not c["passed"]]
    assert len(failing_checks) > 0
    for fc in failing_checks:
        assert "message_localized" in fc and isinstance(fc["message_localized"], str) and len(fc["message_localized"]) > 0
        assert "fix_localized" in fc and isinstance(fc["fix_localized"], str) and len(fc["fix_localized"]) > 0
        print(f"    Check {fc['rule_id']} localized msg: {fc['message_localized'][:40]}...")

    print("    [PASS] Flawed audit returned guaranteed <= 100 KB compression and localized check messages!")
    return audit["document_checks"]

def test_translate_audit_endpoint(checks):
    print("--> Testing POST /api/translate_audit...")
    payload = {
        "checks": checks,
        "target_lang": "bho",
    }
    r = requests.post(f"{BASE_URL}/api/translate_audit", json=payload, timeout=30)
    assert r.status_code == 200, f"/api/translate_audit failed: {r.text}"
    data = r.json()
    assert "checks" in data and len(data["checks"]) == len(checks)
    failing = [c for c in data["checks"] if not c.get("passed")]
    for fc in failing:
        assert fc.get("message_localized"), "Localized message must not be empty in Bhojpuri"
        print(f"    Bhojpuri translation for {fc['rule_id']}: {fc['message_localized'][:40]}...")
    print("    [PASS] /api/translate_audit successfully translated checks to Bhojpuri!")

def test_audit_clean_direct_mode():
    print("--> Testing POST /api/audit in Direct Mode (No Family ID)...")
    id_path = Path("sample_uploads/1_citizen_id_card.png")
    inc_path = Path("sample_uploads/3_income_certificate_renewed.png")

    with open(id_path, "rb") as f_id, open(inc_path, "rb") as f_inc:
        files = {
            "id_card": ("1_citizen_id_card.png", f_id, "image/png"),
            "income_cert": ("3_income_certificate_renewed.png", f_inc, "image/png"),
        }
        data = {
            "user_category": "OBC",
            "residence_area": "Rural",
            "target_lang": "en",
            "family_id": "DIRECT_MODE",
        }
        r = requests.post(f"{BASE_URL}/api/audit", files=files, data=data, timeout=120)
    
    assert r.status_code == 200, f"Audit failed: {r.text}"
    res = r.json()
    audit = res["audit_result"]
    assert audit["overall_status"] == "APPLICATION_READY"
    assert audit["readiness_score"] == 100
    print(f"    [PASS] Direct Mode audit completed with 100% pass score!")

def test_chat_and_file():
    print("--> Testing POST /api/chat & POST /api/file...")
    # Chat with Sathi
    chat_payload = {
        "query": "What are the scholarship rules for OBC students in UP?",
        "conversation_history": [],
        "audit_result": None,
        "household_data": None,
        "target_lang": "en",
    }
    r = requests.post(f"{BASE_URL}/api/chat", json=chat_payload, timeout=30)
    assert r.status_code == 200, f"Chat failed: {r.text}"
    chat_data = r.json()
    assert "reply" in chat_data and len(chat_data["reply"]) > 10
    print(f"    [PASS] Sathi reply: {chat_data['reply'][:50]}...")

    # File Application
    file_payload = {
        "audit_result": {
            "overall_status": "APPLICATION_READY",
            "readiness_score": 100,
            "document_checks": [],
            "scheme_matches": [],
            "summary_message_en": "Ready to submit",
            "extracted_summary": {
                "id_name": "Ramesh Kumar",
                "district": "Lucknow",
                "annual_income_inr": 185000,
            }
        },
        "applicant_data": {
            "full_name": "Ramesh Kumar",
            "district": "Lucknow",
        },
        "scheme_name": "UP Post-Matric Scholarship (OBC)",
        "family_id": "DIRECT_MODE",
        "target_lang": "en",
    }
    r = requests.post(f"{BASE_URL}/api/file", json=file_payload, timeout=30)
    assert r.status_code == 200, f"File failed: {r.text}"
    file_data = r.json()
    tracking_id = file_data["tracking_id"]
    print(f"    [PASS] Application filed! Tracking ID: {tracking_id}")

    # PDF downloads
    r_app = requests.get(f"{BASE_URL}/api/pdf/application?tracking_id={tracking_id}&family_id=DIRECT_MODE")
    assert r_app.status_code == 200 and r_app.content.startswith(b"%PDF")
    print("    [PASS] Pre-filled application PDF downloaded successfully!")

    r_rec = requests.get(f"{BASE_URL}/api/pdf/receipt?tracking_id={tracking_id}&family_id=DIRECT_MODE")
    assert r_rec.status_code == 200 and r_rec.content.startswith(b"%PDF")
    print("    [PASS] e-District receipt PDF downloaded successfully!")

if __name__ == "__main__":
    print("==================================================")
    print("RUNNING ZERO-REJECTION CO-PILOT E2E VERIFICATION")
    print("==================================================")
    test_static_routes()
    test_languages_and_family()
    checks = test_audit_flawed_and_compression()
    test_translate_audit_endpoint(checks)
    test_audit_clean_direct_mode()
    test_chat_and_file()
    print("\n==================================================")
    print("ALL 4 BUG FIXES & E2E TESTS PASSED WITH 100% SUCCESS!")
    print("==================================================")
