"""Lightweight In-Memory Local OCR Scanner (Tesseract-OCR eng+hin).

Runs 100% in RAM on preprocessed PIL images with zero disk writes.
Gracefully reports available=False if the system tesseract binary is absent.
"""

from __future__ import annotations

import io
import os
import shutil
from typing import Any, Dict

from PIL import Image

try:
    import pytesseract
except ImportError:  # pragma: no cover - defensive fallback
    pytesseract = None  # type: ignore[assignment]


ENGINE_NAME = "Tesseract-OCR (eng+hin)"


def is_tesseract_available() -> bool:
    """Return True if pytesseract is importable and the tesseract binary is reachable."""
    if pytesseract is None:
        return False
    cmd = os.getenv("TESSERACT_CMD", "").strip()
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
        return os.path.exists(cmd) or shutil.which(cmd) is not None
    return shutil.which("tesseract") is not None


def extract_raw_text_local(image_bytes: bytes) -> Dict[str, Any]:
    """Extract raw OCR text 100% in-memory from image bytes using Tesseract (eng+hin).

    Never writes uploaded bytes to disk. Gracefully returns available=False when
    the system tesseract binary is not installed.
    """
    if not image_bytes:
        return {
            "raw_text": "",
            "char_count": 0,
            "engine": ENGINE_NAME,
            "available": is_tesseract_available(),
        }

    if not is_tesseract_available():
        return {
            "raw_text": "",
            "char_count": 0,
            "engine": ENGINE_NAME,
            "available": False,
        }

    try:
        pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception:
        return {
            "raw_text": "",
            "char_count": 0,
            "engine": ENGINE_NAME,
            "available": True,
        }

    raw_text = ""
    try:
        raw_text = pytesseract.image_to_string(
            pil_img, lang="eng+hin", config="--oem 3 --psm 6"
        )
    except Exception as exc:
        err_msg = str(exc).lower()
        if "not installed" in err_msg or "not found" in err_msg:
            return {
                "raw_text": "",
                "char_count": 0,
                "engine": ENGINE_NAME,
                "available": False,
            }
        # Fallback to English-only traineddata if hin traineddata is unavailable locally
        try:
            raw_text = pytesseract.image_to_string(
                pil_img, lang="eng", config="--oem 3 --psm 6"
            )
        except Exception:
            return {
                "raw_text": "",
                "char_count": 0,
                "engine": ENGINE_NAME,
                "available": False,
            }

    cleaned = (raw_text or "").strip()
    return {
        "raw_text": cleaned,
        "char_count": len(cleaned),
        "engine": ENGINE_NAME,
        "available": True,
    }
