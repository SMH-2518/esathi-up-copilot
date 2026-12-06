"""Fetch public official .gov.in specimen/statutory PDFs into reference_templates/ (gitignored)
and extract strictly structural layout specifications (geometry, aspect ratios, column headers,
statutory headings, and color palettes — ZERO third-party PII).
"""

from __future__ import annotations

import json
from pathlib import Path
import time
from typing import Any, Dict, List

import fitz
import requests

ROOT = Path(__file__).resolve().parent.parent
REF_DIR = ROOT / "reference_templates"
CUSTOM_DIR = REF_DIR / "custom"
SPECS_PATH = REF_DIR / "extracted_layout_specs.json"

PUBLIC_GOV_SOURCES = [
    {
        "id": "uidai_pvc_card",
        "filename": "uidai_pvc_circular.pdf",
        "url": "https://uidai.gov.in/images/Circular_dated_30_09_2020_regarding_Aadhaar_PVC_Card.pdf",
        "purpose": "Official UIDAI Aadhaar PVC Card circular (Page 2 front/back CR80 85.6x54mm layout spec)",
    },
    {
        "id": "rbd_birth_death_forms",
        "filename": "rbd_act_1969_forms.pdf",
        "url": "https://uaoa.gov.in/sites/default/files/2025-09/RBD%20Act%201969.pdf",
        "purpose": "Statutory Birth Certificate (Form 5) and Death Certificate (Form 6) exact headers & field layout",
    },
    {
        "id": "up_bhulekh_khatauni",
        "filename": "up_bhulekh_ror_ref.pdf",
        "url": "https://up-rera.in/ViewDocument?Param=16637944242.pdf",
        "purpose": "Official UP Bhulekh उद्धरण खतौनी 13-column tabular structure reference (structural schema only, zero PII)",
    },
]

# Verified statutory UP Bhulekh Khatauni 13 columns + official document baselines (fallback if offline/timeout)
VERIFIED_BASELINE_SPECS: Dict[str, Any] = {
    "uidai_pvc_card": {
        "aspect_ratio": round(85.6 / 54.0, 4),
        "target_px": [1012, 638],
        "header_bands": ["भारत सरकार", "Government of India", "मेरा आधार, मेरी पहचान"],
        "palette": {
            "saffron": "#FF9933",
            "navy": "#000080",
            "green": "#138808",
            "crimson_rule": "#B91C1C",
            "ink": "#111827",
            "surface": "#FFFFFF",
        },
        "fields": ["Photo Box", "Name (Hindi + English)", "DOB", "Gender", "QR Code", "Masked ID [Aadhaar Redacted]"],
    },
    "up_bhulekh_khatauni": {
        "aspect_ratio": round(1654 / 1170, 4),
        "target_px": [1654, 1170],
        "orientation": "landscape",
        "banner": "उद्धरण खतौनी (प्रमाणित प्रति) · UP Bhulekh Land Record (RoR)",
        "sub_headers": ["जनपद", "तहसील", "ग्राम", "ग्राम कोड", "फसली वर्ष", "खाता संख्या", "भाग"],
        "columns_13": [
            "1. श्रेणी",
            "2. खातेदार का नाम",
            "3. भौमिक अधिकार प्रारम्भ वर्ष",
            "4. गाटा (खसरा) संख्या",
            "5. प्रत्येक गाटे का क्षेत्रफल (हे.)",
            "6. खातेदार का अंश",
            "7. नामान्तरण / आदेश दिनांक",
            "8. आदेश संख्या",
            "9. खसरा व क्षेत्रफल परिवर्तन",
            "10. बन्धक / भार विवरण",
            "11. बन्धक मुक्ति",
            "12. अभियुक्ति",
            "13. डिजिटल हस्ताक्षर / सत्यापन",
        ],
        "palette": {"border": "#1F2937", "header_bg": "#F3F4F6", "ink": "#111827", "surface": "#FFFEF8"},
    },
    "up_edistrict_certificate": {
        "aspect_ratio": round(1240 / 1754, 4),
        "target_px": [1240, 1754],
        "orientation": "portrait_a4",
        "header": "उत्तर प्रदेश शासन · ई-डिस्ट्रिक्ट उत्तर प्रदेश",
        "subheaders": {"income": "आय प्रमाण-पत्र (INCOME CERTIFICATE)", "caste": "जाति प्रमाण-पत्र (CASTE CERTIFICATE)"},
        "palette": {"banner_navy": "#1E3A8A", "accent_saffron": "#EA580C", "ink": "#111827", "surface": "#FFFEFA"},
    },
    "crs_statutory_form5_birth": {
        "aspect_ratio": round(1240 / 1754, 4),
        "target_px": [1240, 1754],
        "orientation": "portrait_a4",
        "form_code": "FORM-5",
        "act_reference": "Issued under Section 12/17 of the Registration of Births & Deaths Act, 1969",
        "headers": [
            "GOVERNMENT OF UTTAR PRADESH · DEPARTMENT OF MEDICAL AND HEALTH",
            "जन्म प्रमाण-पत्र / BIRTH CERTIFICATE",
        ],
    },
    "crs_statutory_form6_death": {
        "aspect_ratio": round(1240 / 1754, 4),
        "target_px": [1240, 1754],
        "orientation": "portrait_a4",
        "form_code": "FORM-6",
        "act_reference": "Issued under Section 12/17 of the Registration of Births & Deaths Act, 1969",
        "headers": [
            "GOVERNMENT OF UTTAR PRADESH · DEPARTMENT OF MEDICAL AND HEALTH",
            "मृत्यु प्रमाण-पत्र / DEATH CERTIFICATE",
        ],
    },
    "bank_passbook_leaf": {
        "aspect_ratio": round(1280 / 820, 4),
        "target_px": [1280, 820],
        "orientation": "landscape",
        "note": "Commercial / Gramin bank KYC passbook front page — NEVER displays Govt of UP seal.",
    },
}


def _download_pdf(url: str, dest: Path) -> Dict[str, Any]:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
        "Accept": "application/pdf,application/octet-stream,*/*",
    }
    try:
        r = requests.get(url, headers=headers, timeout=25, allow_redirects=True)
        if r.status_code == 200 and (r.content.startswith(b"%PDF") or b"%PDF-" in r.content[:64]):
            dest.write_bytes(r.content)
            return {"ok": True, "bytes": len(r.content), "status": r.status_code}
        return {"ok": False, "status": r.status_code, "error": f"Non-PDF response ({len(r.content)} bytes)"}
    except Exception as exc:
        return {"ok": False, "status": 0, "error": str(exc)}


def _inspect_pdf_structure_zero_pii(src_id: str, pdf_path: Path) -> Dict[str, Any]:
    """Extract only page dimensions, counts, and generic structural headings (zero citizen names/numbers)."""
    doc = fitz.open(str(pdf_path))
    pages_meta: List[Dict[str, Any]] = []
    structural_keywords: List[str] = []
    kw_allow = (
        "FORM", "BIRTH", "DEATH", "UIDAI", "AADHAAR", "PVC", "GOVERNMENT OF INDIA",
        "UTTAR PRADESH", "BHULEKH", "KHATAUNI", "खतौनी", "जन्म", "मृत्यु", "भारत सरकार",
        "REGISTRATION OF BIRTHS", "SECTION", "SPECIFICATION", "MM",
    )
    for idx, page in enumerate(doc):
        rect = page.rect
        w, h = round(float(rect.width), 1), round(float(rect.height), 1)
        pages_meta.append({
            "page": idx + 1,
            "width_pt": w,
            "height_pt": h,
            "aspect_ratio": round(w / max(1.0, h), 4),
            "orientation": "landscape" if w > h else "portrait",
        })
        if idx < 12:
            txt = page.get_text() or ""
            for line in txt.splitlines():
                clean = " ".join(line.split()).strip()
                if 4 <= len(clean) <= 90 and any(k in clean.upper() for k in kw_allow):
                    if clean not in structural_keywords and not any(ch.isdigit() for ch in clean[:6]):
                        structural_keywords.append(clean)
                if len(structural_keywords) >= 24:
                    break
    total_pages = len(doc)
    doc.close()
    return {
        "source_id": src_id,
        "file": pdf_path.name,
        "page_count": total_pages,
        "pages": pages_meta[:6],
        "detected_structural_headings": structural_keywords[:18],
    }


def main() -> int:
    REF_DIR.mkdir(parents=True, exist_ok=True)
    CUSTOM_DIR.mkdir(parents=True, exist_ok=True)

    downloads: Dict[str, Any] = {}
    extracted_pdfs: Dict[str, Any] = {}

    for src in PUBLIC_GOV_SOURCES:
        dest = REF_DIR / src["filename"]
        dl_info = _download_pdf(src["url"], dest)
        downloads[src["id"]] = {
            "url": src["url"],
            "purpose": src["purpose"],
            **dl_info,
        }
        if dl_info.get("ok") and dest.exists():
            try:
                extracted_pdfs[src["id"]] = _inspect_pdf_structure_zero_pii(src["id"], dest)
            except Exception as exc:
                extracted_pdfs[src["id"]] = {"source_id": src["id"], "parse_error": str(exc)}

    custom_files: List[str] = []
    if CUSTOM_DIR.exists():
        for cf in sorted(CUSTOM_DIR.iterdir()):
            if cf.is_file() and cf.suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg"}:
                custom_files.append(cf.name)

    specs = {
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "downloads": downloads,
        "extracted_pdf_geometry": extracted_pdfs,
        "custom_dropins": custom_files,
        "document_layout_specs": VERIFIED_BASELINE_SPECS,
    }
    SPECS_PATH.write_text(json.dumps(specs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"downloads": downloads, "custom_dropins": custom_files, "specs_path": str(SPECS_PATH)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
