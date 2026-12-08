#!/usr/bin/env python3
"""End-to-end sandbox verification against localhost (or an explicit --base-url).

Exercises the running API and actual OCR with demo and synthetic specimens:
  1. /health (pre-audit + post-audit Render vm_hwm_mb < 400 MB)
  2. Live Jury Sandbox /specimens/... HTTP 200 assets
  3. All 4 Showcase Households GET /api/family/{id} live KPI parity & PII guard
  4. POST /api/simulate-eligibility exact boundary flips (< 50 ms, Zero LLM)
  5. Real HTTPS /api/audit uploads:
     - Fam #1 Ramesh Kumar BLURRY fail (blur_heatmap_b64, consistency_matrix, Edge PII 0 leaks)
     - Fam #1 Ramesh Kumar SMEARED fail (regional smudge heatmap, fail-closed)
     - Fam #1 Ramesh Kumar VALID 6/6 -> APPLICATION_READY -> PDF + ZIP + Simulate Submit + /verify
     - Fam #2 Sunita Devi Widow Pension 4/4 -> APPLICATION_READY -> Form PDF
     - Fam #3 Mahendra Singh Yadav PM-KISAN Khatauni 3/3 -> APPLICATION_READY
  6. OTP, DigiLocker scopes, all catalog routes, and signed download links
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
from pathlib import Path
import re
import secrets
import sys
import time
from tempfile import TemporaryDirectory
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import requests

ROOT = Path(__file__).resolve().parent.parent
TWELVE_DIGIT_RE = re.compile(r"(?<!\d)\d{4}[\s\-]?\d{4}[\s\-]?\d{4}(?!\d)")


def _compress_for_upload(path: Path, max_dim: int = 1600, max_kb: int = 430) -> Tuple[str, bytes, str]:
    raw = path.read_bytes()
    if path.suffix.lower() in {".jpg", ".jpeg"} and len(raw) <= max_kb * 1024:
        return (path.name, raw, "image/jpeg")
    with Image.open(io.BytesIO(raw)) as img:
        im = ImageOps.exif_transpose(img).convert("RGB")
        if max(im.size) > max_dim:
            im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        for q in (88, 78, 68, 55):
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=q, optimize=True)
            data = buf.getvalue()
            if len(data) <= max_kb * 1024 or q == 55:
                return (path.with_suffix(".jpg").name, data, "image/jpeg")
    return (path.name, raw, "image/jpeg")


def _post_audit(base_url: str, data: Dict[str, str], slot_paths: Dict[str, Path]) -> Tuple[float, Dict[str, Any]]:
    files = []
    for slot_id, p in slot_paths.items():
        fname, payload, mime = _compress_for_upload(p)
        files.append((f"slot_{slot_id}", (fname, payload, mime)))
    t0 = time.perf_counter()
    resp = requests.post(f"{base_url}/api/audit", data=data, files=files, timeout=(10, 180))
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    if resp.status_code != 200:
        raise RuntimeError(f"POST /api/audit failed ({resp.status_code}): {resp.text[:350]}")
    return elapsed_ms, resp.json()


def check_citizen_journey(base: str) -> None:
    """Exercise both consent layers and inspect a real generated portal package."""
    from zipfile import ZipFile
    import pymupdf

    fid, mid = "UP-FID-2026-410285", "UP-M-410285-1"
    with requests.Session() as client:
        def post(path, body):
            response = client.post(base + path, json=body, timeout=30)
            response.raise_for_status()
            return response.json()

        def authorize(purpose, scopes):
            verifier = secrets.token_urlsafe(40)
            challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
            subject = {"family_id": fid, "purpose": purpose, "code_challenge": challenge}
            if purpose == "digilocker":
                subject["member_id"] = mid
            state = post("/api/auth/sandbox-init", subject)
            code = post("/api/auth/sandbox-init", {"state": state["state"], "challenge_nonce": state["challenge_nonce"],
                        "otp": state["sandbox_otp_hint"], "consented_docs": scopes})
            grant = post("/api/auth/sandbox-exchange", {"state": state["state"], "auth_code": code["auth_code"],
                         "family_id": fid, "consented_docs": scopes, "code_verifier": verifier})
            assert grant["authorized"] and set(grant["verified_scopes"]) == set(scopes), "Consent exchange"

        authorize("family_otp", ["family_roster"])
        who = {"family_id": fid, "member_id": mid}
        preview = dict(who, verified_session=True)
        manual = post("/api/copilot/digilocker-preview", preview)
        assert manual["track_b_needs_upload"] and not manual["digilocker_layer"]["records"], "Manual track"
        authorize("digilocker", ["id_card", "income_cert", "bank_passbook"])
        tracks = post("/api/copilot/digilocker-preview", preview)
        pension = "up_old_age_pension"
        assert any(row["scheme_id"] == pension for row in tracks["track_a_fast_track"]), "Ready pension"
        for language in ("hi", "en", "bho", "awa", "ur"):
            reply = post("/api/copilot/message", dict(who, event="restore", target_lang=language))
            assert reply["opening"] and 1 <= len(reply["bullets"]) <= 4 and reply["prompt"], language
        ready = post("/api/copilot/fast-track-pack", dict(who, consent_granted=True, scheme_id=pension))
        links = client.get(base + "/api/copilot/pack-links/" + ready["audit_id"], timeout=30).json()
        for name in ("receipt", "application"):
            pdf = client.get(base + links[name], timeout=30)
            pdf.raise_for_status()
            with pymupdf.open(stream=pdf.content, filetype="pdf") as document:
                assert document.page_count > 0, name
                if name == "receipt":
                    assert "Harihar Ram" in "".join(page.get_text() for page in document), "Receipt applicant"
        with ZipFile(io.BytesIO(client.get(base + links["portal_pack"], timeout=30).content)) as archive:
            assert archive.testzip() is None and any(n.endswith(".pdf") for n in archive.namelist()), "Portal ZIP"
        assert "Pre-Submission Audit Verified" in client.get(links["verify"], timeout=30).text, "Signed QR"
        assert post("/api/auth/sandbox-signout", {})["signed_out"], "Sign out"
        assert client.post(base + "/api/copilot/digilocker-preview", json=preview, timeout=30).status_code == 403, "Signed out session"


def generated_land_kit(folder: Path) -> Path:
    """Small labeled OCR fixtures for a checkout without the optional full-size jury kits."""
    font = ImageFont.truetype(str(ROOT / "assets/fonts/NotoSansDevanagari-Regular.ttf"), 30)
    name = "Mahendra Singh Yadav"
    documents = {
        "01_identity_card.jpg": ["Identity - Uttar Pradesh", f"Full Name: {name}", "DOB: 1979-04-16", "Gender: Male", "District: Jhansi"],
        "05_khatauni_land_record.jpg": ["Khatauni", f"Khatedar: {name}", "Khata No: 0000720", "Gata No: 418", "Area: 2 hectares"],
        "06_bank_passbook.jpg": ["Bank passbook", f"Account Holder: {name}", "IFSC: PUNB0061400", "Last 4: 4720", "DBT: active"],
    }
    for filename, lines in documents.items():
        image = Image.new("RGB", (850, 540), "white")
        draw = ImageDraw.Draw(image)
        for i, line in enumerate(["TEST SPECIMEN", *lines, "Uttar Pradesh"]):
            draw.text((70, 24 + i * 62), line, fill="black", font=font)
        image.save(folder / filename, quality=95)
    return folder


def main(fixture_dir: Path) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8011")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    rows: List[Tuple[str, str, str]] = []
    failures: List[str] = []

    def rec(name: str, ok: bool, detail: str) -> None:
        verdict = "PASS" if ok else "FAIL"
        rows.append((name, verdict, detail))
        print(f"[{verdict}] {name}", file=sys.stderr, flush=True)
        if not ok:
            failures.append(f"{name}: {detail}")

    # 1. Pre-audit /health
    h0 = requests.get(f"{base}/health", timeout=30).json()
    rss0 = h0.get("vm_rss_mb")
    hwm0 = h0.get("vm_hwm_mb")
    rec(
        "Health (Pre-Audit)",
        h0.get("status") == "ok",
        f"ocr={h0.get('ocr_primary_provider')}, rss={rss0} MB, hwm={hwm0} MB",
    )

    try:
        check_citizen_journey(base)
    except (AssertionError, requests.RequestException, ValueError, KeyError) as exc:
        rec("Citizen OTP, manual and digital tracks, four exports, sign out", False, str(exc))
    else:
        rec("Citizen OTP, manual and digital tracks, four exports, sign out", True, "Five languages; PDF content, ZIP integrity and signed QR verified")

    households = requests.get(base + "/api/family/samples", timeout=30).json()["households"]
    schemes = requests.get(base + "/api/schemes", timeout=30).json()["schemes"]
    for route, items, key in (("family", households, "family_id"), ("schemes", schemes, "scheme_id")):
        statuses = [requests.get(f"{base}/api/{route}/{item[key]}", timeout=20).status_code for item in items]
        rec(f"{route} catalog detail routes", bool(items) and all(s == 200 for s in statuses), f"{statuses.count(200)}/{len(items)} returned 200")

    # 2. Frontend & /specimens static assets
    asset_ok = True
    asset_notes = []
    for rel in [
        "/",
        "/app.js",
        "/specimens/ramesh_blurry/02_income_cert_BLURRY.jpg",
        "/specimens/ramesh_valid/02_income_cert_VALID.jpg",
        "/specimens/sunita_widow/04_death_cert_form6.jpg",
    ]:
        r = requests.get(f"{base}{rel}", timeout=25)
        asset_notes.append(f"{rel.split('/')[-1] or 'index'}={r.status_code}")
        if r.status_code != 200:
            asset_ok = False
    rec("Static & Live Jury Specimens", asset_ok, ", ".join(asset_notes))

    # 3. Showcase 4 Families GET /api/family/{id}
    fam_expected = [
        ("UP-FID-2026-881942", "Ram Prasad"),
        ("UP-FID-2026-410285", "Harihar Ram"),
        ("UP-FID-2026-614720", "Mahendra Singh Yadav"),
        ("UP-FID-2026-307925", "Rameshwar Maurya"),
    ]
    for fid, expected_head in fam_expected:
        fr = requests.get(f"{base}/api/family/{fid}", timeout=25)
        ok_f = fr.status_code == 200
        note = f"HTTP {fr.status_code}"
        if ok_f:
            fd = fr.json().get("data", {})
            raw_txt = fr.text
            ration_no = str(fd.get("ration_card_no") or "")
            sanitized_txt = raw_txt.replace(fid, "")
            if ration_no:
                sanitized_txt = sanitized_txt.replace(ration_no, "")
            no_late_husband = "Late Husband of" not in raw_txt
            no_12digit = not TWELVE_DIGIT_RE.search(sanitized_txt)
            ok_f = (
                fd.get("household_head") == expected_head
                and int(fd.get("total_proactive_schemes_found") or 0) >= 1
                and no_late_husband
                and no_12digit
            )
            note = (
                f"{fd.get('household_head')} | eligible={fd.get('total_proactive_schemes_found')} "
                f"| blocked={fd.get('blocked_schemes_count')} | zero_pii_leaks={no_12digit and no_late_husband}"
            )
        rec(f"Family Lookup {fid}", ok_f, note)

    # 4. What-If Simulator boundary checks
    sim1 = requests.post(f"{base}/api/simulate-eligibility", json={"age": 65, "annual_income_inr": 46080, "residence_area": "Rural", "is_student": False}, timeout=20).json()
    sim2 = requests.post(f"{base}/api/simulate-eligibility", json={"age": 65, "annual_income_inr": 46081, "residence_area": "Rural", "is_student": False}, timeout=20).json()
    sim_k1 = requests.post(f"{base}/api/simulate-eligibility", json={"age": 45, "has_land_record": True, "accident_days_ago": 75, "is_student": False}, timeout=20).json()
    sim_k2 = requests.post(f"{base}/api/simulate-eligibility", json={"age": 45, "has_land_record": True, "accident_days_ago": 76, "is_student": False}, timeout=20).json()
    o1 = next(s["eligible"] for s in sim1["schemes"] if s["scheme_id"] == "up_old_age_pension")
    o2 = next(s["eligible"] for s in sim2["schemes"] if s["scheme_id"] == "up_old_age_pension")
    k1 = next(s["eligible"] for s in sim_k1["schemes"] if s["scheme_id"] == "up_krishak_durghatna")
    k2 = next(s["eligible"] for s in sim_k2["schemes"] if s["scheme_id"] == "up_krishak_durghatna")
    sim_ok = (o1 is True and o2 is False and k1 is True and k2 is False and float(sim1.get("eval_ms") or 99) < 50.0)
    rec("What-If Policy Simulator (<50ms)", sim_ok, f"OAP 46080->True/46081->False, Krishak 75d->True/76d->False, eval_ms={sim1.get('eval_ms')}")

    # 5A. Ramesh Kumar BLURRY fail (real upload)
    spec_blur = ROOT / "frontend" / "specimens" / "ramesh_blurry"
    ms_b, res_b = _post_audit(
        base,
        {"scheme_id": "up_post_matric_obc", "family_id": "UP-FID-2026-881942", "user_category": "OBC", "residence_area": "Urban", "target_lang": "hi"},
        {
            "id_card": spec_blur / "01_identity_card.jpg",
            "income_cert": spec_blur / "02_income_cert_BLURRY.jpg",
            "caste_cert": spec_blur / "03_caste_cert.jpg",
            "prev_marksheet": spec_blur / "04_marksheet.jpg",
            "fee_bonafide": spec_blur / "05_fee_receipt.jpg",
            "bank_passbook": spec_blur / "06_bank_passbook.jpg",
        },
    )
    blur_chk = next((c for c in res_b["audit_result"]["document_checks"] if c["rule_id"] == "BLURRY_IMAGE" and not c["passed"]), None)
    edge_b = res_b.get("edge_redaction_stats") or {}
    ue_b = res_b.get("unit_economics") or {}
    cm_b = res_b["audit_result"].get("consistency_matrix") or []
    ok_blur = (
        res_b["audit_result"]["overall_status"] == "REJECTION_RISK_DETECTED"
        and blur_chk is not None
        and bool(blur_chk.get("blur_heatmap_b64"))
        and len(cm_b) == 5
        and edge_b.get("raw_pii_sent_to_llm") is False
        and float(ue_b.get("estimated_api_cost_inr") or 0) >= 0.0
    )
    rec(
        "Fam #1 Ramesh BLURRY Audit",
        ok_blur,
        f"status={res_b['audit_result']['overall_status']}, score={res_b['audit_result']['readiness_score']}, heatmap={bool(blur_chk and blur_chk.get('blur_heatmap_b64'))}, ocr_ms={res_b['pipeline_telemetry']['ocr_ms']}, provider={res_b['pipeline_telemetry']['ocr_provider']}",
    )

    # 5B. Ramesh Kumar SMEARED fail (from demo_kits if present)
    smeared_path = ROOT / "demo_kits" / "01_UP-FID-2026-881942_Ram_Prasad" / "02_Ramesh_Kumar_Son" / "02_income_cert_SMEARED.jpg"
    generated_smear = not smeared_path.is_file()
    if generated_smear:
        smeared_path = fixture_dir / "regional_smear.jpg"
        with Image.open(ROOT / "frontend/specimens/ramesh_valid/02_income_cert_VALID.jpg") as original:
            sample = original.convert("RGB")
            w, h = sample.size
            box = (w//3, h//3, 9*w//10, 9*h//10)
            smudge = sample.crop(box).filter(ImageFilter.GaussianBlur(10))
            sample.paste(Image.blend(smudge, Image.new("RGB", smudge.size, "#b0b0b0"), 0.55), box)
            sample.save(smeared_path, quality=90)
    if smeared_path.is_file():
        ms_s, res_s = _post_audit(
            base,
            {"scheme_id": "up_post_matric_obc", "family_id": "UP-FID-2026-881942", "user_category": "OBC", "residence_area": "Urban", "target_lang": "en"},
            {
                "id_card": spec_blur / "01_identity_card.jpg",
                "income_cert": smeared_path,
                "caste_cert": spec_blur / "03_caste_cert.jpg",
                "prev_marksheet": spec_blur / "04_marksheet.jpg",
                "fee_bonafide": spec_blur / "05_fee_receipt.jpg",
                "bank_passbook": spec_blur / "06_bank_passbook.jpg",
            },
        )
        sm_chk = next((c for c in res_s["audit_result"]["document_checks"] if c["rule_id"] == "BLURRY_IMAGE" and not c["passed"]), None)
        ok_smear = res_s["audit_result"]["overall_status"] == "REJECTION_RISK_DETECTED" and bool(sm_chk and sm_chk.get("blur_heatmap_b64"))
        rec(
            "Fam #1 Ramesh SMEARED Audit" + (" (generated)" if generated_smear else ""),
            ok_smear,
            f"status={res_s['audit_result']['overall_status']}, blur_heatmap={bool(sm_chk and sm_chk.get('blur_heatmap_b64'))}, wall_ms={ms_s}",
        )

    # 5C. Ramesh Kumar VALID 6/6 + PDF + ZIP + Receipt + /verify
    spec_val = ROOT / "frontend" / "specimens" / "ramesh_valid"
    ms_v, res_v = _post_audit(
        base,
        {"scheme_id": "up_post_matric_obc", "family_id": "UP-FID-2026-881942", "user_category": "OBC", "residence_area": "Urban", "target_lang": "en"},
        {
            "id_card": spec_val / "01_identity_card.jpg",
            "income_cert": spec_val / "02_income_cert_VALID.jpg",
            "caste_cert": spec_val / "03_caste_cert.jpg",
            "prev_marksheet": spec_val / "04_marksheet.jpg",
            "fee_bonafide": spec_val / "05_fee_receipt.jpg",
            "bank_passbook": spec_val / "06_bank_passbook.jpg",
        },
    )
    aid_v = res_v["audit_id"]
    cm_v = res_v["audit_result"].get("consistency_matrix") or []
    ue_v = res_v.get("unit_economics") or {}
    pdf_v = requests.get(f"{base}/api/pdf/application", params={"audit_id": aid_v}, timeout=30)
    zip_v = requests.get(f"{base}/api/export/portal-pack/{aid_v}", timeout=30)
    sub_resp = requests.post(
        f"{base}/api/file",
        json={"audit_id": aid_v, "scheme_name": "UP Post-Matric Scholarship (OBC)", "target_lang": "en"},
        timeout=30,
    )
    sub_v = sub_resp.json() if sub_resp.status_code == 200 else {}
    tracking_v = sub_v.get("tracking_id") or ""
    rec_v = requests.get(f"{base}/api/pdf/receipt", params={"audit_id": aid_v, "tracking_id": tracking_v}, timeout=30) if tracking_v else None
    links = requests.get(f"{base}/api/copilot/pack-links/{aid_v}", timeout=30).json()
    ver_ok = bool(links.get("verify") and "Pre-Submission Audit Verified" in requests.get(links["verify"], timeout=25).text
                  and rec_v is not None and rec_v.status_code == 200 and rec_v.content.startswith(b"%PDF"))
    ok_rv = (
        res_v["audit_result"]["overall_status"] == "APPLICATION_READY"
        and res_v["audit_result"]["readiness_score"] == 100
        and len(cm_v) == 5
        and pdf_v.status_code == 200 and pdf_v.content.startswith(b"%PDF") and len(pdf_v.content) > 10000
        and zip_v.status_code == 200 and zip_v.content[:2] == b"PK"
        and sub_v.get("status") == "PRE_AUDIT_PACKAGE_FINALIZED"
        and ver_ok
    )
    rec(
        "Fam #1 Ramesh VALID + PDF/ZIP/Receipt",
        ok_rv,
        f"score={res_v['audit_result']['readiness_score']}, ocr_ms={res_v['pipeline_telemetry']['ocr_ms']}, pdf_kb={len(pdf_v.content)//1024}, zip_kb={len(zip_v.content)//1024}, receipt_kb={(len(rec_v.content)//1024) if rec_v else 0}, cost_inr={ue_v.get('estimated_api_cost_inr')}, qr_page_ok={ver_ok}",
    )

    # 5D. Sunita Devi Widow Pension 4/4 + PDF
    spec_sun = ROOT / "frontend" / "specimens" / "sunita_widow"
    ms_w, res_w = _post_audit(
        base,
        {"scheme_id": "up_widow_pension", "family_id": "UP-FID-2026-410285", "user_category": "SC", "residence_area": "Rural", "target_lang": "en"},
        {
            "id_card": spec_sun / "01_identity_card.jpg",
            "income_cert": spec_sun / "02_income_cert.jpg",
            "death_cert": spec_sun / "04_death_cert_form6.jpg",
            "bank_passbook": spec_sun / "06_bank_passbook.jpg",
        },
    )
    pdf_w = requests.get(f"{base}/api/pdf/application", params={"audit_id": res_w["audit_id"]}, timeout=30)
    ok_w = (
        res_w["audit_result"]["overall_status"] == "APPLICATION_READY"
        and pdf_w.status_code == 200 and pdf_w.content.startswith(b"%PDF") and len(pdf_w.content) > 10000
    )
    rec(
        "Fam #2 Sunita Widow + Form PDF",
        ok_w,
        f"status={res_w['audit_result']['overall_status']}, score={res_w['audit_result']['readiness_score']}, ocr_ms={res_w['pipeline_telemetry']['ocr_ms']}, pdf_kb={len(pdf_w.content)//1024}",
    )

    # 5E. Mahendra Singh Yadav PM-KISAN Khatauni 3/3
    msy_dir = ROOT / "demo_kits" / "05_UP-FID-2026-614720_Mahendra_Singh_Yadav" / "01_Mahendra_Singh_Yadav_Self"
    generated_land = not msy_dir.is_dir()
    if generated_land:
        msy_dir = generated_land_kit(fixture_dir)
    if msy_dir.is_dir():
        ms_m, res_m = _post_audit(
            base,
            {"scheme_id": "up_pm_kisan_agristack", "family_id": "UP-FID-2026-614720", "user_category": "OBC", "residence_area": "Rural", "target_lang": "en"},
            {
                "id_card": msy_dir / "01_identity_card.jpg",
                "khatauni": msy_dir / "05_khatauni_land_record.jpg",
                "bank_passbook": msy_dir / "06_bank_passbook.jpg",
            },
        )
        ok_m = res_m["audit_result"]["overall_status"] == "APPLICATION_READY"
        rec(
            "Fam #3 Mahendra PM-KISAN Khatauni" + (" (generated)" if generated_land else ""),
            ok_m,
            f"status={res_m['audit_result']['overall_status']}, score={res_m['audit_result']['readiness_score']}, ocr_ms={res_m['pipeline_telemetry']['ocr_ms']}",
        )

    # 6. Post-audit /health peak RAM guard (< 400 MB)
    h1 = requests.get(f"{base}/health", timeout=30).json()
    rss1 = h1.get("vm_rss_mb")
    hwm1 = h1.get("vm_hwm_mb")
    if hwm1 is None and sys.platform == "win32" and requests.utils.urlparse(base).hostname in {"localhost", "127.0.0.1", "::1"}:
        rows.append(("Linux peak RAM", "SKIP", "Local Windows server does not expose Linux VmHWM"))
    else:
        rec("Post-audit peak RAM", hwm1 is not None and 0 < hwm1 < 400, f"rss={rss1} MB, peak={hwm1} MB")

    print("\n| Verification Gate | Verdict | Live Measured Evidence |")
    print("| :--- | :--- | :--- |")
    for name, verdict, detail in rows:
        print(f"| {name} | **{verdict}** | {detail} |")
    print()

    if failures:
        print(f"FAILED ({len(failures)}):", file=sys.stderr)
        for f in failures:
            print(f" - {f}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    with TemporaryDirectory(prefix="esathi-check-") as scratch:
        raise SystemExit(main(Path(scratch)))
