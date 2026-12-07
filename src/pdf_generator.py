"""Official Government of Uttar Pradesh PDF Generator (PyMuPDF HarfBuzz HTML-to-PDF + AcroForm).

Generates:
1. Pre-Filled UP Welfare Scheme Application Form (PDF):
   - Uses AcroForm fill & flatten via PyMuPDF (`fitz`) when manifest `render_mode == "acroform"` and widgets > 0.
   - Otherwise uses PyMuPDF `fitz.Story` (HarfBuzz-shaped HTML-to-PDF) with bundled OFL
     `assets/fonts/NotoSansDevanagari-Regular.ttf` for Devanagari, Urdu (RTL), and Latin shaping,
     mirroring `rules/up_schemes.json` `form_sections`, numbered Enclosures Checklist,
     official portal URLs, and BNS 2023 declaration.
2. Official e-District Acknowledgement Receipt (PDF) with scannable QR code & tracking ID,
   rendered via PyMuPDF HarfBuzz `fitz.Story`.
   STRICT POLICY: Refuses to generate a receipt unless `overall_status == 'APPLICATION_READY'`.
"""

from __future__ import annotations

from datetime import datetime
import gc
import html as html_lib
import io
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF with HarfBuzz shaping
import qrcode

from src.rule_engine import AuditResult
from src.verify_token import build_verify_url

BASE_DIR = Path(__file__).resolve().parent.parent


def _resolve_devanagari_font_path() -> Optional[Path]:
    """Locate bundled OFL or system Devanagari TrueType font across Python, Docker, Linux, and Windows."""
    candidates = [
        BASE_DIR / "assets" / "fonts" / "NotoSansDevanagari-Regular.ttf",
        Path("/usr/share/fonts/truetype/lohit-devanagari/Lohit-Devanagari.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"),
        Path("/usr/share/fonts/truetype/freefont/FreeSans.ttf"),
        Path(r"C:\Windows\Fonts\Nirmala.ttf"),
        Path(r"C:\Windows\Fonts\Nirmala.ttc"),
        Path(r"C:\Windows\Fonts\mangal.ttf"),
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _has_rtl_chars(*texts: Optional[str]) -> bool:
    for t in texts:
        if t and re.search(r"[\u0600-\u06FF]", str(t)):
            return True
    return False


def _render_html_to_pdf_bytes(html_body: str, extra_files: Optional[Dict[str, bytes]] = None, rtl: bool = False) -> bytes:
    """Render HTML + CSS using PyMuPDF fitz.Story (HarfBuzz shaping) cleanly in RAM."""
    archive = fitz.Archive()
    for fname, fbytes in (extra_files or {}).items():
        archive.add(fbytes, fname)

    font_path = _resolve_devanagari_font_path()
    font_face_css = ""
    font_family = "sans-serif"
    if font_path is not None:
        archive.add(font_path.read_bytes(), font_path.name)
        font_face_css = (
            f"@font-face {{ font-family: 'eSathiDeva'; src: url('{font_path.name}'); }}"
        )
        font_family = "'eSathiDeva', sans-serif"

    dir_attr = "rtl" if rtl else "ltr"
    css = f"""
    {font_face_css}
    @page {{ size: A4; margin: 34pt 32pt 34pt 32pt; }}
    body {{
        font-family: {font_family};
        font-size: 9pt;
        line-height: 1.38;
        color: #0F172A;
        direction: {dir_attr};
    }}
    .hdr-wrap {{
        text-align: center;
        border-bottom: 2px solid #1E3A8A;
        padding-bottom: 8pt;
        margin-bottom: 10pt;
    }}
    .gov-title {{
        font-size: 14pt;
        font-weight: bold;
        color: #1E3A8A;
        margin: 0;
    }}
    .gov-sub {{
        font-size: 9.5pt;
        font-weight: bold;
        color: #92400E;
        margin: 2pt 0 0 0;
    }}
    .gov-meta {{
        font-size: 8.5pt;
        color: #475569;
        margin: 3pt 0 0 0;
    }}
    .sec-title {{
        font-size: 10pt;
        font-weight: bold;
        color: #1E3A8A;
        border-left: 3px solid #1E3A8A;
        padding-left: 6pt;
        margin: 10pt 0 4pt 0;
    }}
    table {{
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 8pt;
    }}
    th, td {{
        border: 0.6pt solid #CBD5E1;
        padding: 4.5pt 6pt;
        vertical-align: top;
        text-align: left;
    }}
    th {{
        background-color: #EFF6FF;
        color: #1E3A8A;
        font-weight: bold;
    }}
    .lbl {{
        background-color: #F8FAFC;
        font-weight: bold;
        width: 22%;
        color: #334155;
    }}
    .val {{
        width: 28%;
    }}
    .decl {{
        background-color: #F8FAFC;
        border: 0.6pt solid #CBD5E1;
        padding: 6pt 8pt;
        font-size: 8pt;
        color: #334155;
        margin-bottom: 10pt;
    }}
    .badge-ok {{
        color: #15803D;
        font-weight: bold;
    }}
    .footer-tbl td {{
        background-color: #FEF3C7;
        border: 0.8pt solid #D97706;
        vertical-align: middle;
    }}
    .sig-tbl td {{
        background-color: #FFFFFF;
        border: 0.8pt solid #CBD5E1;
        vertical-align: middle;
    }}
    """

    full_html = f"<!DOCTYPE html><html dir='{dir_attr}'><head><meta charset='utf-8'></head><body>{html_body}</body></html>"
    story = fitz.Story(html=full_html, user_css=css, archive=archive)

    raw_buf = io.BytesIO()
    writer = fitz.DocumentWriter(raw_buf)
    mediabox = fitz.paper_rect("a4")
    where = mediabox + (32, 32, -32, -32)
    more = 1
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev, None)
        writer.end_page()
    writer.close()

    # Optimize & subset embedded font cleanly in memory
    doc = fitz.open(stream=raw_buf.getvalue(), filetype="pdf")
    try:
        doc.subset_fonts()
    except Exception:
        pass
    out_bytes = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    try:
        fitz.TOOLS.store_shrink(100)
    except Exception:
        pass
    gc.collect()
    return out_bytes


def _load_manifest_and_scheme(scheme_id: Optional[str]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    manifest_entry: Dict[str, Any] = {}
    scheme_cfg: Dict[str, Any] = {}
    if not scheme_id:
        return manifest_entry, scheme_cfg

    manifest_path = BASE_DIR / "templates" / "forms" / "manifest.json"
    if manifest_path.exists():
        try:
            m_data = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest_entry = m_data.get("schemes", {}).get(scheme_id, {}) or {}
        except Exception:
            pass

    schemes_path = BASE_DIR / "rules" / "up_schemes.json"
    if schemes_path.exists():
        try:
            s_data = json.loads(schemes_path.read_text(encoding="utf-8"))
            scheme_cfg = next((s for s in s_data.get("schemes", []) if s.get("scheme_id") == scheme_id), {}) or {}
        except Exception:
            pass

    return manifest_entry, scheme_cfg


HUMAN_FIELD_LABELS: Dict[str, str] = {
    "full_name": "Full Legal Name",
    "applicant_name": "Applicant Name",
    "date_of_birth_iso": "Date of Birth",
    "dob": "Date of Birth",
    "applicant_age": "Applicant Age",
    "gender": "Gender",
    "state": "State / Jurisdiction",
    "district": "District",
    "residence_area": "Residence Type",
    "family_id": "UP Family ID",
    "user_category": "Social Category",
    "caste_category": "Verified Caste Category",
    "holder_name": "Khatedar / Account Holder Name",
    "khatedar_name": "Khatedar / Landholder Name",
    "land_area_hectares": "Land Area (Hectares)",
    "document_subtype": "Document Type / Subtype",
    "bank_name": "Bank Name",
    "account_holder_name": "Account Holder Name",
    "account_number_masked": "Account Number (Masked)",
    "ifsc_code": "IFSC Code",
    "annual_income_inr": "Annual Family Income (INR)",
    "issue_date_iso": "Certificate Issue Date",
    "certificate_number": "Certificate Reference No",
    "otr_number": "OTR Reference Number",
    "application_mode": "Application Mode",
    "institute_name": "Institution / Health Centre",
    "highest_class_or_degree": "Class / Degree / Stage",
    "passed_previous_class": "Previous Result Status",
    "fee_amount_inr": "Fee Amount Paid (INR)",
    "subject_name": "Related Subject Name",
    "event_date": "Event / Incident Date",
    "disability_percent": "Disability Percentage (%)",
    "is_leprosy": "Leprosy-Cured Exemption",
    "udid_number": "UDID / Registration No",
    "groom_name": "Groom Legal Name",
    "groom_dob": "Groom Date of Birth",
    "groom_age": "Groom Age",
    "pan_number": "PAN Number",
    "skill_cert_present": "Skill Training Verification",
    "trade_name": "Notified Trade / Business",
    "project_cost_inr": "Proposed Project Cost (INR)",
}

_IFSC_BANK_NAMES: Dict[str, str] = {
    "SBIN": "State Bank of India (SBI)",
    "PUNB": "Punjab National Bank (PNB)",
    "BARB": "Bank of Baroda",
    "CNRB": "Canara Bank",
    "UBIN": "Union Bank of India",
    "BKID": "Bank of India",
    "IDIB": "Indian Bank",
    "IOBA": "Indian Overseas Bank",
    "UCBA": "UCO Bank",
    "MAHB": "Bank of Maharashtra",
    "PSIB": "Punjab & Sind Bank",
    "HDFC": "HDFC Bank",
    "ICIC": "ICICI Bank",
    "UTIB": "Axis Bank",
    "KKBK": "Kotak Mahindra Bank",
    "PYTM": "Paytm Payments Bank",
    "AIRP": "Airtel Payments Bank",
    "IPOS": "India Post Payments Bank",
    "ARYB": "Aryavart Bank (UP Gramin)",
    "PRTH": "Prathama UP Gramin Bank",
}


def _infer_bank_name_from_ifsc(ifsc: Optional[str]) -> Optional[str]:
    if not ifsc or len(ifsc) < 4:
        return None
    return _IFSC_BANK_NAMES.get(ifsc.strip().upper()[:4])


def _flatten_extracted_fields(
    applicant_data: Dict[str, Any],
    audit_result: AuditResult,
    extracted_slots: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Flatten AuditResult, applicant_data, and extracted_slots into plain string key->value pairs."""
    flat: Dict[str, str] = {}
    slot_dicts: Dict[str, Dict[str, Any]] = {}
    summary = audit_result.extracted_summary or {}
    for src in (applicant_data or {}, summary):
        for k, v in src.items():
            if v is not None and str(v).strip():
                flat[k] = str(v).strip()

    for slot_id, slot_val in (extracted_slots or {}).items():
        if hasattr(slot_val, "model_dump"):
            d = slot_val.model_dump()
        elif isinstance(slot_val, dict):
            d = slot_val
        else:
            continue
        slot_dicts[slot_id] = d
        for k, v in d.items():
            if v is not None and str(v).strip():
                flat[f"{slot_id}.{k}"] = str(v).strip()
                if k not in flat:
                    flat[k] = str(v).strip()

    def _slot_val(slot_id: str, *keys: str) -> Optional[str]:
        sd = slot_dicts.get(slot_id) or {}
        for k in keys:
            val = sd.get(k)
            if val is not None and str(val).strip():
                return str(val).strip()
        return None

    # Academic / skill slot priority resolution (across up_post_matric_obc, up_kanya_sumangala, up_cm_yuva)
    acad_slots = ("prev_marksheet", "fee_bonafide", "education_cert", "skill_cert", "stage_proof")
    for sl_name in acad_slots:
        if not flat.get("institute_name"):
            v = _slot_val(sl_name, "institution_name", "institute_name", "issuing_body")
            if v:
                flat["institute_name"] = v
        if not flat.get("highest_class_or_degree"):
            v = _slot_val(sl_name, "highest_class_passed", "course_or_class")
            if v:
                flat["highest_class_or_degree"] = v
        if not flat.get("passed_previous_class"):
            v = _slot_val(sl_name, "passed_status", "passed_previous_class")
            if v:
                flat["passed_previous_class"] = v
        if not flat.get("otr_number"):
            v = _slot_val(sl_name, "otr_number")
            if v:
                flat["otr_number"] = v
        if not flat.get("application_mode"):
            v = _slot_val(sl_name, "application_mode")
            if v:
                flat["application_mode"] = v
        if not flat.get("fee_amount_inr"):
            v = _slot_val(sl_name, "fee_amount_inr")
            if v:
                flat["fee_amount_inr"] = v

    # Bank & DBT resolution
    ifsc_val = (
        flat.get("ifsc_code")
        or _slot_val("bank_passbook", "bank_ifsc", "ifsc_code")
        or flat.get("bank_ifsc")
    )
    if ifsc_val:
        flat["ifsc_code"] = ifsc_val.upper()
        flat.setdefault("bank_ifsc", flat["ifsc_code"])

    bank_name_val = _slot_val("bank_passbook", "bank_name") or flat.get("bank_name") or _infer_bank_name_from_ifsc(ifsc_val)
    if bank_name_val:
        flat["bank_name"] = bank_name_val

    acct_last4 = _slot_val("bank_passbook", "account_last4") or flat.get("account_last4")
    acct_masked = _slot_val("bank_passbook", "account_number_masked") or flat.get("account_number_masked") or flat.get("bank_account_masked")
    if not acct_masked and acct_last4:
        clean4 = acct_last4[-4:] if len(acct_last4) > 4 else acct_last4
        acct_masked = f"XXXX-XXXX-{clean4}"
    if acct_masked:
        flat["account_number_masked"] = acct_masked
        flat.setdefault("bank_account_masked", acct_masked)

    # Land / Khatauni & Artisan resolution
    khatedar = (
        _slot_val("khatauni", "applicant_or_khatedar_name", "khatedar_name", "holder_name")
        or _slot_val("trade_cert", "applicant_or_khatedar_name")
        or _slot_val("project_report", "applicant_or_khatedar_name")
        or _slot_val("bank_passbook", "account_holder_name")
        or flat.get("applicant_or_khatedar_name")
        or flat.get("account_holder_name")
        or flat.get("full_name")
        or flat.get("id_name")
    )
    if khatedar:
        flat.setdefault("holder_name", khatedar)
        flat.setdefault("khatedar_name", khatedar)
        flat.setdefault("account_holder_name", _slot_val("bank_passbook", "account_holder_name") or khatedar)

    land_area = _slot_val("khatauni", "land_area_hectares") or flat.get("land_area_hectares")
    if not land_area:
        notes_txt = _slot_val("khatauni", "summary_notes") or ""
        m_ha = re.search(r"(\d+(?:\.\d+)?)\s*(?:ha|hec|hectare)", notes_txt, re.IGNORECASE)
        if m_ha:
            land_area = m_ha.group(1)
    if land_area:
        flat["land_area_hectares"] = f"{land_area} Ha" if "ha" not in str(land_area).lower() else str(land_area)

    if not flat.get("khatauni.document_subtype") and "khatauni" in slot_dicts:
        if _slot_val("khatauni", "khata_number") or _slot_val("khatauni", "gata_khasra_number"):
            flat["khatauni.document_subtype"] = "Khatauni RoR (Bhulekh UP)"
            flat.setdefault("document_subtype", "Khatauni RoR (Bhulekh UP)")
    if not flat.get("trade_cert.document_subtype") and "trade_cert" in slot_dicts:
        flat["trade_cert.document_subtype"] = "Artisan Trade Verification"
        flat.setdefault("document_subtype", "Artisan Trade Verification")

    # PAN & Groom & Vital details
    pan_val = _slot_val("pan_card", "pan_number") or _slot_val("id_card", "pan_number") or flat.get("pan_number")
    if pan_val:
        flat["pan_number"] = pan_val.upper()

    for vital_slot in ("death_cert", "birth_cert", "disability_cert", "death_or_disability_cert", "fir_postmortem"):
        if vital_slot in slot_dicts:
            if not flat.get("subject_name"):
                v = _slot_val(vital_slot, "subject_name")
                if v:
                    flat["subject_name"] = v
            if not flat.get("event_date"):
                v = _slot_val(vital_slot, "event_date_iso", "accident_date_iso")
                if v:
                    flat["event_date"] = v
            if not flat.get("udid_number"):
                v = _slot_val(vital_slot, "registration_or_udid_number")
                if v:
                    flat["udid_number"] = v
            if "is_leprosy" not in flat and slot_dicts[vital_slot].get("is_leprosy_cured") is not None:
                flat["is_leprosy"] = "Yes (Leprosy-Cured)" if slot_dicts[vital_slot].get("is_leprosy_cured") else "No"

    if "groom_id" in slot_dicts:
        if _slot_val("groom_id", "full_name"):
            flat.setdefault("groom_name", _slot_val("groom_id", "full_name") or "")
        if _slot_val("groom_id", "date_of_birth_iso"):
            flat.setdefault("groom_dob", _slot_val("groom_id", "date_of_birth_iso") or "")

    # Skill cert presence boolean/text
    if "skill_cert" in slot_dicts and not flat.get("skill_cert_present"):
        sk_ref = (
            _slot_val("skill_cert", "skill_certificate_number")
            or _slot_val("skill_cert", "issuing_body")
            or _slot_val("skill_cert", "course_or_class")
        )
        if sk_ref:
            flat["skill_cert_present"] = f"Verified ({sk_ref})"

    # Income / Caste cert numbers & issue dates
    cert_num = (
        _slot_val("income_cert", "certificate_number")
        or _slot_val("caste_cert", "certificate_number")
        or _slot_val("disability_cert", "registration_or_udid_number")
        or _slot_val("birth_cert", "registration_or_udid_number")
        or flat.get("certificate_number")
    )
    if cert_num:
        flat["certificate_number"] = cert_num

    # Canonical aliases across form_sections & AcroForm field maps
    aliases = {
        "full_name": flat.get("full_name") or flat.get("id_name"),
        "applicant_name": flat.get("applicant_name") or flat.get("cert_name") or flat.get("id_name") or flat.get("full_name"),
        "date_of_birth_iso": flat.get("date_of_birth_iso") or flat.get("id_dob"),
        "dob": flat.get("dob") or flat.get("date_of_birth_iso") or flat.get("id_dob"),
        "gender": flat.get("gender") or flat.get("applicant_gender"),
        "category": flat.get("category") or flat.get("user_category"),
        "caste_category": flat.get("caste_category") or flat.get("user_category"),
        "issue_date_iso": flat.get("issue_date_iso") or flat.get("cert_issue_date"),
        "father_or_husband_name": flat.get("father_or_husband_name") or flat.get("relation_name"),
        "application_date": datetime.now().strftime("%d-%m-%Y"),
    }
    for k, v in aliases.items():
        if v and not flat.get(k):
            flat[k] = str(v)

    for sm in audit_result.scheme_matches or []:
        for k, v in (sm.eligibility_details or {}).items():
            if v is not None and str(v).strip() and k not in flat:
                flat[k] = str(v).strip()

    # Format INR numeric fields cleanly for PDF legibility
    for money_k in ("annual_income_inr", "project_cost_inr", "fee_amount_inr"):
        raw_m = flat.get(money_k)
        if raw_m and str(raw_m).isdigit():
            flat[money_k] = f"Rs. {int(raw_m):,}"

    if flat.get("applicant_age") and str(flat["applicant_age"]).isdigit():
        flat["applicant_age"] = f"{flat['applicant_age']} yrs"
    if flat.get("groom_age") and str(flat["groom_age"]).isdigit():
        flat["groom_age"] = f"{flat['groom_age']} yrs"
    if flat.get("disability_percent") and str(flat["disability_percent"]).isdigit():
        flat["disability_percent"] = f"{flat['disability_percent']}%"

    # Sensible non-failing display defaults for optional scholarship portal inputs not printed on offline docs
    if slot_dicts and "prev_marksheet" in slot_dicts and "fee_bonafide" in slot_dicts:
        flat.setdefault("application_mode", "Fresh (Portal Application)")
        if not flat.get("otr_number"):
            flat["otr_number"] = "Generate via UP Scholarship OTR"
        if not flat.get("fee_amount_inr"):
            notes_fee = _slot_val("fee_bonafide", "notes") or ""
            m_fee = re.search(r"(?:Rs\.?|INR)\s*([\d,]{3,8})", notes_fee, re.IGNORECASE)
            if m_fee:
                flat["fee_amount_inr"] = f"Rs. {m_fee.group(1)}"

    return flat


def _render_official_pdf_overlay(
    template_rel_path: str,
    scheme_id: str,
    field_values: Dict[str, str],
) -> Optional[bytes]:
    """Overwrite verified citizen fields directly onto the official scanned/flat government PDF.

    Uses PyMuPDF `page.insert_htmlbox(..., overlay=True)` backed by HarfBuzz and bundled
    Devanagari fonts, then subsets fonts cleanly in memory.
    """
    tpl_path = BASE_DIR / template_rel_path
    map_path = BASE_DIR / "templates" / "form_field_maps" / f"{scheme_id}.json"
    if not tpl_path.exists() or not map_path.exists():
        return None

    try:
        map_cfg = json.loads(map_path.read_text(encoding="utf-8"))
        fields: List[Dict[str, Any]] = map_cfg.get("fields", []) or []
        if not fields:
            return None

        doc = fitz.open(str(tpl_path))
        if len(doc) == 0:
            doc.close()
            return None

        # Remove any pre-existing blank AcroForm widget boxes before HarfBuzz overlay
        for pg in doc:
            for old_w in list(pg.widgets() or []):
                pg.delete_widget(old_w)

        font_path = _resolve_devanagari_font_path()
        archive = fitz.Archive()
        font_face_css = ""
        font_family = "sans-serif"
        if font_path is not None:
            archive.add(font_path.read_bytes(), font_path.name)
            font_face_css = f"@font-face {{ font-family: 'eSathiDeva'; src: url('{font_path.name}'); }}"
            font_family = "'eSathiDeva', sans-serif"

        stamp_all_labels = bool(map_cfg.get("stamp_labels", False))
        if stamp_all_labels:
            page0 = doc[0]
            header_text = str(map_cfg.get("title") or "OFFICIAL PRE-FILLED CITIZEN APPLICATION FIELDS")
            header_y = float(map_cfg.get("header_y", 462))
            if header_text not in page0.get_text():
                page0.draw_rect(
                    fitz.Rect(36, header_y, page0.rect.width - 36, header_y + 18),
                    color=(0.12, 0.23, 0.54),
                    fill=(0.93, 0.96, 1.0),
                    width=0.8,
                )
                page0.insert_text(
                    fitz.Point(42, header_y + 12.5),
                    header_text,
                    fontname="helv",
                    fontsize=8.5,
                    color=(0.12, 0.23, 0.54),
                )

        stamped_any = False
        for f in fields:
            pg_idx = int(f.get("page", 0))
            if pg_idx < 0 or pg_idx >= len(doc):
                continue
            page = doc[pg_idx]
            rect_coords = f.get("rect")
            if not rect_coords or len(rect_coords) != 4:
                continue
            rect = fitz.Rect([float(x) for x in rect_coords])

            if stamp_all_labels or f.get("draw_box"):
                lr = f.get("label_rect")
                lbl = f.get("label") or f.get("field_key") or f.get("name") or ""
                if lr and lbl:
                    page.insert_text(
                        fitz.Point(float(lr[0]), float(lr[1]) + 14.0),
                        f"{lbl}:",
                        fontname="helv",
                        fontsize=8.2,
                        color=(0.20, 0.25, 0.33),
                    )
                page.draw_rect(rect, color=(0.35, 0.45, 0.65), fill=(0.98, 0.99, 1.0), width=0.8)
            elif f.get("mask_fill"):
                inner = fitz.Rect(rect.x0 + 1.0, rect.y0 + 0.5, rect.x1 - 1.0, rect.y1 - 0.5)
                page.draw_rect(inner, color=None, fill=(1.0, 1.0, 1.0), width=0)

            primary_key = str(f.get("field_key") or "").strip()
            alt_key = str(f.get("name") or "").strip()
            raw_val = field_values.get(primary_key)
            if (raw_val is None or not str(raw_val).strip()) and alt_key:
                raw_val = field_values.get(alt_key)
            val_str = str(raw_val).strip() if raw_val is not None else ""
            if not val_str:
                continue

            fs = float(f.get("fontsize") or f.get("font_size") or 9.0)
            align = str(f.get("align") or "left").lower()
            if align not in ("left", "center", "right"):
                align = "left"

            css = (
                f"{font_face_css} "
                f"body {{ margin:0; padding:2pt 3pt; font-family:{font_family}; "
                f"font-size:{fs}pt; font-weight:bold; color:#0F172A; line-height:1.15; text-align:{align}; }}"
            )
            page.insert_htmlbox(
                rect,
                f"<body>{_esc(val_str)}</body>",
                css=css,
                archive=archive,
                overlay=True,
            )
            stamped_any = True

        if not stamped_any:
            doc.close()
            return None

        try:
            doc.subset_fonts()
        except Exception:
            pass
        out_bytes = doc.tobytes(garbage=3, deflate=True)
        doc.close()
        try:
            fitz.TOOLS.store_shrink(100)
        except Exception:
            pass
        gc.collect()
        return out_bytes
    except Exception:
        return None


def _try_fill_acroform_pdf(template_rel_path: str, field_values: Dict[str, str]) -> Optional[bytes]:
    """Fill AcroForm widgets cleanly via PyMuPDF and bake appearances so values render in all viewers."""
    tpl_path = BASE_DIR / template_rel_path
    if not tpl_path.exists():
        return None

    try:
        doc = fitz.open(str(tpl_path))
        filled_any = False
        for page in doc:
            for widget in page.widgets() or []:
                wname = (widget.field_name or "").strip()
                if not wname:
                    continue
                val = field_values.get(wname)
                if val is None:
                    val = field_values.get(wname.lower())
                if val is not None and str(val).strip():
                    widget.field_value = str(val).strip()
                    widget.update()
                    filled_any = True
        if not filled_any:
            doc.close()
            return None
        if hasattr(doc, "bake"):
            doc.bake(annots=True, widgets=True)
        out_bytes = doc.tobytes(garbage=3, deflate=True)
        doc.close()
        return out_bytes
    except Exception:
        return None


def _generate_qr_code_bytes(data_text: str) -> bytes:
    """Generate scannable QR code PNG bytes in memory."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=4,
        border=2,
    )
    qr.add_data(data_text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1E3A8A", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _esc(val: Any) -> str:
    return html_lib.escape(str(val if val is not None else ""))


def generate_scheme_application_pdf(
    applicant_data: Dict[str, Any],
    scheme_info: Dict[str, Any],
    audit_result: AuditResult,
    tracking_id: Optional[str] = None,
    family_id: Optional[str] = None,
    extracted_slots: Optional[Dict[str, Any]] = None,
) -> bytes:
    """
    Generate an official Pre-Filled Uttar Pradesh Welfare Scheme Application Form PDF.
    Uses PyMuPDF AcroForm fill+flatten when manifest `render_mode == "acroform"`, else
    HarfBuzz-shaped HTML-to-PDF exact-order replica via `fitz.Story`.
    """
    scheme_id = scheme_info.get("scheme_id")
    manifest_entry, scheme_cfg = _load_manifest_and_scheme(scheme_id)
    merged_scheme = {**scheme_cfg, **scheme_info}
    flat_fields = _flatten_extracted_fields(applicant_data, audit_result, extracted_slots)

    actual_tracking_id = (
        tracking_id
        or applicant_data.get("tracking_id")
        or f"UP-APP-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    )
    actual_family_id = (
        family_id
        or applicant_data.get("family_id")
        or flat_fields.get("family_id")
        or "Not Linked"
    )
    flat_fields.setdefault("family_id", actual_family_id)
    flat_fields.setdefault("tracking_id", actual_tracking_id)

    # Path A: Official scanned/flat UP government PDF direct HarfBuzz overwrite
    tpl_rel = manifest_entry.get("template_path") or (
        f"templates/forms/{scheme_id}.pdf"
        if scheme_id and (BASE_DIR / "templates" / "forms" / f"{scheme_id}.pdf").exists()
        else None
    )
    if (
        scheme_id
        and tpl_rel
        and manifest_entry.get("render_mode") in ("official_overlay", "acroform", None)
        and (BASE_DIR / "templates" / "form_field_maps" / f"{scheme_id}.json").exists()
    ):
        overlay_bytes = _render_official_pdf_overlay(tpl_rel, scheme_id, flat_fields)
        if overlay_bytes:
            return overlay_bytes

    if (
        manifest_entry.get("render_mode") == "acroform"
        and manifest_entry.get("widget_count", 0) > 0
        and manifest_entry.get("template_path")
    ):
        acro_bytes = _try_fill_acroform_pdf(manifest_entry["template_path"], flat_fields)
        if acro_bytes:
            return acro_bytes

    # Path B: HarfBuzz-Shaped Exact-Order Online Portal Summary Replica (fitz.Story)
    scheme_name = merged_scheme.get("scheme_name", "Uttar Pradesh Citizen Welfare Scheme")
    scheme_name_hi = merged_scheme.get("scheme_name_hi") or ""
    dept_name = merged_scheme.get("department", "Government of Uttar Pradesh")
    official_url = (
        merged_scheme.get("direct_apply_url")
        or merged_scheme.get("official_portal_url")
        or "https://edistrict.up.gov.in/"
    )

    summary = audit_result.extracted_summary or {}
    name = summary.get("id_name") or applicant_data.get("full_name") or "Missing"
    dob = summary.get("id_dob") or applicant_data.get("date_of_birth_iso") or "N/A"
    age = summary.get("applicant_age", "N/A")
    gender = summary.get("applicant_gender") or applicant_data.get("gender") or "N/A"
    category = summary.get("user_category") or applicant_data.get("user_category") or "N/A"
    area = summary.get("residence_area") or applicant_data.get("residence_area") or "N/A"
    state = flat_fields.get("state") or "N/A"
    district = flat_fields.get("district") or "N/A"

    def _resolve_section_field(sec_title: str, field_key: str) -> str:
        low_sec = sec_title.lower()
        if field_key == "document_subtype":
            if any(k in low_sec for k in ("land", "krishi", "farm", "holding")):
                return flat_fields.get("khatauni.document_subtype") or flat_fields.get("document_subtype") or "Not Verified / Missing"
            if any(k in low_sec for k in ("incident", "accident", "medical", "disability", "vital")):
                return (
                    flat_fields.get("death_or_disability_cert.document_subtype")
                    or flat_fields.get("fir_postmortem.document_subtype")
                    or flat_fields.get("disability_cert.document_subtype")
                    or flat_fields.get("death_cert.document_subtype")
                    or flat_fields.get("document_subtype")
                    or "Not Verified / Missing"
                )
            if any(k in low_sec for k in ("artisan", "trade", "vishwakarma", "craft")):
                return flat_fields.get("trade_cert.document_subtype") or flat_fields.get("document_subtype") or "Not Verified / Missing"
        return flat_fields.get(field_key) or "Not Verified / Missing"

    parts: List[str] = [
        "<div class='hdr-wrap'>"
        "<div class='gov-title'>GOVERNMENT OF UTTAR PRADESH</div>"
        f"<div class='gov-sub'>{_esc(dept_name.upper())}</div>"
        f"<div class='gov-meta'><b>{_esc(scheme_name)}</b>"
        + (f" ({_esc(scheme_name_hi)})" if scheme_name_hi else "")
        + f"<br/><span style='white-space:nowrap;font-size:7.6pt;'>Official Portal Reference: {_esc(official_url)}</span></div>"
        "</div>",
        "<table>"
        f"<tr><td class='lbl'>Application Form No:</td><td class='val'>{_esc(actual_tracking_id)}</td>"
        f"<td class='lbl'>Audit Date:</td><td class='val'>{_esc(datetime.now().strftime('%d-%b-%Y'))}</td></tr>"
        f"<tr><td class='lbl'>Target Scheme:</td><td class='val'>{_esc(scheme_name)}</td>"
        f"<td class='lbl'>Audit Status:</td><td class='val badge-ok'>{_esc(audit_result.overall_status)}</td></tr>"
        f"<tr><td class='lbl'>UP Family ID:</td><td class='val'>{_esc(actual_family_id)}</td>"
        f"<td class='lbl'>Readiness Score:</td><td class='val'>{_esc(audit_result.readiness_score)} / 100</td></tr>"
        "</table>",
    ]

    form_sections = merged_scheme.get("form_sections") or []
    if form_sections:
        for sec in form_sections:
            sec_title = sec.get("section", "Section")
            parts.append(f"<div class='sec-title'>{_esc(sec_title)}</div><table>")
            fields = sec.get("fields", [])
            for idx in range(0, len(fields), 2):
                f1 = fields[idx]
                v1 = _resolve_section_field(sec_title, f1)
                lbl1 = HUMAN_FIELD_LABELS.get(f1) or f1.replace("_", " ").title()
                if idx + 1 < len(fields):
                    f2 = fields[idx + 1]
                    v2 = _resolve_section_field(sec_title, f2)
                    lbl2 = HUMAN_FIELD_LABELS.get(f2) or f2.replace("_", " ").title()
                    parts.append(
                        f"<tr><td class='lbl'>{_esc(lbl1)}:</td><td class='val'>{_esc(v1)}</td>"
                        f"<td class='lbl'>{_esc(lbl2)}:</td><td class='val'>{_esc(v2)}</td></tr>"
                    )
                else:
                    parts.append(
                        f"<tr><td class='lbl'>{_esc(lbl1)}:</td><td class='val' colspan='3'>{_esc(v1)}</td></tr>"
                    )
            parts.append("</table>")
    else:
        income = summary.get("annual_income_inr")
        inc_display = f"Rs. {income:,} / year" if income is not None else "Unspecified / Missing"
        issue_date = summary.get("cert_issue_date") or applicant_data.get("issue_date_iso") or "N/A"
        cert_name = summary.get("cert_name") or "N/A"
        authority = applicant_data.get("issuing_authority") or "Competent UP Authority"
        parts.append(
            "<div class='sec-title'>1. CITIZEN IDENTIFICATION DETAILS</div><table>"
            f"<tr><td class='lbl'>Full Legal Name:</td><td class='val'>{_esc(name)}</td>"
            f"<td class='lbl'>Date of Birth:</td><td class='val'>{_esc(dob)} (Age: {_esc(age)} yrs)</td></tr>"
            f"<tr><td class='lbl'>Gender:</td><td class='val'>{_esc(gender)}</td>"
            f"<td class='lbl'>Caste Category:</td><td class='val'>{_esc(category)}</td></tr>"
            f"<tr><td class='lbl'>Domicile State:</td><td class='val'>{_esc(state)}</td>"
            f"<td class='lbl'>District:</td><td class='val'>{_esc(district)}</td></tr>"
            f"<tr><td class='lbl'>Residence Type:</td><td class='val' colspan='3'>{_esc(area)}</td></tr>"
            "</table>"
            "<div class='sec-title'>2. REVENUE CREDENTIALS & SOCIO-ECONOMIC ASSESSMENT</div><table>"
            f"<tr><td class='lbl'>Certificate Name:</td><td class='val'>{_esc(cert_name)}</td>"
            f"<td class='lbl'>Assessed Income:</td><td class='val'>{_esc(inc_display)}</td></tr>"
            f"<tr><td class='lbl'>Issue Date:</td><td class='val'>{_esc(issue_date)}</td>"
            f"<td class='lbl'>Issuing Authority:</td><td class='val'>{_esc(authority)}</td></tr>"
            "</table>"
        )

    slots = merged_scheme.get("document_slots") or []
    if slots:
        parts.append(
            "<div class='sec-title'>PORTAL UPLOAD ENCLOSURES CHECKLIST (EXACT ORDER)</div>"
            "<table><tr><th style='width:8%;'>#</th><th style='width:46%;'>Document Slot</th>"
            "<th style='width:22%;'>Requirement</th><th style='width:24%;'>Portal Format & Cap</th></tr>"
        )
        for idx, sl in enumerate(slots, start=1):
            req_txt = "Mandatory" if sl.get("required") else "Conditional / Optional"
            fmt_txt = f"{str(sl.get('portal_format', 'pdf')).upper()} <= {sl.get('max_kb', 100)} KB"
            lbl = sl.get("label_en") or sl.get("label") or sl.get("slot_id")
            parts.append(
                f"<tr><td>{_esc(sl.get('order', idx))}</td><td>{_esc(lbl)}</td>"
                f"<td>{_esc(req_txt)}</td><td>{_esc(fmt_txt)}</td></tr>"
            )
        parts.append("</table>")

    parts.append(
        "<div class='sec-title'>CITIZEN DECLARATION &amp; VERIFICATION</div>"
        "<div class='decl'>"
        "I hereby declare that all details presented in this application are extracted and verified "
        "directly from my valid government credentials. Furnishing false information invites penal "
        "prosecution under Section 217 and Section 223 of the Bharatiya Nyaya Sanhita (BNS), 2023."
        f"<div style='margin-top:3pt;white-space:nowrap;font-size:7.6pt;'>Official submission URL: <b>{_esc(official_url)}</b></div>"
        "</div>"
    )

    scheme_ref = str(scheme_info.get("scheme_id") or scheme_name or "up_scheme")
    qr_data = build_verify_url(
        tracking_id=actual_tracking_id,
        scheme=scheme_ref,
        score=audit_result.readiness_score,
        status=audit_result.overall_status,
    )
    qr_png = _generate_qr_code_bytes(qr_data)
    parts.append(
        "<table class='sig-tbl'><tr>"
        "<td style='width:18%; text-align:center;'><img src='qr.png' width='68' height='68'/></td>"
        "<td style='width:45%;'><b>Scan to Verify Pre-Submission Audit</b><br/>"
        f"Tracking ID: {_esc(actual_tracking_id)}<br/>"
        "DPDP Act 2023: Zero-Retention In-Memory Verified</td>"
        "<td style='width:37%;'><b>Applicant Signature / Thumb Impression:</b><br/><br/>________________________</td>"
        "</tr></table>"
    )

    is_rtl = _has_rtl_chars(name, scheme_name, scheme_name_hi)
    return _render_html_to_pdf_bytes("\n".join(parts), extra_files={"qr.png": qr_png}, rtl=is_rtl)


# Alias kept for external callers
generate_application_pdf = generate_scheme_application_pdf


def generate_edistrict_receipt_pdf(
    applicant_data: Dict[str, Any],
    scheme_name: str,
    audit_result: AuditResult,
    tracking_id: Optional[str] = None,
    family_id: Optional[str] = None,
) -> bytes:
    """
    Generate an official Uttar Pradesh e-District Acknowledgement Receipt (Pawati Raseed) via HarfBuzz fitz.Story.
    STRICT POLICY: Refuses to generate a receipt unless audit_result.overall_status == 'APPLICATION_READY'.
    """
    if audit_result.overall_status != "APPLICATION_READY":
        raise ValueError(
            f"Cannot generate an official e-District Acknowledgement Receipt: Application status is '{audit_result.overall_status}' "
            f"(Readiness Score: {audit_result.readiness_score}/100). All discrepancies must be resolved first."
        )

    summary = audit_result.extracted_summary or {}
    name = applicant_data.get("full_name") or summary.get("id_name") or "Applicant"
    now_str = datetime.now().strftime("%d/%m/%Y %I:%M %p")
    actual_tracking_id = tracking_id or applicant_data.get("tracking_id") or f"UP-EDIST-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    actual_family_id = family_id or applicant_data.get("family_id") or summary.get("family_id") or "Not Linked"
    district = applicant_data.get("district") or summary.get("district") or "UP"
    csc_label = f"Jan Seva Kendra, {district}"

    qr_data = build_verify_url(
        tracking_id=actual_tracking_id,
        scheme=scheme_name,
        score=audit_result.readiness_score,
        status=audit_result.overall_status,
    )
    qr_png = _generate_qr_code_bytes(qr_data)

    body = (
        "<div class='hdr-wrap' style='border-bottom-color:#92400E;'>"
        "<div class='gov-title' style='color:#92400E;'>e-DISTRICT MISSION MODE PROJECT</div>"
        "<div class='gov-sub' style='color:#1E3A8A;'>GOVERNMENT OF UTTAR PRADESH - REVENUE &amp; SOCIAL WELFARE</div>"
        "<div class='gov-sub' style='color:#15803D;'>OFFICIAL ACKNOWLEDGEMENT RECEIPT (PAWATI RASEED)</div>"
        "</div>"
        "<table>"
        f"<tr><td class='lbl'>Acknowledgement No:</td><td class='val'>{_esc(actual_tracking_id)}</td>"
        f"<td class='lbl'>Date &amp; Time:</td><td class='val'>{_esc(now_str)}</td></tr>"
        f"<tr><td class='lbl'>Applicant Name:</td><td class='val'>{_esc(name)}</td>"
        f"<td class='lbl'>UP Family ID:</td><td class='val'>{_esc(actual_family_id)}</td></tr>"
        f"<tr><td class='lbl'>Welfare Scheme:</td><td class='val'>{_esc(scheme_name)}</td>"
        f"<td class='lbl'>Service Category:</td><td class='val'>Direct Benefit Transfer (DBT)</td></tr>"
        f"<tr><td class='lbl'>Application Status:</td><td class='val badge-ok'>{_esc(audit_result.overall_status)}</td>"
        f"<td class='lbl'>Readiness Score:</td><td class='val'>{_esc(audit_result.readiness_score)} / 100</td></tr>"
        "<tr><td class='lbl'>Application Fee:</td><td class='val'>Rs. 0.00 (Exempt)</td>"
        "<td class='lbl'>Payment Mode:</td><td class='val'>CSC / Govt Waiver</td></tr>"
        "<tr><td class='lbl'>Delivery SLA:</td><td class='val'>15 Working Days (Janhit)</td>"
        f"<td class='lbl'>Authorized Portal:</td><td class='val'>{_esc(csc_label)}</td></tr>"
        "</table>"
        "<table class='footer-tbl'><tr>"
        "<td style='width:20%; text-align:center;'><img src='qr.png' width='76' height='76'/></td>"
        "<td style='width:46%;'><b>Official e-District Verification QR Code</b><br/>"
        "Scan to verify tracking status live on the UP e-District Portal.<br/>"
        "<b>Helpline:</b> 1800-180-6127 / CM Helpline: 1076</td>"
        "<td style='width:34%;'><b>Digitally Verified By:</b><br/>Directorate of e-Governance<br/>"
        "Government of Uttar Pradesh<br/><i>Computer Generated Receipt</i></td>"
        "</tr></table>"
    )
    return _render_html_to_pdf_bytes(body, extra_files={"qr.png": qr_png}, rtl=_has_rtl_chars(name, scheme_name))


generate_receipt_pdf = generate_edistrict_receipt_pdf
