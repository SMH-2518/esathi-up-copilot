"""Automated Phase-1 Gatekeeper for Zero-Rejection Co-Pilot.

Run: python verify_phase1.py
Exit code 0 = Safe to commit and start Phase 2 (FastAPI + GIGW 3.0 Portal).
Exit code 1 = Copy-paste the [FAIL] lines directly back to your coding agent.
"""

from __future__ import annotations

import inspect
import os
import re
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Any, Callable, Dict, List

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv()

FAILURES: List[str] = []
WARNINGS: List[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"[PASS] {name}" + (f" -> {detail}" if detail else ""))
    else:
        msg = f"{name}" + (f" -> {detail}" if detail else "")
        FAILURES.append(msg)
        print(f"[FAIL] {msg}")


def warn(name: str, detail: str) -> None:
    msg = f"{name} -> {detail}"
    WARNINGS.append(msg)
    print(f"[WARN] {msg}")


def read_text(rel_path: str) -> str:
    p = ROOT / rel_path
    return p.read_text(encoding="utf-8", errors="ignore") if p.exists() else ""


def extract_pdf_text_streams(pdf_bytes: bytes) -> str:
    """Decompress FlateDecode PDF streams with stdlib zlib to verify rendered text."""
    chunks: List[str] = [pdf_bytes.decode("latin-1", errors="ignore")]
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.DOTALL):
        raw = match.group(1)
        try:
            chunks.append(zlib.decompress(raw).decode("latin-1", errors="ignore"))
        except Exception:
            pass
    return "\n".join(chunks)


def call_with_matching_kwargs(fn: Callable[..., Any], pool: Dict[str, Any]) -> Any:
    """Call a PDF generator flexibly even if the agent slightly renamed/reordered args."""
    sig = inspect.signature(fn)
    kwargs = {}
    for pname, param in sig.parameters.items():
        if pname in pool:
            kwargs[pname] = pool[pname]
        elif param.default is inspect.Parameter.empty:
            raise TypeError(f"Missing required arg '{pname}' for {fn.__name__}{sig}")
    return fn(**kwargs)


def gate_1_pytest() -> None:
    print("\n=== GATE 1: PYTEST SUITE ===")
    res = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    summary = (res.stdout + "\n" + res.stderr).strip().splitlines()
    last_line = summary[-1] if summary else "no output"
    check("pytest passes", res.returncode == 0, last_line)


def gate_2_anti_shortcut_audit() -> None:
    print("\n=== GATE 2: ANTI-SHORTCUT CODE AUDIT ===")

    # 1. bhashini_client.py
    b_src = read_text("src/bhashini_client.py")
    check("bhashini_client.py exists", bool(b_src))
    check("Removed 8.8.8.8 socket probe", "8.8.8.8" not in b_src and "_is_network_available" not in b_src)
    check("Removed fake sine-wave audio chime", "_generate_synthetic_chime_wav" not in b_src)
    check("Removed substring-hijack DIALECT_KNOWLEDGE_BASE", "DIALECT_KNOWLEDGE_BASE" not in b_src)
    check(
        "translate_text() calls BHASHINI NMT endpoint",
        "translation_service_id" in b_src and '"taskType": "translation"' in b_src
        and b_src.count("callback_url") >= 3,
        "Verify BHASHINI translation inference POST is wired inside translate_text()",
    )

    # 2. pdf_generator.py
    p_src = read_text("src/pdf_generator.py")
    check("pdf_generator.py exists", bool(p_src))
    check("Replaced IPC with BNS 2023", "Indian Penal Code" not in p_src and "BNS" in p_src)
    check(
        "Removed hardcoded fake receipt strings",
        "UP-FID-2026-881942" not in p_src and "100% REJECTION-PROOF PASS" not in p_src,
        "Must populate dynamically from AuditResult/Family ID",
    )
    has_devanagari_in_pdf = bool(re.search(r"[\u0900-\u097F]", p_src))
    registers_ttf = "TTFont" in p_src or "registerFont" in p_src
    check(
        "No Devanagari passed to Latin-only Helvetica in PDF",
        (not has_devanagari_in_pdf) or registers_ttf,
        "Found Devanagari literals in pdf_generator.py without TTFont registration (causes black boxes)",
    )

    # 3. preprocessor.py
    pre_src = read_text("src/preprocessor.py")
    check(
        "Deskew (x, y) axis bug fixed",
        "[:, ::-1]" in pre_src or "cv2.findNonZero" in pre_src,
        "enhance_and_deskew_scan must not pass raw (row, col) to minAreaRect",
    )

    # 4. extractor.py
    import src.extractor as extractor_mod

    has_hw = hasattr(extractor_mod.DocumentExtractor, "extract_handwritten_form")
    check("Handwritten slip OCR method exists", has_hw, "DocumentExtractor.extract_handwritten_form")
    if not hasattr(extractor_mod.DocumentExtractor, "transcribe_vernacular_audio"):
        warn("Vernacular audio transcription missing", "Add transcribe_vernacular_audio() in src/extractor.py before Phase 2 voice panel")

    # 5. UP Family ID proactive module
    fam_file = ROOT / "src" / "family_id.py"
    rule_src = read_text("src/rule_engine.py")
    has_family_engine = fam_file.exists() or "proactive_family" in rule_src or "family_id" in rule_src
    check(
        "UP Family ID proactive household module exists",
        has_family_engine,
        "Expected src/family_id.py or proactive family lookup in src/rule_engine.py",
    )


def gate_3_demo_assets_visual_check() -> None:
    print("\n=== GATE 3: DEMO IMAGES & TOFU-GLYPH AUDIT ===")
    from PIL import Image
    import numpy as np

    gen_src = read_text("scripts/generate_demo_docs.py")
    check("Removed 'TEST TRAP DEMO' giveaway stamp", "TEST TRAP DEMO" not in gen_src)

    # Verify Devanagari font safety in generator script
    has_devanagari_gen = bool(re.search(r"[\u0900-\u097F]", gen_src))
    if has_devanagari_gen:
        font_candidates = [
            ROOT / "assets" / "fonts" / "NotoSansDevanagari-Regular.ttf",
            Path(r"C:\Windows\Fonts\Nirmala.ttf"),
            Path(r"C:\Windows\Fonts\NirmalaUI.ttf"),
            Path(r"C:\Windows\Fonts\mangal.ttf"),
            Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"),
        ]
        found_font = any(f.exists() for f in font_candidates) and (
            "Nirmala" in gen_src or "NotoSansDevanagari" in gen_src or "mangal" in gen_src.lower()
        )
        check(
            "Devanagari font verified for demo PNGs",
            found_font,
            "Generator writes Hindi text; must load an existing Devanagari TTF (Nirmala/Noto) or use ASCII-only",
        )
    else:
        check("Demo PNG generator is ASCII-clean (zero tofu risk)", True)

    assets = ROOT / "demo_assets"
    required_pngs = [
        "demo_id_card.png",
        "demo_income_cert_flawed.png",
        "demo_income_cert_fixed.png",
        "demo_income_cert_messy.png",
        "demo_handwritten_slip.png",
    ]
    for fname in required_pngs:
        p = assets / fname
        if not p.exists():
            check(f"Asset exists: {fname}", False, f"Missing {p}")
            continue
        img = Image.open(p).convert("RGB")
        w, h = img.size
        check(f"Asset valid: {fname}", w >= 500 and h >= 300, f"{w}x{h}, {p.stat().st_size // 1024} KB")

    # Check flawed cert doesn't use bright-red giveaway text/stamp
    flawed = assets / "demo_income_cert_flawed.png"
    if flawed.exists():
        arr = np.array(Image.open(flawed).convert("RGB"))
        bright_red = (arr[:, :, 0] > 200) & (arr[:, :, 1] < 60) & (arr[:, :, 2] < 60)
        red_pct = float(bright_red.mean() * 100.0)
        check(
            "Flawed income cert has no red giveaway highlights",
            red_pct < 0.15,
            f"bright red pixels = {red_pct:.3f}%",
        )


def gate_4_dynamic_pdf_verification() -> None:
    print("\n=== GATE 4: DYNAMIC PDF & RECEIPT VERIFICATION ===")
    from datetime import date
    from src.extractor import IdentityDocData, IncomeCertData
    from src.rule_engine import audit_citizen_application
    import src.pdf_generator as pdf_mod

    # Clean synthetic citizen NOT named Ramesh Kumar
    id_doc = IdentityDocData(
        full_name="Priya AutomatedTest",
        date_of_birth_iso="2005-05-12",
        gender="Female",
        state="Uttar Pradesh",
        district="Varanasi",
    )
    inc_doc = IncomeCertData(
        applicant_name="Priya AutomatedTest",
        annual_income_inr=140000,
        issue_date_iso="2026-07-01",
        issuing_state="Uttar Pradesh",
        issuing_authority="Tehsildar, Sadar Varanasi",
    )
    res_pass = audit_citizen_application(
        id_doc=id_doc,
        income_doc=inc_doc,
        user_category="OBC",
        residence_area="Rural",
        as_of_date=date(2026, 11, 19),
    )
    check("Clean synthetic citizen passes audit", res_pass.overall_status == "APPLICATION_READY", res_pass.overall_status)

    pool = {
        "audit_result": res_pass,
        "applicant_data": {
            "full_name": "Priya AutomatedTest",
            "date_of_birth_iso": "2005-05-12",
            "gender": "Female",
            "annual_income_inr": 140000,
            "issue_date_iso": "2026-07-01",
            "user_category": "OBC",
            "residence_area": "Rural",
            "state": "Uttar Pradesh",
            "district": "Varanasi",
            "issuing_authority": "Tehsildar, Sadar Varanasi",
            "family_id": "UP-FID-AUTO-999",
        },
        "scheme_info": {"scheme_name": "UP Post-Matric Scholarship (OBC)", "department": "Backward Classes Welfare"},
        "scheme_name": "UP Post-Matric Scholarship (OBC)",
        "family_id": "UP-FID-AUTO-999",
        "tracking_id": "UP-EDIST-AUTO-777",
    }

    try:
        receipt_bytes = call_with_matching_kwargs(pdf_mod.generate_edistrict_receipt_pdf, pool)
        check("Receipt PDF magic header valid", receipt_bytes.startswith(b"%PDF-"), f"{len(receipt_bytes)} bytes")
        stream_text = extract_pdf_text_streams(receipt_bytes)
        check("Receipt PDF contains dynamic citizen name", "Priya AutomatedTest" in stream_text)
        check("Receipt PDF does NOT hardcode Ramesh Kumar", "Ramesh Kumar" not in stream_text)
        check("Receipt PDF does NOT hardcode old Family ID", "UP-FID-2026-881942" not in stream_text)
    except Exception as exc:
        check("Receipt PDF generation succeeds on passing audit", False, repr(exc))

    # Verify receipt blocks failed audits
    bad_inc = IncomeCertData(
        applicant_name="Completely Different Name",
        annual_income_inr=140000,
        issue_date_iso="2020-01-01",
        issuing_state="Uttar Pradesh",
    )
    res_fail = audit_citizen_application(id_doc=id_doc, income_doc=bad_inc, user_category="OBC", as_of_date=date(2026, 11, 19))
    fail_pool = dict(pool, audit_result=res_fail)
    blocked = False
    try:
        call_with_matching_kwargs(pdf_mod.generate_edistrict_receipt_pdf, fail_pool)
    except Exception:
        blocked = True
    check("Receipt PDF refuses failed audit", blocked, "Must raise ValueError when overall_status != APPLICATION_READY")


def gate_5_live_api_smoke() -> None:
    print("\n=== GATE 5: LIVE GEMINI + BHASHINI/TTS SMOKE TEST ===")
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        check("GEMINI_API_KEY configured in .env", False, "Set GEMINI_API_KEY in .env to verify live OCR")
        return

    from src.extractor import DocumentExtractor
    from src.bhashini_client import BhashiniClient

    messy_path = ROOT / "demo_assets" / "demo_income_cert_messy.png"
    if messy_path.exists():
        try:
            ext = DocumentExtractor(api_key=api_key)
            inc = ext.extract_income_certificate(messy_path.read_bytes())
            check(
                "Live Gemini Vision OCR reads messy scan accurately",
                inc.annual_income_inr == 185000 and "ramesh" in inc.applicant_name.lower(),
                f"name='{inc.applicant_name}', income={inc.annual_income_inr}, date={inc.issue_date_iso}",
            )
        except Exception as exc:
            check("Live Gemini Vision OCR call", False, repr(exc))

    try:
        client = BhashiniClient(gemini_api_key=api_key)
        sample = "Name mismatch detected: Ramesh Kumar vs Ramesh K. Verma (71.4% match)."
        adv = client.process_vernacular_advisory(sample, target_lang="bho")
        txt = adv.get("translated_text", "")
        audio = adv.get("audio_bytes")
        mime = adv.get("audio_mime") or adv.get("mime_type") or "missing"
        preserves_numbers = "71.4" in txt or "७१.४" in txt
        check(
            "Bhojpuri translation preserves dynamic numbers (not canned)",
            bool(txt) and preserves_numbers,
            f"provider={adv.get('mt_provider')}, preview={txt[:60]!r}",
        )
        valid_audio = bool(audio) and len(audio) > 1500 and (
            audio[:4] == b"RIFF" or audio[:3] == b"ID3" or audio[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")
        )
        check(
            "Vernacular TTS returns real speech bytes + MIME type",
            valid_audio and mime in ("audio/wav", "audio/mpeg", "audio/mp3"),
            f"provider={adv.get('tts_provider')}, mime={mime}, bytes={len(audio) if audio else 0}",
        )
    except Exception as exc:
        check("Live Bhashini/TTS advisory call", False, repr(exc))


def main() -> int:
    gate_1_pytest()
    gate_2_anti_shortcut_audit()
    gate_3_demo_assets_visual_check()
    gate_4_dynamic_pdf_verification()
    gate_5_live_api_smoke()

    print("\n==========================================")
    if WARNINGS:
        print(f"WARNINGS ({len(WARNINGS)}):")
        for w in WARNINGS:
            print(f"  - {w}")
    if FAILURES:
        print(f"RESULT: BLOCKED ({len(FAILURES)} FAILED CHECKS)")
        print("Copy-paste the [FAIL] lines above to your coding agent before Phase 2.")
        return 1

    print("RESULT: ALL PHASE-1 GATES PASSED! Safe to git commit and start Phase 2.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())