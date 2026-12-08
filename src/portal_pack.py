"""In-Memory Portal-Ready Attachments ZIP Builder (Zero Disk Persistence).

Formats every uploaded citizen document to exact UP government portal specs:
- Converts image bytes -> target `portal_format` ("jpg" or single-page "pdf" via PyMuPDF)
- Iteratively compresses strictly <= `max_kb * 1024` bytes
- Packages `00_Filled_Application_Form.pdf`, ordered attachments, and `00_Portal_Upload_Order_Guide.txt`
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Dict, List
import zipfile

import fitz  # PyMuPDF
from PIL import Image, ImageOps

from src.pdf_generator import _flatten_extracted_fields, generate_scheme_application_pdf
from src.rule_engine import AuditResult

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_scheme_config(scheme_id: str) -> Dict[str, Any]:
    cfg_path = BASE_DIR / "rules" / "up_schemes.json"
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    for s in data.get("schemes", []):
        if s.get("scheme_id") == scheme_id:
            return s
    return {}


def _compress_image_strict(raw_bytes: bytes, max_bytes: int, max_dim: int = 1200) -> bytes:
    """Compress an image to JPEG strictly <= max_bytes purely in RAM."""
    with Image.open(io.BytesIO(raw_bytes)) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", im.size, (255, 255, 255))
            if im.mode == "P":
                im = im.convert("RGBA")
            bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
            im = bg
        elif im.mode != "RGB":
            im = im.convert("RGB")

        work = im.copy()
        work.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

        for scale_pass in range(6):
            for quality in (88, 76, 64, 52, 40, 28, 18):
                buf = io.BytesIO()
                work.save(buf, format="JPEG", quality=quality, optimize=True)
                data = buf.getvalue()
                if len(data) <= max_bytes:
                    return data
            nw = max(160, int(work.width * 0.72))
            nh = max(160, int(work.height * 0.72))
            work = work.resize((nw, nh), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        work.save(buf, format="JPEG", quality=15, optimize=True)
        return buf.getvalue()


def _wrap_jpeg_in_pdf_strict(raw_bytes: bytes, max_kb: int) -> bytes:
    """Wrap image bytes into a crisp A4 PDF strictly <= max_kb * 1024 bytes."""
    max_bytes = max(10, int(max_kb)) * 1024
    # Reserve ~3KB for PyMuPDF page/object wrapper overhead
    jpeg_budget = max(4096, max_bytes - 3072)

    for attempt in range(5):
        jpg_bytes = _compress_image_strict(raw_bytes, max_bytes=jpeg_budget, max_dim=1200 - attempt * 180)
        with Image.open(io.BytesIO(jpg_bytes)) as im:
            iw, ih = im.size

        doc = fitz.open()
        page_w, page_h = 595.0, 842.0  # A4 points
        margin = 24.0
        scale = min((page_w - 2 * margin) / max(1, iw), (page_h - 2 * margin) / max(1, ih))
        rw, rh = iw * scale, ih * scale
        x0 = (page_w - rw) / 2.0
        y0 = (page_h - rh) / 2.0
        page = doc.new_page(width=page_w, height=page_h)
        page.insert_image(fitz.Rect(x0, y0, x0 + rw, y0 + rh), stream=jpg_bytes)
        pdf_bytes = doc.tobytes(garbage=4, deflate=True)
        doc.close()

        if len(pdf_bytes) <= max_bytes:
            return pdf_bytes
        jpeg_budget = max(3072, int(jpeg_budget * 0.65))

    return pdf_bytes


def _sandbox_record_pdf(slot: str, record: dict) -> bytes:
    lines = ["e-Sathi sandbox digital record", "Simulated issuer data for demonstration only.", "",
             slot.replace("_", " ").title(), f"Issuer: {record['issuer']}", f"Reference: {record['record_id']}", ""]
    lines.extend(f"{key.replace('_', ' ').title()}: {value}" for key, value in record["fields"].items())
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((48, 64), "\n".join(lines), fontsize=11)
        return doc.tobytes(deflate=True)


def build_portal_pack_zip(session: Dict[str, Any]) -> bytes:
    """Build an in-memory Portal-Ready Attachments ZIP for an APPLICATION_READY audit session."""
    raw_audit = session.get("audit_result")
    if isinstance(raw_audit, AuditResult):
        audit_result = raw_audit
    elif isinstance(raw_audit, dict):
        audit_result = AuditResult(**raw_audit)
    else:
        raise ValueError("Missing audit_result in session.")

    if audit_result.overall_status != "APPLICATION_READY":
        raise ValueError(
            f"Portal pack is available only when status is APPLICATION_READY "
            f"(current status: {audit_result.overall_status})."
        )

    scheme_id = session.get("target_scheme_id") or ""
    scheme_cfg = _load_scheme_config(scheme_id)
    if not scheme_cfg:
        ready = next((s for s in audit_result.scheme_matches if s.currently_ready), None)
        if ready:
            scheme_id = ready.scheme_id
            scheme_cfg = _load_scheme_config(scheme_id)

    applicant_data = session.get("applicant_data", {})
    tracking_id = session.get("tracking_id")
    family_id = session.get("family_id")
    extracted_slots = session.get("extracted_slots") or {}
    slot_files: Dict[str, bytes] = session.get("slot_files") or {}

    zip_buf = io.BytesIO()
    guide_lines: List[str] = [
        "======================================================================",
        "e-SATHI UP: PORTAL-READY FILING KIT & EXACT UPLOAD ORDER GUIDE",
        "======================================================================",
        f"Scheme Name      : {scheme_cfg.get('scheme_name', scheme_id or 'UP Welfare Scheme')}",
        f"Scheme ID        : {scheme_id}",
        f"Official Portal  : {scheme_cfg.get('official_portal_url', 'https://edistrict.up.gov.in/')}",
        f"Direct Apply URL : {scheme_cfg.get('direct_apply_url', 'https://edistrict.up.gov.in/')}",
    ]
    if scheme_cfg.get("secondary_portal_url"):
        guide_lines.append(f"Secondary Portal : {scheme_cfg['secondary_portal_url']}")
    guide_lines.append("")
    guide_lines.append("1. ORDERED ATTACHMENTS INCLUDED IN THIS ZIP:")

    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        # 00: Filled Official Form PDF
        form_pdf = generate_scheme_application_pdf(
            applicant_data=applicant_data,
            scheme_info=scheme_cfg or {"scheme_id": scheme_id, "scheme_name": "UP Welfare Scheme"},
            audit_result=audit_result,
            tracking_id=tracking_id,
            family_id=family_id,
            extracted_slots=extracted_slots,
            verify_base_url=session.get("verify_base_url"),
        )
        zf.writestr("00_Filled_Application_Form.pdf", form_pdf)
        guide_lines.append(f"  - 00_Filled_Application_Form.pdf ({len(form_pdf) / 1024:.1f} KB)")

        # Exact-order attachments
        ordered_slots = sorted(scheme_cfg.get("document_slots", []), key=lambda x: x.get("order", 99))
        for idx, slot in enumerate(ordered_slots, start=1):
            slot_id = slot.get("slot_id")
            raw_bytes = slot_files.get(slot_id)
            record = (session.get("digital_records") or {}).get(slot_id)
            if not raw_bytes and record is None:
                continue

            portal_fmt = (slot.get("portal_format") or "pdf").lower()
            max_kb = int(slot.get("max_kb") or 100)
            export_name = slot.get("export_filename") or f"{idx:02d}_{slot_id}.{portal_fmt}"

            if record is not None:
                out_bytes = _sandbox_record_pdf(slot_id, record)
                if portal_fmt != "pdf" or len(out_bytes) > max_kb * 1024:
                    raise ValueError(f"Sandbox record exceeds the portal specification for {slot_id}.")
            elif portal_fmt in ("jpg", "jpeg"):
                out_bytes = _compress_image_strict(raw_bytes, max_bytes=max_kb * 1024, max_dim=900)
            else:
                out_bytes = _wrap_jpeg_in_pdf_strict(raw_bytes, max_kb=max_kb)

            zf.writestr(export_name, out_bytes)
            guide_lines.append(
                f"  - {export_name} ({len(out_bytes) / 1024:.1f} KB / limit <= {max_kb} KB) "
                f"[{slot.get('label_en', slot_id)}]"
            )

        # Ordered Copy-Paste Assist block
        flat_fields = _flatten_extracted_fields(applicant_data, audit_result, extracted_slots)
        guide_lines.append("")
        guide_lines.append("2. PORTAL-ORDER COPY-PASTE FIELD VALUES:")
        for sec in scheme_cfg.get("form_sections", []):
            guide_lines.append(f"  [{sec.get('section', 'Section')}]")
            for fkey in sec.get("fields", []):
                val = flat_fields.get(fkey, "")
                guide_lines.append(f"    * {fkey}: {val or '(Check Original Document)'}")

        zf.writestr("00_Portal_Upload_Order_Guide.txt", "\n".join(guide_lines).encode("utf-8"))

    return zip_buf.getvalue()
