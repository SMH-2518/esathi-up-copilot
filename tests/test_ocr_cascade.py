"""Regression tests for multi-model Gemini -> Groq -> Tesseract OCR cascade, distinct error keys, Sathi isolation, and /health."""

from __future__ import annotations

import io
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from PIL import Image
import pytest

import server
from src.extractor import (
    GEMINI_VISION_MODELS,
    GROQ_VISION_MODELS,
    DocumentExtractor,
)


def _dummy_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (1400, 900), (245, 245, 245)).save(buf, format="PNG")
    return buf.getvalue()


def test_gemini_geo_block_short_circuits_immediately_to_llama4_scout():
    ext = DocumentExtractor(api_key="fake-gem", groq_api_key="fake-groq", primary_provider="gemini")
    ext.client = MagicMock()
    ext.client.models.generate_content.side_effect = RuntimeError("400 FAILED_PRECONDITION: User location is not supported.")

    groq_ok = SimpleNamespace(
        status_code=200,
        json=lambda: {
            "choices": [{
                "message": {
                    "content": json.dumps({
                        "full_name": "Sunita Devi",
                        "date_of_birth_iso": "1984-03-10",
                        "gender": "Female",
                        "state": "Uttar Pradesh",
                        "district": "Varanasi",
                        "extraction_confidence": 0.94,
                    })
                }
            }]
        },
    )

    with patch("src.extractor.is_tesseract_available", return_value=False), \
         patch("src.extractor.requests.post", return_value=groq_ok) as mock_post:
        res = ext.extract_identity_card(_dummy_png())

    assert res.full_name == "Sunita Devi"
    assert res._ocr_provider == "groq:meta-llama/llama-4-scout-17b-16e-instruct"
    # Fast-fail geo-block MUST NOT waste calls on remaining Gemini models
    assert ext.client.models.generate_content.call_count == 1
    assert mock_post.call_args.kwargs["json"]["model"] == "meta-llama/llama-4-scout-17b-16e-instruct"


def test_429_cascade_runs_zero_sleep_and_preserves_distinct_error_keys():
    ext = DocumentExtractor(api_key="fake-gem", groq_api_key="fake-groq", primary_provider="gemini")
    ext.client = MagicMock()
    ext.client.models.generate_content.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED")

    def _groq_429_by_model(url, json=None, headers=None, timeout=30.0):
        m = (json or {}).get("model", "")
        if "llama-4-scout" in m:
            return SimpleNamespace(status_code=429, text="Llama-4 Scout TPD quota exceeded", headers={})
        return SimpleNamespace(status_code=429, text="Qwen3.8 TPD quota exceeded", headers={})

    sample_ocr = {
        "raw_text": "Government of Uttar Pradesh\nName: Harihar Ram\nDOB: 12/05/1958\nGender: Male\nDistrict: Varanasi",
        "char_count": 96,
        "engine": "Tesseract-OCR (eng+hin)",
        "available": True,
    }

    with patch("src.extractor.is_tesseract_available", return_value=True), \
         patch("src.extractor.extract_raw_text_local", return_value=sample_ocr), \
         patch("src.extractor.requests.post", side_effect=_groq_429_by_model), \
         patch("src.extractor.time.sleep") as mock_sleep:
        res = ext.extract_identity_card(_dummy_png())

    assert res.full_name == "Harihar Ram"
    assert res._ocr_provider == "tesseract:local"
    assert ext.client.models.generate_content.call_count == len(GEMINI_VISION_MODELS)
    mock_sleep.assert_not_called()

    # When Tesseract also yields <25 chars, distinct per-model error keys must all survive
    with patch("src.extractor.is_tesseract_available", return_value=False), \
         patch("src.extractor.extract_raw_text_local", return_value={"raw_text": "", "char_count": 0, "engine": "Tesseract-OCR (eng+hin)", "available": False}), \
         patch("src.extractor.requests.post", side_effect=_groq_429_by_model), \
         patch("src.extractor.time.sleep") as mock_sleep2:
        with pytest.raises(RuntimeError) as exc_info:
            ext.extract_identity_card(_dummy_png())

    mock_sleep2.assert_not_called()
    err_str = str(exc_info.value)
    for required_key in ("gemini_3_5_flash_lite", "gemini_3_1_flash_lite", "groq_llama4_scout", "groq_qwen", "tesseract"):
        assert required_key in err_str
    assert "Llama-4 Scout TPD quota exceeded" in err_str
    assert "Qwen3.8 TPD quota exceeded" in err_str


def test_sathi_chat_uses_llama_3_1_8b_instant_never_vision_models():
    import src.vernacular_client as vc_mod

    client = TestClient(server.app)
    orig_gem = server.vernacular._gemini_client
    orig_groq = server.vernacular.groq_api_key
    vc_mod._GEMINI_CHAT_GEO_BLOCKED = False

    fake_gem = MagicMock()
    fake_gem.models.generate_content.side_effect = RuntimeError("400 FAILED_PRECONDITION: blocked")
    server.vernacular._gemini_client = fake_gem
    server.vernacular.groq_api_key = "fake-groq-key"

    called_models = []

    def _mock_chat_post(url, json=None, headers=None, timeout=25.0):
        m = (json or {}).get("model", "")
        called_models.append(m)
        return SimpleNamespace(
            status_code=200,
            text="ok",
            raise_for_status=lambda: None,
            json=lambda: {"choices": [{"message": {"content": "Track OBC scholarship PFMS status at https://scholarship.up.gov.in/ and https://pfms.nic.in/ (typically 2-4 months)."}}]},
        )

    try:
        with patch("src.vernacular_client.os.getenv", side_effect=lambda k, d="": "" if k == "OCR_PRIMARY_PROVIDER" else d), \
             patch("src.vernacular_client.requests.post", side_effect=_mock_chat_post), \
             patch.object(server.vernacular, "synthesize_speech", return_value=(None, "Unavailable", None)):
            resp = client.post(
                "/api/chat",
                json={"query": "how much time will it take for government to provide me money in obc scholarship", "scheme_id": "up_post_matric_obc", "target_lang": "en"},
            )
        assert resp.status_code == 200
        assert called_models == ["llama-3.1-8b-instant"]
        assert "qwen/qwen3.8-27b" not in called_models
        assert "meta-llama/llama-4-scout-17b-16e-instruct" not in called_models
    finally:
        server.vernacular._gemini_client = orig_gem
        server.vernacular.groq_api_key = orig_groq
        vc_mod._GEMINI_CHAT_GEO_BLOCKED = False


def test_health_endpoint_exposes_ocr_models_and_tesseract_status():
    client = TestClient(server.app)
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "ocr_primary_provider" in data
    assert data["gemini_models"] == list(GEMINI_VISION_MODELS)
    assert data["groq_vision_models"] == list(GROQ_VISION_MODELS)
    assert isinstance(data["tesseract_available"], bool)
