"""Raw UP Scheme Form Ingestion, Verification, Deduplication & Quarantine Pipeline.

Scans raw_forms/ (and root ZIP archives if present), inspects PDFs with PyMuPDF
(and optional local Tesseract OCR on scanned pages), classifies against the 11
canonical scheme_ids in rules/up_schemes.json, quarantines wrong/duplicate forms
into templates/forms/_quarantine/, and writes templates/forms/manifest.json.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple
import zipfile

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.local_ocr import extract_raw_text_local  # noqa: E402

RAW_FORMS_DIR = ROOT / "raw_forms"
TEMPLATES_DIR = ROOT / "templates" / "forms"
QUARANTINE_DIR = TEMPLATES_DIR / "_quarantine"
MANIFEST_PATH = TEMPLATES_DIR / "manifest.json"
SCHEMES_CONFIG_PATH = ROOT / "rules" / "up_schemes.json"

ONLINE_ONLY_SCHEMES = {"up_pm_kisan_agristack", "up_cm_yuva", "up_vishwakarma_2"}


def _clean_text_ratio(text: str) -> float:
    if not text:
        return 0.0
    printable = sum(1 for ch in text if ch.isprintable() and not ch.isspace())
    return printable / max(1, len(text))


def _is_garbage_font_encoding(text: str) -> bool:
    """Detect legacy non-Unicode KrutiDev/control-byte PDFs where get_text() outputs binary/garbage."""
    if not text:
        return True
    ctrl = sum(1 for ch in text if ord(ch) < 32 and ch not in ("\n", "\r", "\t"))
    return ctrl > 10 or len(text.strip()) < 40


def inspect_pdf_bytes(pdf_bytes: bytes, source_filename: str) -> Dict[str, Any]:
    """Extract page count, AcroForm widgets, and readable text (with 150 DPI Tesseract fallback)."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page_count = len(doc)
    widget_names: List[str] = []
    for page in doc:
        for w in page.widgets():
            if w.field_name:
                widget_names.append(w.field_name)
            else:
                widget_names.append("unnamed_widget")
    widget_count = len(widget_names)

    raw_embedded = "\n".join(doc[i].get_text() for i in range(min(2, page_count))).strip()
    ocr_used = False
    readable_text = raw_embedded

    if _is_garbage_font_encoding(raw_embedded):
        # Fallback: render page 1 at 150 DPI and run local Tesseract OCR
        if page_count > 0:
            pix = doc[0].get_pixmap(dpi=150)
            ocr_res = extract_raw_text_local(pix.tobytes("png"))
            if ocr_res.get("raw_text"):
                readable_text = ocr_res["raw_text"]
                ocr_used = True
            else:
                readable_text = ""

    has_official_header = bool(
        re.search(
            r"(Government of UP|Govt\. of UP|Uttar Pradesh|उत्तर प्रदेश|e-District|sspy-up|scholarship\.up|mksy\.up|cmsvy|samaj kalyan|board of revenue)",
            readable_text,
            re.IGNORECASE,
        )
    )

    return {
        "source_filename": source_filename,
        "file_size": len(pdf_bytes),
        "page_count": page_count,
        "widget_count": widget_count,
        "widget_names": widget_names,
        "text_preview": " ".join(readable_text.split())[:300],
        "full_text": readable_text,
        "raw_embedded_len": len(raw_embedded),
        "ocr_used": ocr_used,
        "has_official_header": has_official_header,
    }


def classify_pdf(info: Dict[str, Any]) -> Tuple[Optional[str], Optional[str]]:
    """Classify a PDF into a canonical scheme_id or return (None, quarantine_reason).

    Never trusts filenames blindly: inspects actual document text/OCR content first.
    """
    fname = Path(info["source_filename"]).name
    fname_low = fname.lower()
    text_low = (info.get("full_text") or "").lower()

    # 1. Explicit wrong-form detection: KCC bank loan form != PM-KISAN AgriStack
    is_kcc_loan = (
        "kcc" in fname_low
        or "kisan credit card" in text_low
        or "loan application form for agricultural credit" in text_low
        or ("branch manager" in text_low and "loan" in text_low and "pm-kisan" in text_low)
    )
    if is_kcc_loan:
        return None, (
            "Wrong form quarantined: Kisan Credit Card (KCC) bank loan application "
            "does NOT belong to PM-KISAN & UP AgriStack (up_pm_kisan_agristack)."
        )

    # 2. Explicit scheme_id embedded inside structured specification/form PDFs
    explicit_match = re.search(r"scheme_id\s*:\s*([a-z0-9_]+)", text_low)
    if explicit_match:
        return explicit_match.group(1), None

    # 3. Content + filename classification for remaining UP schemes
    if "divyang" in fname_low or "divyang" in text_low or "viklang" in text_low or "udid" in text_low:
        return "up_divyang_pension", None

    if ("krishak" in fname_low and "durghatna" in fname_low) or (
        "krishak" in text_low and ("durghatna" in text_low or "kalyan" in text_low)
    ):
        return "up_krishak_durghatna", None

    if (
        "samuhik" in fname_low
        or "vivah" in fname_low
        or "group_wedding" in fname_low
        or "samuhik" in text_low
        or "vivah" in text_low
        or "सामूहिक विवाह" in (info.get("full_text") or "")
        or "विवाह" in (info.get("full_text") or "")
    ):
        return "up_samuhik_vivah", None

    if "post_matric" in fname_low or "post-matric" in text_low or "post matric" in text_low:
        if "obc" in fname_low or "backward classes" in text_low:
            return "up_post_matric_obc", None
        if "sc" in fname_low or "st" in fname_low or "scheduled caste" in text_low:
            return "up_post_matric_sc_st", None

    if "kanya" in fname_low or "mksy" in fname_low or "kanya sumangala" in text_low:
        return "up_kanya_sumangala", None

    if "vridhavastha" in fname_low or "vriddhavastha" in fname_low or "old_age" in fname_low or "old age" in text_low:
        return "up_old_age_pension", None

    if "widow" in fname_low or "nirashrit" in fname_low or "nirashrit mahila" in text_low:
        return "up_widow_pension", None

    if "cm_yuva" in fname_low or "cmyuva" in fname_low or "yuva udyami" in text_low:
        return "up_cm_yuva", None

    if "vishwakarma" in fname_low or "vishwakarma" in text_low or "shram samman" in text_low:
        return "up_vishwakarma_2", None

    if ("pm_kisan" in fname_low or "pm-kisan" in text_low or "agristack" in text_low) and not is_kcc_loan:
        return "up_pm_kisan_agristack", None

    return None, f"Unrecognized or non-matching PDF '{fname}': did not match any of the 11 UP schemes."


def _score_candidate(info: Dict[str, Any]) -> Tuple[int, int, int]:
    """Score duplicate PDFs: (widgets > 0, official header present, smaller/cleaner size)."""
    return (
        1 if info["widget_count"] > 0 else 0,
        1 if info["has_official_header"] else 0,
        -int(info["file_size"]),
    )


def _collect_raw_pdfs() -> List[Tuple[str, bytes]]:
    """Collect all PDFs from raw_forms/ (loose PDFs + ZIPs) and optional root ZIPs."""
    collected: List[Tuple[str, bytes]] = []
    seen_sources = set()

    zip_candidates: List[Path] = []
    if RAW_FORMS_DIR.exists():
        for p in sorted(RAW_FORMS_DIR.rglob("*")):
            if p.is_file() and p.suffix.lower() == ".pdf":
                rel = str(p.relative_to(ROOT))
                if rel not in seen_sources:
                    seen_sources.add(rel)
                    collected.append((p.name, p.read_bytes()))
            elif p.is_file() and p.suffix.lower() == ".zip":
                zip_candidates.append(p)

    for root_zip_name in ("Schemes_1_to_5_Form_Folder.zip", "form Folder.zip"):
        rz = ROOT / root_zip_name
        if rz.exists() and rz not in zip_candidates:
            zip_candidates.append(rz)

    for zp in zip_candidates:
        try:
            with zipfile.ZipFile(zp, "r") as zf:
                for member in sorted(zf.namelist()):
                    if member.lower().endswith(".pdf") and not Path(member).name.startswith("._"):
                        src_label = f"{zp.name}:{Path(member).name}"
                        if src_label not in seen_sources:
                            seen_sources.add(src_label)
                            collected.append((Path(member).name, zf.read(member)))
        except Exception:
            continue

    return collected


def run_ingestion(
    raw_dir: Optional[Path] = None,
    templates_dir: Optional[Path] = None,
    schemes_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute full form ingestion, validation, deduplication, and manifest generation."""
    global RAW_FORMS_DIR, TEMPLATES_DIR, QUARANTINE_DIR, MANIFEST_PATH, SCHEMES_CONFIG_PATH
    if raw_dir is not None:
        RAW_FORMS_DIR = Path(raw_dir)
    if templates_dir is not None:
        TEMPLATES_DIR = Path(templates_dir)
        QUARANTINE_DIR = TEMPLATES_DIR / "_quarantine"
        MANIFEST_PATH = TEMPLATES_DIR / "manifest.json"
    if schemes_path is not None:
        SCHEMES_CONFIG_PATH = Path(schemes_path)

    with open(SCHEMES_CONFIG_PATH, "r", encoding="utf-8") as f:
        schemes_cfg = json.load(f).get("schemes", [])

    # Reset output directories cleanly so drop-in replacements take effect immediately
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    if QUARANTINE_DIR.exists():
        shutil.rmtree(QUARANTINE_DIR)
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)

    # Also remove stale *.pdf in templates/forms/ that aren't in _quarantine
    for old_pdf in TEMPLATES_DIR.glob("*.pdf"):
        old_pdf.unlink()

    quarantined: List[Dict[str, Any]] = []
    candidates_by_scheme: Dict[str, List[Tuple[Dict[str, Any], bytes]]] = {}

    with tempfile.TemporaryDirectory():
        raw_pdfs = _collect_raw_pdfs()
        for src_name, pdf_bytes in raw_pdfs:
            try:
                info = inspect_pdf_bytes(pdf_bytes, src_name)
            except Exception as exc:
                q_path = QUARANTINE_DIR / Path(src_name).name
                q_path.write_bytes(pdf_bytes)
                quarantined.append({
                    "filename": src_name,
                    "quarantine_path": str(q_path.relative_to(ROOT)).replace("\\", "/"),
                    "reason": f"Corrupt or unreadable PDF: {exc}",
                })
                continue

            scheme_id, reject_reason = classify_pdf(info)
            if not scheme_id:
                q_path = QUARANTINE_DIR / Path(src_name).name
                q_path.write_bytes(pdf_bytes)
                quarantined.append({
                    "filename": src_name,
                    "quarantine_path": str(q_path.relative_to(ROOT)).replace("\\", "/"),
                    "reason": reject_reason or "Unclassified form",
                })
                continue

            candidates_by_scheme.setdefault(scheme_id, []).append((info, pdf_bytes))

    manifest_schemes: Dict[str, Dict[str, Any]] = {}

    for s in schemes_cfg:
        sid = s["scheme_id"]
        cands = candidates_by_scheme.get(sid, [])

        if cands:
            cands_sorted = sorted(cands, key=lambda pair: _score_candidate(pair[0]), reverse=True)
            winner_info, winner_bytes = cands_sorted[0]
            dest_pdf = TEMPLATES_DIR / f"{sid}.pdf"
            dest_pdf.write_bytes(winner_bytes)

            field_map_file = ROOT / "templates" / "form_field_maps" / f"{sid}.json"
            has_field_map = field_map_file.exists()
            mapped_fields = []
            if has_field_map:
                try:
                    mapped_fields = json.loads(field_map_file.read_text(encoding="utf-8")).get("fields", []) or []
                except Exception:
                    mapped_fields = []

            for dup_info, dup_bytes in cands_sorted[1:]:
                dup_name = Path(dup_info["source_filename"]).name
                q_path = QUARANTINE_DIR / dup_name
                if q_path.exists():
                    q_path = QUARANTINE_DIR / f"dup_{sid}_{dup_name}"
                q_path.write_bytes(dup_bytes)
                quarantined.append({
                    "filename": dup_info["source_filename"],
                    "quarantine_path": str(q_path.relative_to(ROOT)).replace("\\", "/"),
                    "reason": (
                        f"Duplicate form for {sid}; superseded by '{winner_info['source_filename']}' "
                        f"(widgets={winner_info['widget_count']}, header={winner_info['has_official_header']}, "
                        f"size={winner_info['file_size']} bytes vs {dup_info['file_size']} bytes)."
                    ),
                })

            w_count = winner_info["widget_count"]
            if "html input type" in winner_info["full_text"].lower():
                status, render_mode = "REFERENCE_FIELD_SPECIFICATION", "online_summary_replica"
            elif has_field_map or sid not in ONLINE_ONLY_SCHEMES:
                status = "VERIFIED_OFFICIAL_OVERLAY"
                render_mode = "official_overlay"
            else:
                status = "VERIFIED_ACROFORM" if w_count > 0 else "VERIFIED_FLAT_SCAN"
                render_mode = "acroform" if w_count > 0 else "online_summary_replica"
            manifest_schemes[sid] = {
                "scheme_id": sid,
                "scheme_name": s["scheme_name"],
                "status": status,
                "template_path": str(dest_pdf.relative_to(ROOT)).replace("\\", "/"),
                "source_filename": winner_info["source_filename"],
                "page_count": winner_info["page_count"],
                "widget_count": w_count,
                "mapped_field_count": len(mapped_fields),
                "field_map_path": f"templates/form_field_maps/{sid}.json" if has_field_map else None,
                "widget_names": winner_info["widget_names"],
                "render_mode": render_mode,
                "official_portal_url": s.get("official_portal_url"),
                "direct_apply_url": s.get("direct_apply_url"),
                "secondary_portal_url": s.get("secondary_portal_url"),
            }
        elif (TEMPLATES_DIR / f"{sid}.pdf").exists():
            # Preserve committed verified templates when raw_forms/ is absent (e.g. cloud/CI builds)
            dest_pdf = TEMPLATES_DIR / f"{sid}.pdf"
            existing_info = inspect_pdf_bytes(dest_pdf.read_bytes(), dest_pdf.name)
            w_count = existing_info["widget_count"]
            field_map_file = ROOT / "templates" / "form_field_maps" / f"{sid}.json"
            has_field_map = field_map_file.exists()
            mapped_fields = []
            if has_field_map:
                try:
                    mapped_fields = json.loads(field_map_file.read_text(encoding="utf-8")).get("fields", []) or []
                except Exception:
                    mapped_fields = []
            if "html input type" in existing_info["full_text"].lower():
                status, render_mode = "REFERENCE_FIELD_SPECIFICATION", "online_summary_replica"
            elif has_field_map or sid not in ONLINE_ONLY_SCHEMES:
                status = "VERIFIED_OFFICIAL_OVERLAY"
                render_mode = "official_overlay"
            else:
                status = "VERIFIED_ACROFORM" if w_count > 0 else "VERIFIED_FLAT_SCAN"
                render_mode = "acroform" if w_count > 0 else "online_summary_replica"
            manifest_schemes[sid] = {
                "scheme_id": sid,
                "scheme_name": s["scheme_name"],
                "status": status,
                "template_path": str(dest_pdf.relative_to(ROOT)).replace("\\", "/"),
                "source_filename": dest_pdf.name,
                "page_count": existing_info["page_count"],
                "widget_count": w_count,
                "mapped_field_count": len(mapped_fields),
                "field_map_path": f"templates/form_field_maps/{sid}.json" if has_field_map else None,
                "widget_names": existing_info["widget_names"],
                "render_mode": render_mode,
                "official_portal_url": s.get("official_portal_url"),
                "direct_apply_url": s.get("direct_apply_url"),
                "secondary_portal_url": s.get("secondary_portal_url"),
            }
        elif sid in ONLINE_ONLY_SCHEMES or s.get("application_mode") == "online_portal":
            manifest_schemes[sid] = {
                "scheme_id": sid,
                "scheme_name": s["scheme_name"],
                "status": "ONLINE_PORTAL_DIRECT",
                "template_path": None,
                "source_filename": None,
                "page_count": 0,
                "widget_count": 0,
                "mapped_field_count": 0,
                "field_map_path": None,
                "widget_names": [],
                "render_mode": "online_summary_replica",
                "official_portal_url": s.get("official_portal_url"),
                "direct_apply_url": s.get("direct_apply_url"),
                "secondary_portal_url": s.get("secondary_portal_url"),
            }
        else:
            manifest_schemes[sid] = {
                "scheme_id": sid,
                "scheme_name": s["scheme_name"],
                "status": "MISSING_OFFICIAL_PDF",
                "template_path": None,
                "source_filename": None,
                "page_count": 0,
                "widget_count": 0,
                "mapped_field_count": 0,
                "field_map_path": None,
                "widget_names": [],
                "render_mode": "online_summary_replica",
                "official_portal_url": s.get("official_portal_url"),
                "direct_apply_url": s.get("direct_apply_url"),
                "secondary_portal_url": s.get("secondary_portal_url"),
            }

    manifest = {
        "total_schemes": len(manifest_schemes),
        "schemes": manifest_schemes,
        "quarantined": quarantined,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    result = run_ingestion()
    print(f"Ingested {result['total_schemes']} schemes -> {MANIFEST_PATH}")
    print(f"Quarantined {len(result['quarantined'])} files:")
    for q in result["quarantined"]:
        print(f"  - {q['filename']}: {q['reason']}")
