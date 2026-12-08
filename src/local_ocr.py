"""Lightweight In-Memory Local OCR Scanner (Tesseract-OCR eng+hin).

Runs 100% in RAM on preprocessed PIL images with zero disk writes.
Gracefully reports available=False if the system tesseract binary is absent.
"""

from __future__ import annotations

import math
import gc
import importlib.util
import io
import os
import shutil
import threading
from typing import Any, Dict, Optional

from PIL import Image

try:
    import pytesseract
except ImportError:  # pragma: no cover - defensive fallback
    pytesseract = None  # type: ignore[assignment]

RapidOCR = None  # Loaded lazily only when optional rapidocr wheel is present and needed


ENGINE_NAME = "Tesseract-OCR (eng+hin)"
RAPIDOCR_ENGINE_NAME = "RapidOCR (ONNX CPU)"
_RAPIDOCR_LOCK = threading.Lock()
_RAPIDOCR_INSTANCE: Any = None

WINDOWS_TESSERACT_CANDIDATES = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
)


def _resolve_tesseract_cmd() -> Optional[str]:
    """Locate tesseract binary via TESSERACT_CMD, PATH, or common Windows install dirs."""
    cmd = os.getenv("TESSERACT_CMD", "").strip()
    if cmd:
        if os.path.isfile(cmd) or shutil.which(cmd):
            return cmd
        return None
    in_path = shutil.which("tesseract")
    if in_path:
        return in_path
    for cand in WINDOWS_TESSERACT_CANDIDATES:
        if cand and os.path.isfile(cand):
            return cand
    return None


def is_tesseract_available() -> bool:
    """Return True if pytesseract is importable and the tesseract binary is reachable."""
    if pytesseract is None:
        return False
    resolved = _resolve_tesseract_cmd()
    if not resolved:
        return False
    pytesseract.pytesseract.tesseract_cmd = resolved
    return True


def is_rapidocr_available() -> bool:
    """Return True if optional RapidOCR wheel is installed (checked without importing heavy ONNX at startup)."""
    return importlib.util.find_spec("rapidocr") is not None or importlib.util.find_spec("rapidocr_onnxruntime") is not None


def is_local_ocr_available() -> bool:
    """Return True if either system Tesseract or in-memory RapidOCR is available."""
    return is_tesseract_available() or is_rapidocr_available()


def _get_rapidocr_engine() -> Any:
    """Lazy-initialize and cache one single-threaded RapidOCR engine for 512MB container safety."""
    global _RAPIDOCR_INSTANCE, RapidOCR
    if _RAPIDOCR_INSTANCE is None:
        with _RAPIDOCR_LOCK:
            if _RAPIDOCR_INSTANCE is None:
                if RapidOCR is None:
                    try:
                        from rapidocr import RapidOCR as _RapidOCRCls  # type: ignore[import-untyped]
                        RapidOCR = _RapidOCRCls
                    except ImportError:
                        if not importlib.util.find_spec("rapidocr_onnxruntime"):
                            return None
                        from rapidocr_onnxruntime import RapidOCR as BundledRapidOCR
                        _RAPIDOCR_INSTANCE = BundledRapidOCR()
                        return _RAPIDOCR_INSTANCE
                _RAPIDOCR_INSTANCE = RapidOCR(
                    params={
                        "Global.use_cls": False,
                        "Global.max_side_len": 1100,
                        "Global.log_level": "warning",
                        "EngineConfig.onnxruntime.intra_op_num_threads": 1,
                        "EngineConfig.onnxruntime.inter_op_num_threads": 1,
                        "EngineConfig.onnxruntime.enable_cpu_mem_arena": False,
                    }
                )
    return _RAPIDOCR_INSTANCE


def rapidocr_text_boxes(bgr_image):
    """Return detected text and bounds in the caller's image coordinates."""
    engine = _get_rapidocr_engine()
    if engine is None:
        raise RuntimeError("Local text redaction requires Tesseract or RapidOCR.")
    with _RAPIDOCR_LOCK:
        result = engine(bgr_image)
    if isinstance(result, tuple):
        rows = result[0] or []
        detections = ((row[0], row[1]) for row in rows)
    else:
        detections = zip(result.boxes, result.txts) if result.txts is not None else ()
    words = []
    for polygon, text in detections:
        xs, ys = zip(*polygon)
        words.append((str(text), (math.floor(min(xs)), math.floor(min(ys)),
                                  math.ceil(max(xs)), math.ceil(max(ys)))))
    return words


def local_text_boxes(bgr_image):
    """Read boxes from a local engine. Fail closed if neither engine can run."""
    if is_tesseract_available():
        try:
            data = pytesseract.image_to_data(
                bgr_image[:, :, ::-1], lang="eng", config="--oem 1 --psm 6",
                output_type=pytesseract.Output.DICT,
            )
            words = []
            for i, text in enumerate(data["text"]):
                if text.strip():
                    x, y = data["left"][i], data["top"][i]
                    words.append((text.strip(), (x, y, x + data["width"][i], y + data["height"][i])))
            return words, "local_opencv_tesseract"
        except (OSError, RuntimeError):
            pass
    return rapidocr_text_boxes(bgr_image), "local_opencv_rapidocr"


def _extract_via_rapidocr(image_bytes: bytes) -> Dict[str, Any]:
    """Run low-RAM in-memory ONNX CPU OCR (<=1050px cap for 512MB Render RSS safety)."""
    try:
        import numpy as np

        with Image.open(io.BytesIO(image_bytes)) as im:
            im_rgb = im.convert("RGB")
            if max(im_rgb.size) > 1050:
                im_rgb.thumbnail((1050, 1050), Image.Resampling.LANCZOS)
            arr = np.array(im_rgb)
        words = rapidocr_text_boxes(arr[:, :, ::-1].copy())
        cleaned = "\n".join(text.strip() for text, _ in words if text.strip())
        del arr
        gc.collect()
        return {
            "raw_text": cleaned,
            "char_count": len(cleaned),
            "engine": RAPIDOCR_ENGINE_NAME,
            "available": True,
        }
    except Exception:
        return {
            "raw_text": "",
            "char_count": 0,
            "engine": RAPIDOCR_ENGINE_NAME,
            "available": False,
        }


def extract_raw_text_local(image_bytes: bytes, *, sparse_layout: bool = False) -> Dict[str, Any]:
    """Extract raw OCR text 100% in-memory from image bytes (Tesseract eng+hin, fallback RapidOCR).

    Never writes uploaded bytes to disk. Gracefully reports available=False only when
    both system Tesseract and in-memory RapidOCR are unavailable.
    """
    if not image_bytes:
        return {
            "raw_text": "",
            "char_count": 0,
            "engine": ENGINE_NAME if is_tesseract_available() else RAPIDOCR_ENGINE_NAME,
            "available": is_local_ocr_available(),
        }

    if not is_tesseract_available():
        return _extract_via_rapidocr(image_bytes)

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
    # Give small lettering on a resized form enough pixels for Tesseract's line reader.
    scale = min(2.0, 1920 / max(pil_img.size)) if sparse_layout else min(1.5, 1440 / max(pil_img.size))
    if scale > 1:
        pil_img = pil_img.resize((round(pil_img.width * scale), round(pil_img.height * scale)), Image.Resampling.LANCZOS)
    # IDs have independent text blocks beside a portrait. Forms are rows of text.
    config = "--oem 3 --psm 11" if sparse_layout else "--oem 3 --psm 6"
    try:
        raw_text = pytesseract.image_to_string(
            pil_img, lang="eng+hin", config=config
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
                pil_img, lang="eng", config=config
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
