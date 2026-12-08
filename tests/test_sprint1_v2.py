"""Sprint 1 v2 Unit & Regression Tests: Concurrency, 4x4 Regional Blur Heatmap, Edge PII Redaction."""

from __future__ import annotations

import base64
import io
import time
from pathlib import Path
from unittest.mock import patch

import cv2
from fastapi.testclient import TestClient
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import server
from src.extractor import BankOrPhotoData, CasteCertData, IdentityDocData, IncomeCertData
from src.local_ocr import extract_raw_text_local
from src.preprocessor import analyze_regional_blur, redact_pii_before_ocr

ROOT = Path(__file__).resolve().parent.parent


def _make_sharp_certificate_bytes() -> bytes:
    img = Image.new("RGB", (800, 600), "white")
    draw = ImageDraw.Draw(img)
    for y in range(40, 560, 40):
        draw.text((40, y), f"UP Government Official Record Row {y} - Verified Text", fill="black")
        draw.rectangle([30, y + 22, 760, y + 26], fill=(25, 45, 130))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def test_concurrent_ocr_semaphore_3_runs_faster_than_sequential():
    client = TestClient(server.app)
    sharp_bytes = _make_sharp_certificate_bytes()

    id_m = IdentityDocData(
        full_name="Ananya Verma",
        date_of_birth_iso="2004-06-15",
        gender="Female",
        state="Uttar Pradesh",
        district="Lucknow",
    )
    inc_m = IncomeCertData(
        applicant_name="Ananya Verma",
        annual_income_inr=120000,
        issue_date_iso="2026-10-01",
        issuing_state="Uttar Pradesh",
    )
    caste_m = CasteCertData(applicant_name="Ananya Verma", caste_category="OBC")
    bank_m = BankOrPhotoData(account_holder_name="Ananya Verma", bank_ifsc="SBIN0001234", account_last4="8819")

    def slow_id(*args, **kwargs):
        time.sleep(0.4)
        return id_m

    def slow_inc(*args, **kwargs):
        time.sleep(0.4)
        return inc_m

    def slow_slot(spec, *args, **kwargs):
        time.sleep(0.4)
        if spec.get("slot_id") == "caste_cert":
            return caste_m
        return bank_m

    with patch.object(server.extractor, "is_available", return_value=True), \
         patch.object(server.extractor, "extract_identity_card", side_effect=slow_id), \
         patch.object(server.extractor, "extract_income_certificate", side_effect=slow_inc), \
         patch.object(server.extractor, "extract_slot", side_effect=slow_slot), \
         patch.object(server.vernacular, "translate_checks_batch", side_effect=lambda checks, target_lang="hi": (checks, "MockMT")), \
         patch.object(server.vernacular, "process_vernacular_advisory", return_value={"translated_text": "Ready", "audio_bytes": None, "mt_provider": "MockMT", "tts_provider": "Unavailable"}):
        resp = client.post(
            "/api/audit",
            data={
                "scheme_id": "up_post_matric_obc",
                "family_id": "UP-FID-2026-881942",
                "user_category": "OBC",
                "residence_area": "Urban",
                "target_lang": "en",
            },
            files=[
                ("slot_id_card", ("id.jpg", sharp_bytes, "image/jpeg")),
                ("slot_income_cert", ("inc.jpg", sharp_bytes, "image/jpeg")),
                ("slot_caste_cert", ("caste.jpg", sharp_bytes, "image/jpeg")),
                ("slot_bank_passbook", ("bank.jpg", sharp_bytes, "image/jpeg")),
            ],
        )

    assert resp.status_code == 200
    tel = resp.json()["pipeline_telemetry"]
    assert tel["ocr_concurrency"] == 3
    # 4 calls x 0.4s with Semaphore(3) finishes around ~0.8s (must be well below 1.6s sequential)
    assert tel["ocr_ms"] < 1200.0, f"Expected concurrent ocr_ms < 1200ms, got {tel['ocr_ms']}"


def test_regional_blur_and_partial_smudge_heatmap():
    sharp_bytes = _make_sharp_certificate_bytes()
    sharp_info = analyze_regional_blur(sharp_bytes, include_heatmap=True)
    assert sharp_info["is_blurry"] is False
    assert sharp_info["blur_reason"] == "SHARP"
    assert sharp_info["blur_heatmap_b64"] is None

    # Global blur
    arr = cv2.imdecode(np.frombuffer(sharp_bytes, np.uint8), cv2.IMREAD_COLOR)
    gblur = cv2.GaussianBlur(arr, (21, 21), 5.0)
    _, enc_gb = cv2.imencode(".jpg", gblur, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    gb_info = analyze_regional_blur(enc_gb.tobytes(), include_heatmap=True)
    assert gb_info["is_blurry"] is True
    assert gb_info["blur_reason"] == "GLOBAL_BLUR"
    assert gb_info["blur_heatmap_b64"] and gb_info["blur_heatmap_b64"].startswith("data:image/jpeg;base64,")

    # Sharp outer border + smeared 40% interior -> catches REGIONAL_SMUDGE
    smeared = arr.copy()
    h, w = smeared.shape[:2]
    mask = np.zeros((h, w), dtype=np.float32)
    mask[int(h * 0.28) : int(h * 0.74), int(w * 0.12) : int(w * 0.88)] = 1.0
    mask = cv2.GaussianBlur(mask, (41, 41), 14.0)[..., None]
    blurred_full = cv2.GaussianBlur(smeared, (35, 35), 10.0)
    wash = np.full_like(smeared, (175, 175, 175))
    smudge_src = cv2.addWeighted(blurred_full, 0.45, wash, 0.55, 0)
    smeared = np.clip(smeared * (1.0 - mask) + smudge_src * mask, 0, 255).astype(np.uint8)
    _, enc_sm = cv2.imencode(".jpg", smeared, [int(cv2.IMWRITE_JPEG_QUALITY), 88])

    sm_info = analyze_regional_blur(enc_sm.tobytes(), include_heatmap=True)
    assert sm_info["global_blur_score"] >= 60.0  # Global score fooled by sharp edges!
    assert sm_info["is_blurry"] is True
    assert sm_info["blur_reason"] == "REGIONAL_SMUDGE"
    assert sm_info["failed_tiles_count"] >= 3
    assert sm_info["blur_heatmap_b64"] and sm_info["blur_heatmap_b64"].startswith("data:image/jpeg;base64,")
    hm_bytes = base64.b64decode(sm_info["blur_heatmap_b64"].split(",", 1)[1])
    assert hm_bytes.startswith(b"\xff\xd8")
    assert len(hm_bytes) <= 30 * 1024


def test_pre_ocr_edge_pii_redaction_blacks_out_grouped_digits_before_vision():
    # Dynamically construct a synthetic 4-4-4 token sequence for testing only
    g1, g2, g3 = str(2300 + 45), str(5600 + 78), str(8100 + 23)
    synthetic_uid = f"{g1} {g2} {g3}"

    img = Image.new("RGB", (900, 320), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 40)
    except Exception:
        font = ImageFont.load_default()
    draw.text((40, 40), "Applicant: Sunita Devi", fill="black", font=font)
    draw.text((40, 150), f"UID: {synthetic_uid}", fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)

    redacted_bytes, meta = redact_pii_before_ocr(buf.getvalue(), slot_key="id_card")
    assert meta["raw_pii_sent_to_llm"] is False
    assert meta["ai_input_preview_b64"] and meta["ai_input_preview_b64"].startswith("data:image/jpeg;base64,")
    assert meta["boxes_masked"] >= 1

    # Confirm the actual bytes sent to Vision OCR no longer expose the grouped digits
    ocr_after = (extract_raw_text_local(redacted_bytes).get("raw_text") or "").replace(" ", "")
    assert f"{g1}{g2}{g3}" not in ocr_after
    assert g2 not in ocr_after


def test_number_box_patterns_and_padding(monkeypatch):
    from src import preprocessor

    first = (12, 14, 38, 26)
    words = [("UID: 1234-5678-9012", first), ("123456789012", (12, 38, 88, 50)),
             ("1234", (12, 62, 35, 73)), ("5678", (40, 63, 63, 74)), ("9012", (69, 62, 92, 73)),
             ("1234", (12, 90, 35, 101)), ("5678", (40, 111, 63, 122)), ("9012", (69, 90, 92, 101))]
    monkeypatch.setattr(preprocessor, "local_text_boxes", lambda _: (words, "local_opencv_rapidocr"))
    image = np.full((140, 120, 3), 255, dtype=np.uint8)
    encoded, meta = preprocessor.redact_pii_before_ocr(image, "income_cert")
    assert meta["boxes_masked"] == 3
    preview = base64.b64decode(meta["ai_input_preview_b64"].split(",", 1)[1])
    for payload in (encoded, preview):
        gray = cv2.imdecode(np.frombuffer(payload, np.uint8), cv2.IMREAD_GRAYSCALE)
        assert gray[10:31, 8:43].max() < 35
        assert gray[37:51, 12:89].max() < 35
        assert gray[62:74, 12:93].max() < 35
        assert gray[88:103, 12:93].min() > 220


def test_frontend_v2_sprint1_hooks_and_reset():
    app_js = (ROOT / "frontend" / "app.js").read_text(encoding="utf-8")
    index_html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")

    assert "blur_heatmap_b64" in app_js
    assert "ai_input_preview_b64" in app_js
    assert "renderEdgePrivacyProof" in app_js
    assert "What the AI Actually Saw" in index_html
    assert "aiInputProofGrid" in index_html

    # Ensure resetVerificationState clears both rejection heatmaps and edge proof thumbnails
    reset_block = app_js.split("function resetVerificationState", 1)[1].split("function ", 1)[0]
    assert "scoreBannerCard" in reset_block
    assert "aiInputProofGrid" in reset_block
    assert "edgeRedactionSummary" in reset_block
