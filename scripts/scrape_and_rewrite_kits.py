#!/usr/bin/env python3
"""
Scrape remaining official .gov.in document templates (Khatauni, Form-5 Birth,
Form-6 Death, PAN), combine with Dummy Data.zip, and rewrite realistic
specimen document kits for 5 UP showcase families using OpenCV inpainting
+ PyMuPDF HarfBuzz Devanagari overlay + subtle scan blending.

Usage:
  python scripts/scrape_and_rewrite_kits.py --step scrape
  python scripts/scrape_and_rewrite_kits.py --step rewrite
  python scripts/scrape_and_rewrite_kits.py --step all
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import ssl
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import fitz  # PyMuPDF
import numpy as np
from PIL import Image

try:
    import pytesseract
except ImportError:
    pytesseract = None

try:
    import qrcode
except ImportError:
    qrcode = None


ROOT = Path(__file__).resolve().parent.parent
DUMMY_ZIP = ROOT / "Dummy Data.zip"
ALT_DUMMY_ZIP = ROOT / "demo_kits" / "Dummy Data.zip"
TEMPLATE_DIR = ROOT / "dummy_templates"
SCRAPED_RAW_DIR = TEMPLATE_DIR / "_scraped_raw"
GRID_DIR = ROOT / "verification_previews" / "template_grids"
DEMO_KITS_DIR = ROOT / "demo_kits"
ZONES_PATH = TEMPLATE_DIR / "zones.json"
FONT_CANDIDATES = [
    ROOT / "assets" / "fonts" / "NotoSansDevanagari-Regular.ttf",
    Path("/usr/share/fonts/truetype/lohit-devanagari/Lohit-Devanagari.ttf"),
    Path(r"C:\Windows\Fonts\Nirmala.ttf"),
]

# Configure Windows Tesseract binary path if available
if pytesseract is not None:
    for _tc in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
    ):
        if Path(_tc).exists():
            pytesseract.pytesseract.tesseract_cmd = _tc
            break

# Public .gov.in / .up.gov.in template sources (ordered with fallbacks)
WEB_TEMPLATE_SOURCES: Dict[str, List[str]] = {
    "khatauni": [
        "https://urise.up.gov.in/resources/profile_image/138_khatoni.pdf",
        "https://urise.up.gov.in/resources/profile_image/3758_khasra_khtauni.pdf",
        "https://urise.up.gov.in/resources/profile_image/3687_khasra_and_khatauni.pdf",
    ],
    "birth_cert_form5": [
        "https://tmc.gov.in/Non_Medical/frm_Files.ashx?appno=N/VAR/2022/020/62163&type=BN/VAR/2022/020/62163&download=1",
    ],
    "death_cert_form6": [
        "https://samarthpanchayat.gov.in/Handlers/GetFileDB.ashx?fp=gpresolutions&id=15050",
        "https://jharera.jharkhand.gov.in/FirstLevel/ViewDocument/191805",
    ],
    "pan_card": [
        "https://www.incometaxindia.gov.in/documents/d/guest/1-permanent-account-number-pan-pdf",
    ],
}

# Mapping filenames inside Dummy Data.zip -> canonical template keys
LOCAL_TEMPLATE_MAP: Dict[str, str] = {
    "Aadhar.jpeg": "identity_card",
    "Valid Income Certificate.jpeg": "income_cert_valid",
    "Invalid Income Certificate.jpeg": "income_cert_broken",
    "Caste Certificate.png": "caste_cert",
    "Mark Sheet.jpeg": "marksheet",
    "Receipt.jpeg": "fee_receipt",
    "SBI receipt.jpeg": "bank_passbook",
}

# 5 Showcase Families (matching data/family_registry.json)
FAMILIES: List[Dict[str, Any]] = [
    {
        "kit_dir": "01_ramesh_kumar_obc_scholarship",
        "family_id": "UP-FID-2026-881942",
        "docs": [
            ("01_identity_card.jpg", "identity_card"),
            ("02_income_cert_BROKEN.jpg", "income_cert_broken"),
            ("02_income_cert_VALID.jpg", "income_cert_valid"),
            ("03_caste_cert_obc.jpg", "caste_cert"),
            ("04_marksheet_btech.jpg", "marksheet"),
            ("05_fee_receipt_bonafide.jpg", "fee_receipt"),
            ("06_bank_passbook.jpg", "bank_passbook"),
        ],
        "fields": {
            "full_name": "Ramesh Kumar",
            "father_name": "Ram Prasad",
            "mother_name": "Savitri Devi",
            "dob": "14/05/2004",
            "gender": "Male / पुरुष",
            "district": "Lucknow",
            "tehsil": "Sadar",
            "village_or_ward": "Alambagh (Urban)",
            "state": "Uttar Pradesh",
            "annual_income": "₹1,85,000/-",
            "annual_income_broken": "₹2,45,000/-",
            "issue_date": "06/11/2026",
            "issue_date_broken": "10/01/2021",
            "broken_name": "Ramesh Kr",
            "caste_category": "OBC (Kurmi)",
            "course_name": "B.Tech 2nd Year (Passed)",
            "fee_amount": "₹65,000/-",
            "bank_name": "State Bank of India, Lucknow",
            "account_ref": "ACCT-SPECIMEN-8819",
            "ifsc_code": "SBIN0001234",
            "id_placeholder": "[Aadhaar Redacted]",
        },
    },
    {
        "kit_dir": "02_sunita_devi_widow_pension",
        "family_id": "UP-FID-2026-410285",
        "docs": [
            ("01_identity_card.jpg", "identity_card"),
            ("02_income_cert.jpg", "income_cert_valid"),
            ("03_husband_death_cert.jpg", "death_cert_form6"),
            ("04_bank_passbook.jpg", "bank_passbook"),
        ],
        "fields": {
            "full_name": "Sunita Devi",
            "father_name": "Late Mohan Ram (Husband)",
            "deceased_name": "Mohan Ram",
            "spouse_name": "Sunita Devi",
            "date_of_death": "15/08/2025",
            "dob": "10/03/1984",
            "gender": "Female / महिला",
            "district": "Varanasi",
            "tehsil": "Pindra",
            "village_or_ward": "Phulpur (Rural)",
            "state": "Uttar Pradesh",
            "annual_income": "₹44,000/-",
            "issue_date": "11/11/2026",
            "bank_name": "Bank of Baroda, Varanasi",
            "account_ref": "ACCT-SPECIMEN-4102",
            "ifsc_code": "BARB0VARANA",
            "id_placeholder": "[Aadhaar Redacted]",
        },
    },
    {
        "kit_dir": "03_mahendra_yadav_pm_kisan",
        "family_id": "UP-FID-2026-614720",
        "docs": [
            ("01_identity_card.jpg", "identity_card"),
            ("02_khatauni_land_record.jpg", "khatauni"),
            ("03_bank_passbook.jpg", "bank_passbook"),
        ],
        "fields": {
            "full_name": "Mahendra Singh Yadav",
            "father_name": "Ram Singh Yadav",
            "dob": "22/07/1979",
            "gender": "Male / पुरुष",
            "district": "Jhansi",
            "tehsil": "Moth",
            "village_or_ward": "Rampura (Rural)",
            "state": "Uttar Pradesh",
            "khata_number": "00142",
            "khasra_number": "418",
            "land_area": "1.4500 हेक्टेयर (1.45 Ha)",
            "fasli_year": "1433",
            "bank_name": "Punjab National Bank, Moth Jhansi",
            "account_ref": "ACCT-SPECIMEN-6147",
            "ifsc_code": "PUNB0061400",
            "id_placeholder": "[Aadhaar Redacted]",
        },
    },
    {
        "kit_dir": "04_shanaya_pandey_mksy",
        "family_id": "UP-FID-2026-309184",
        "docs": [
            ("01_identity_card.jpg", "identity_card"),
            ("02_income_cert.jpg", "income_cert_valid"),
            ("03_birth_cert_form5.jpg", "birth_cert_form5"),
            ("04_bank_passbook.jpg", "bank_passbook"),
        ],
        "fields": {
            "full_name": "Shanaya Pandey",
            "father_name": "Arvind Pandey",
            "mother_name": "Pooja Pandey",
            "dob": "15/06/2025",
            "gender": "Female / महिला",
            "district": "Ayodhya",
            "tehsil": "Sohawal",
            "village_or_ward": "Rudauli (Rural)",
            "state": "Uttar Pradesh",
            "annual_income": "₹2,80,000/-",
            "issue_date": "16/11/2026",
            "bank_name": "State Bank of India, Ayodhya",
            "account_ref": "ACCT-SPECIMEN-3091",
            "ifsc_code": "SBIN0003091",
            "id_placeholder": "[Aadhaar Redacted]",
        },
    },
    {
        "kit_dir": "05_manish_saini_cm_yuva",
        "family_id": "UP-FID-2026-771532",
        "docs": [
            ("01_identity_card.jpg", "identity_card"),
            ("02_pan_card.jpg", "pan_card"),
            ("03_class12_marksheet.jpg", "marksheet"),
            ("04_bank_passbook.jpg", "bank_passbook"),
        ],
        "fields": {
            "full_name": "Manish Saini",
            "father_name": "Suresh Saini",
            "dob": "18/02/2000",
            "gender": "Male / पुरुष",
            "district": "Meerut",
            "tehsil": "Meerut Sadar",
            "village_or_ward": "Shastri Nagar (Urban)",
            "state": "Uttar Pradesh",
            "pan_number": "SPECIMEN01P",
            "course_name": "Class 12 + Mobile Repair ITI (Passed)",
            "bank_name": "Canara Bank, Meerut",
            "account_ref": "ACCT-SPECIMEN-7715",
            "ifsc_code": "CNRB0007715",
            "id_placeholder": "[Aadhaar Redacted]",
        },
    },
]

# Anchor keywords used during first-run OCR zone auto-discovery
LABEL_ANCHORS: Dict[str, List[Tuple[str, List[str], float]]] = {
    "identity_card": [
        ("full_name", ["name", "नाम"], 0.35),
        ("dob", ["dob", "birth", "जन्म"], 0.32),
        ("gender", ["male", "female", "gender", "पुरुष", "महिला"], 0.28),
    ],
    "income_cert_valid": [
        ("full_name", ["name", "नाम", "प्रार्थी"], 0.40),
        ("father_name", ["father", "husband", "पिता", "पति"], 0.40),
        ("district", ["district", "जनपद"], 0.30),
        ("annual_income", ["income", "आय", "वार्षिक", "rs", "inr"], 0.35),
        ("issue_date", ["date", "दिनांक", "जारी"], 0.25),
    ],
    "income_cert_broken": [
        ("broken_name", ["name", "नाम", "प्रार्थी"], 0.40),
        ("annual_income_broken", ["income", "आय", "वार्षिक"], 0.35),
        ("issue_date_broken", ["date", "दिनांक", "जारी"], 0.25),
    ],
    "caste_cert": [
        ("full_name", ["name", "नाम"], 0.40),
        ("father_name", ["father", "पिता"], 0.40),
        ("district", ["district", "जनपद"], 0.30),
        ("caste_category", ["caste", "जाति", "obc", "sc", "st"], 0.35),
    ],
    "marksheet": [
        ("full_name", ["name", "student", "candidate"], 0.42),
        ("father_name", ["father"], 0.42),
        ("course_name", ["course", "class", "branch", "exam"], 0.40),
    ],
    "fee_receipt": [
        ("full_name", ["name", "student", "received"], 0.42),
        ("fee_amount", ["total", "amount", "fee", "rs"], 0.30),
    ],
    "bank_passbook": [
        ("full_name", ["name", "holder", "customer", "a/c"], 0.42),
        ("account_ref", ["account", "a/c", "no"], 0.35),
        ("ifsc_code", ["ifsc"], 0.30),
    ],
    "khatauni": [
        ("district", ["जनपद", "district"], 0.20),
        ("tehsil", ["तहसील", "tehsil"], 0.20),
        ("village_or_ward", ["ग्राम", "village"], 0.25),
        ("full_name", ["खातेदार", "नाम"], 0.30),
        ("khasra_number", ["खसरा", "गाटा"], 0.15),
        ("land_area", ["क्षेत्रफल", "हेक्टेयर"], 0.18),
    ],
    "birth_cert_form5": [
        ("full_name", ["name", "child", "नाम"], 0.38),
        ("gender", ["sex", "gender", "लिंग"], 0.25),
        ("dob", ["date of birth", "birth", "जन्म"], 0.30),
        ("mother_name", ["mother", "माता"], 0.38),
        ("father_name", ["father", "पिता"], 0.38),
        ("district", ["district", "जनपद", "place"], 0.32),
    ],
    "death_cert_form6": [
        ("deceased_name", ["deceased", "name", "मृतक"], 0.38),
        ("date_of_death", ["death", "मृत्यु", "date"], 0.30),
        ("spouse_name", ["husband", "wife", "spouse", "पति", "पत्नी"], 0.38),
        ("district", ["district", "जनपद", "place"], 0.32),
    ],
    "pan_card": [
        ("full_name", ["name"], 0.42),
        ("father_name", ["father"], 0.42),
        ("dob", ["birth", "dob"], 0.30),
        ("pan_number", ["permanent", "account", "pan"], 0.35),
    ],
}


def find_font() -> Optional[Path]:
    for cand in FONT_CANDIDATES:
        if cand.exists():
            return cand
    return None


def unzip_friend_templates() -> Dict[str, Path]:
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
    found: Dict[str, Path] = {}
    zip_path = DUMMY_ZIP if DUMMY_ZIP.exists() else (ALT_DUMMY_ZIP if ALT_DUMMY_ZIP.exists() else None)
    if zip_path is not None:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.namelist():
                base = os.path.basename(member)
                if base in LOCAL_TEMPLATE_MAP:
                    out_path = TEMPLATE_DIR / base
                    if not out_path.exists():
                        out_path.write_bytes(zf.read(member))
                    found[LOCAL_TEMPLATE_MAP[base]] = out_path
    for fname, key in LOCAL_TEMPLATE_MAP.items():
        p = TEMPLATE_DIR / fname
        if p.exists():
            found[key] = p
    return found


def fetch_url_bytes(url: str, timeout: int = 25) -> bytes:
    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
            ),
            "Accept": "application/pdf,image/*,*/*;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            return resp.read()
    except ssl.SSLError:
        insecure_ctx = ssl._create_unverified_context()
        with urllib.request.urlopen(req, timeout=timeout, context=insecure_ctx) as resp:
            return resp.read()


def rasterize_pdf_first_page(pdf_bytes: bytes, out_png: Path, dpi: int = 200) -> Path:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page = doc[0]
    pix = page.get_pixmap(dpi=dpi, alpha=False)
    pix.save(str(out_png))
    doc.close()
    return out_png


def scrape_remaining_templates() -> Dict[str, Path]:
    SCRAPED_RAW_DIR.mkdir(parents=True, exist_ok=True)
    results: Dict[str, Path] = {}
    for key, urls in WEB_TEMPLATE_SOURCES.items():
        out_png = TEMPLATE_DIR / f"scraped_{key}.png"
        if out_png.exists():
            print(f"[SKIP] {key}: already cached at {out_png.name}")
            results[key] = out_png
            continue
        downloaded = False
        for url in urls:
            try:
                print(f"[FETCH] {key} <- {url}")
                raw = fetch_url_bytes(url)
                if raw[:4] == b"%PDF":
                    raw_pdf = SCRAPED_RAW_DIR / f"{key}.pdf"
                    raw_pdf.write_bytes(raw)
                    rasterize_pdf_first_page(raw, out_png, dpi=200)
                    print(f"  [OK] Rasterized Page 1 -> {out_png.name}")
                    results[key] = out_png
                    downloaded = True
                    break
                else:
                    img = Image.open(io.BytesIO(raw)).convert("RGB")
                    img.save(out_png)
                    print(f"  [OK] Saved image -> {out_png.name}")
                    results[key] = out_png
                    downloaded = True
                    break
            except Exception as exc:
                print(f"  [WARN] SCRAPE_FALLBACK_NEEDED ({key} @ {url}): {type(exc).__name__}: {exc}")
        if not downloaded:
            print(f"[SCRAPE_FALLBACK_NEEDED] Could not fetch {key}; drop any clean scan as {out_png}")
    return results


def draw_calibration_grid(img_path: Path, out_grid_path: Path) -> None:
    img = cv2.imread(str(img_path))
    if img is None:
        return
    h, w = img.shape[:2]
    step = max(80, min(w, h) // 10)
    for x in range(0, w, step):
        cv2.line(img, (x, 0), (x, h), (0, 0, 220), 1)
        cv2.putText(img, str(x), (x + 4, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 220), 1)
    for y in range(0, h, step):
        cv2.line(img, (0, y), (w, y), (0, 0, 220), 1)
        cv2.putText(img, str(y), (6, y + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 220), 1)
    out_grid_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_grid_path), img)


def discover_zones_for_template(template_key: str, img_path: Path) -> Dict[str, Any]:
    img = cv2.imread(str(img_path))
    if img is None:
        return {"boxes": {}, "redact_boxes": [], "qr_box": None}
    h, w = img.shape[:2]
    boxes: Dict[str, List[int]] = {}
    redact_boxes: List[List[int]] = []
    qr_box: Optional[List[int]] = None

    qr_detector = cv2.QRCodeDetector()
    ok, pts = qr_detector.detect(img)
    if ok and pts is not None and len(pts) > 0:
        pts_flat = pts.reshape(-1, 2)
        x0, y0 = int(pts_flat[:, 0].min()), int(pts_flat[:, 1].min())
        x1, y1 = int(pts_flat[:, 0].max()), int(pts_flat[:, 1].max())
        pad = 6
        qr_box = [max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad)]

    words: List[Dict[str, Any]] = []
    if pytesseract is not None:
        try:
            data = pytesseract.image_to_data(
                cv2.cvtColor(img, cv2.COLOR_BGR2RGB),
                output_type=pytesseract.Output.DICT,
            )
            n = len(data["text"])
            for i in range(n):
                txt = (data["text"][i] or "").strip()
                if not txt:
                    continue
                words.append(
                    {
                        "text": txt,
                        "x": int(data["left"][i]),
                        "y": int(data["top"][i]),
                        "w": int(data["width"][i]),
                        "h": int(data["height"][i]),
                    }
                )
        except Exception as exc:
            print(f"  [WARN] OCR scan skipped on {img_path.name}: {exc}")

    digit_words = [wd for wd in words if re.fullmatch(r"\d{4,12}", wd["text"])]
    if template_key == "identity_card":
        digit_words.sort(key=lambda d: (d["y"] // 25, d["x"]))
        for i in range(len(digit_words)):
            row = [
                d for d in digit_words
                if abs(d["y"] - digit_words[i]["y"]) < 25 and len(d["text"]) == 4
            ]
            if len(row) >= 3:
                x0 = min(d["x"] for d in row) - 10
                y0 = min(d["y"] for d in row) - 8
                x1 = max(d["x"] + d["w"] for d in row) + 10
                y1 = max(d["y"] + d["h"] for d in row) + 8
                boxes["id_placeholder"] = [max(0, x0), max(0, y0), min(w, x1), min(h, y1)]
                break
        if "id_placeholder" not in boxes:
            boxes["id_placeholder"] = [int(w * 0.22), int(h * 0.72), int(w * 0.78), int(h * 0.86)]

    for field_key, keywords, width_frac in LABEL_ANCHORS.get(template_key, []):
        matched = None
        for wd in words:
            low = wd["text"].lower()
            if any(k in low for k in keywords):
                matched = wd
                break
        if matched:
            vx0 = min(w - 40, matched["x"] + matched["w"] + int(w * 0.02))
            vy0 = max(0, matched["y"] - 4)
            vx1 = min(w - 12, vx0 + int(w * width_frac))
            vy1 = min(h - 8, matched["y"] + max(matched["h"] + 8, int(h * 0.032)))
            boxes[field_key] = [vx0, vy0, vx1, vy1]

    return {
        "image_file": img_path.name,
        "width": w,
        "height": h,
        "qr_box": qr_box,
        "redact_boxes": redact_boxes,
        "boxes": boxes,
    }


def inpaint_region(img: np.ndarray, box: List[int]) -> np.ndarray:
    x0, y0, x1, y1 = box
    h, w = img.shape[:2]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    if x1 <= x0 or y1 <= y0:
        return img
    mask = np.zeros((h, w), dtype=np.uint8)
    mask[y0:y1, x0:x1] = 255
    return cv2.inpaint(img, mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)


def stamp_text_harfbuzz(
    img_bgr: np.ndarray,
    box: List[int],
    text: str,
    font_path: Optional[Path],
    color_hex: str = "#1F2328",
    bold: bool = False,
) -> np.ndarray:
    x0, y0, x1, y1 = box
    bw, bh = max(20, x1 - x0), max(14, y1 - y0)

    doc = fitz.open()
    page = doc.new_page(width=bw, height=bh)
    archive = None
    font_css = "sans-serif"
    if font_path and font_path.exists():
        archive = fitz.Archive(str(font_path.parent))
        font_css = "'SpecDeva', sans-serif"
        face_css = f"@font-face {{ font-family: 'SpecDeva'; src: url('{font_path.name}'); }}"
    else:
        face_css = ""

    font_size = max(9, min(28, int(bh * 0.62)))
    weight = "700" if bold else "500"
    css = (
        f"{face_css} "
        f"body {{ margin:0; padding:1px 3px; font-family:{font_css}; "
        f"font-size:{font_size}px; font-weight:{weight}; color:{color_hex}; line-height:1.15; }}"
    )
    safe_text = (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    page.insert_htmlbox(fitz.Rect(0, 0, bw, bh), f"<body>{safe_text}</body>", css=css, archive=archive)
    pix = page.get_pixmap(alpha=True)
    doc.close()

    patch = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 4)
    patch = cv2.resize(patch, (bw, bh), interpolation=cv2.INTER_AREA)

    alpha = patch[:, :, 3:4].astype(np.float32) / 255.0
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.45)[..., None]
    rgb = patch[:, :, :3][:, :, ::-1].astype(np.float32)

    roi = img_bgr[y0:y1, x0:x1].astype(np.float32)
    blended = roi * (1.0 - alpha) + rgb * alpha
    img_bgr[y0:y1, x0:x1] = np.clip(blended, 0, 255).astype(np.uint8)
    return img_bgr


def stamp_demo_qr(img_bgr: np.ndarray, qr_box: List[int], payload: str) -> np.ndarray:
    if qrcode is None:
        return inpaint_region(img_bgr, qr_box)
    x0, y0, x1, y1 = qr_box
    bw, bh = max(24, x1 - x0), max(24, y1 - y0)
    qr = qrcode.QRCode(border=1)
    qr.add_data(payload)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    qr_arr = np.array(qr_img)[:, :, ::-1]
    qr_resized = cv2.resize(qr_arr, (bw, bh), interpolation=cv2.INTER_NEAREST)
    img_bgr[y0:y1, x0:x1] = qr_resized
    return img_bgr


def stamp_corner_specimen_tag(img_bgr: np.ndarray) -> np.ndarray:
    h, w = img_bgr.shape[:2]
    tag = "DEMO SPECIMEN"
    font_scale = max(0.45, min(0.85, w / 1600.0))
    (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 2)
    x1 = w - 16
    y0 = 14
    x0 = max(10, x1 - tw - 18)
    y1 = y0 + th + 14
    overlay = img_bgr.copy()
    cv2.rectangle(overlay, (x0, y0), (x1, y1), (35, 35, 185), -1)
    cv2.addWeighted(overlay, 0.78, img_bgr, 0.22, 0, img_bgr)
    cv2.putText(
        img_bgr, tag, (x0 + 9, y1 - 7),
        cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), 1, cv2.LINE_AA
    )
    return img_bgr


def build_or_load_zones(templates: Dict[str, Path], refresh: bool = False) -> Dict[str, Any]:
    zones: Dict[str, Any] = {}
    if ZONES_PATH.exists() and not refresh:
        zones = json.loads(ZONES_PATH.read_text(encoding="utf-8"))
    changed = False
    for key, path in templates.items():
        if key not in zones or refresh:
            print(f"[CALIBRATE] Discovering field zones for {key} ({path.name})...")
            zones[key] = discover_zones_for_template(key, path)
            draw_calibration_grid(path, GRID_DIR / f"grid_{key}.png")
            changed = True
    if changed:
        ZONES_PATH.write_text(json.dumps(zones, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[SAVED] Editable pixel zones -> {ZONES_PATH}")
        print(f"[SAVED] Calibration grids -> {GRID_DIR}")
    return zones


def rewrite_family_kits(templates: Dict[str, Path], zones: Dict[str, Any]) -> None:
    font_path = find_font()
    for fam in FAMILIES:
        out_dir = DEMO_KITS_DIR / fam["kit_dir"]
        out_dir.mkdir(parents=True, exist_ok=True)
        print(f"\n=== Generating Kit: {fam['kit_dir']} ({fam['family_id']}) ===")
        for out_filename, tpl_key in fam["docs"]:
            tpl_path = templates.get(tpl_key)
            if not tpl_path or not tpl_path.exists():
                print(f"  [SKIP] {out_filename} (missing base template '{tpl_key}')")
                continue
            img = cv2.imread(str(tpl_path))
            if img is None:
                print(f"  [ERR] Could not read {tpl_path}")
                continue
            z = zones.get(tpl_key, {})

            for rbox in z.get("redact_boxes", []):
                img = inpaint_region(img, rbox)

            if z.get("qr_box"):
                img = stamp_demo_qr(
                    img, z["qr_box"], f"SPECIMEN-DEMO-ONLY|{fam['family_id']}|{tpl_key}"
                )

            for field_key, box in z.get("boxes", {}).items():
                val = fam["fields"].get(field_key)
                if not val:
                    continue
                img = inpaint_region(img, box)
                is_bold = field_key in ("full_name", "id_placeholder", "pan_number", "annual_income")
                img = stamp_text_harfbuzz(img, box, str(val), font_path, bold=is_bold)

            img = stamp_corner_specimen_tag(img)

            out_file = out_dir / out_filename
            cv2.imwrite(str(out_file), img, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
            print(f"  [OK] {out_file.relative_to(ROOT)} ({len(z.get('boxes', {}))} fields overwritten)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Scrape missing templates & rewrite 5 family kits.")
    parser.add_argument("--step", choices=["scrape", "rewrite", "all"], default="all")
    parser.add_argument("--refresh-zones", action="store_true", help="Re-run OCR zone auto-discovery.")
    args = parser.parse_args()

    templates = unzip_friend_templates()
    if args.step in ("scrape", "all"):
        scraped = scrape_remaining_templates()
        templates.update(scraped)
    else:
        for key in WEB_TEMPLATE_SOURCES:
            p = TEMPLATE_DIR / f"scraped_{key}.png"
            if p.exists():
                templates[key] = p

    zones = build_or_load_zones(templates, refresh=args.refresh_zones)
    if args.step in ("rewrite", "all"):
        rewrite_family_kits(templates, zones)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
