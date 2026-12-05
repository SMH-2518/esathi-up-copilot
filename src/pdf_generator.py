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
import html as html_lib
import io
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF with HarfBuzz shaping
import qrcode

from src.rule_engine import AuditResult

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


def _flatten_extracted_fields(
    applicant_data: Dict[str, Any],
    audit_result: AuditResult,
    extracted_slots: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Flatten AuditResult, applicant_data, and extracted_slots into plain string key->value pairs."""
    flat: Dict[str, str] = {}
    summary = audit_result.extracted_summary or {}
    for src in (applicant_data or {}, summary):
        for k, v in src.items():
            if v is not None and str(v).strip():
                flat[k] = str(v).strip()

    # Common canonical aliases across form_sections & AcroForm field maps
    aliases = {
        "full_name": flat.get("full_name") or flat.get("id_name"),
        "applicant_name": flat.get("applicant_name") or flat.get("cert_name") or flat.get("id_name") or flat.get("full_name"),
        "date_of_birth_iso": flat.get("date_of_birth_iso") or flat.get("id_dob"),
        "dob": flat.get("dob") or flat.get("date_of_birth_iso") or flat.get("id_dob"),
        "gender": flat.get("gender") or flat.get("applicant_gender"),
        "category": flat.get("category") or flat.get("user_category"),
        "issue_date_iso": flat.get("issue_date_iso") or flat.get("cert_issue_date"),
        "father_or_husband_name": flat.get("father_or_husband_name") or flat.get("relation_name"),
        "application_date": datetime.now().strftime("%d-%m-%Y"),
    }
    for k, v in aliases.items():
        if v and not flat.get(k):
            flat[k] = str(v)

    for slot_id, slot_val in (extracted_slots or {}).items():
        if hasattr(slot_val, "model_dump"):
            d = slot_val.model_dump()
        elif isinstance(slot_val, dict):
            d = slot_val
        else:
            continue
        for k, v in d.items():
            if v is not None and str(v).strip():
                flat[f"{slot_id}.{k}"] = str(v).strip()
                if k not in flat:
                    flat[k] = str(v).strip()

    if flat.get("account_last4") and not flat.get("bank_account_masked"):
        flat["bank_account_masked"] = f"XXXX-XXXX-{flat['account_last4']}"

    for sm in audit_result.scheme_matches or []:
        for k, v in (sm.eligibility_details or {}).items():
            if v is not None and str(v).strip() and k not in flat:
                flat[k] = str(v).strip()

    return flat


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

    # Path A: Official AcroForm template fill + flatten
    if (
        manifest_entry.get("render_mode") == "acroform"
        and manifest_entry.get("widget_count", 0) > 0
        and manifest_entry.get("template_path")
    ):
        acro_bytes = _try_fill_acroform_pdf(manifest_entry["template_path"], flat_fields)
        if acro_bytes:
            return acro_bytes

    # Path B: HarfBuzz-Shaped Exact-Order Portal Replica (fitz.Story)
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

    parts: List[str] = [
        "<div class='hdr-wrap'>"
        "<div class='gov-title'>GOVERNMENT OF UTTAR PRADESH</div>"
        f"<div class='gov-sub'>{_esc(dept_name.upper())}</div>"
        f"<div class='gov-meta'><b>{_esc(scheme_name)}</b>"
        + (f" ({_esc(scheme_name_hi)})" if scheme_name_hi else "")
        + f"<br/>Official Portal Reference: {_esc(official_url)}</div>"
        "</div>",
        "<table>"
        f"<tr><td class='lbl'>Application Form No:</td><td class='val'>{_esc(actual_tracking_id)}</td>"
        f"<td class='lbl'>Audit Date:</td><td class='val'>{_esc(datetime.now().strftime('%d-%b-%Y'))}</td></tr>"
        f"<tr><td class='lbl'>Target Scheme:</td><td class='val'>{_esc(scheme_name)}</td>"
        f"<td class='lbl'>Render Mode:</td><td class='val'>{_esc(manifest_entry.get('status', 'EXACT_ORDER_REPLICA'))}</td></tr>"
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
                v1 = flat_fields.get(f1) or "Not Verified / Missing"
                lbl1 = f1.replace("_", " ").title()
                if idx + 1 < len(fields):
                    f2 = fields[idx + 1]
                    v2 = flat_fields.get(f2) or "Not Verified / Missing"
                    lbl2 = f2.replace("_", " ").title()
                else:
                    lbl2 = "Audit Status"
                    v2 = audit_result.overall_status
                parts.append(
                    f"<tr><td class='lbl'>{_esc(lbl1)}:</td><td class='val'>{_esc(v1)}</td>"
                    f"<td class='lbl'>{_esc(lbl2)}:</td><td class='val'>{_esc(v2)}</td></tr>"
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
            f"<tr><td class='lbl'>Residence Type:</td><td class='val'>{_esc(area)}</td>"
            f"<td class='lbl'>Audit Status:</td><td class='val'>{_esc(audit_result.overall_status)}</td></tr>"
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
        "prosecution under Section 217 and Section 223 of the Bharatiya Nyaya Sanhita (BNS), 2023. "
        f"Official submission URL: <b>{_esc(official_url)}</b>"
        "</div>"
    )

    qr_data = f"{official_url}?appId={actual_tracking_id}&citizen={name}&score={audit_result.readiness_score}"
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

    qr_data = f"https://edistrict.up.gov.in/edistrictUP/trackStatus?appNo={actual_tracking_id}&citizen={name}&status=APPLICATION_READY"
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
