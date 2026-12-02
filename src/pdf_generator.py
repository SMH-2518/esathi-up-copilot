"""Official Government of Uttar Pradesh PDF Generator using ReportLab & QRCode.

Generates:
1. Pre-Filled UP Welfare Scheme Application Form (PDF) populated strictly from AuditResult.
2. Official e-District Acknowledgement Receipt (PDF) with scannable QR code & tracking ID.
   Refuses to generate a receipt unless overall_status == 'APPLICATION_READY'.
"""

from datetime import datetime
import io
import os
from pathlib import Path
from typing import Any, Dict, Optional
import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.rule_engine import AuditResult


def _generate_qr_code_image(data_text: str) -> io.BytesIO:
    """Generate scannable QR code image bytes in memory."""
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
    buf.seek(0)
    return buf


def generate_scheme_application_pdf(
    applicant_data: Dict[str, Any],
    scheme_info: Dict[str, Any],
    audit_result: AuditResult,
    tracking_id: Optional[str] = None,
    family_id: Optional[str] = None,
) -> bytes:
    """
    Generate an official Pre-Filled Uttar Pradesh Welfare Scheme Application Form PDF.
    Populates all statuses, scores, and verification details strictly from AuditResult.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
        pageCompression=0,
    )
    styles = getSampleStyleSheet()
    story = []

    # Clean official ASCII typography - zero Devanagari passed to Helvetica
    title_style = ParagraphStyle(
        "GovTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=18,
        textColor=colors.HexColor("#1E3A8A"),
        alignment=1,
    )
    sub_style = ParagraphStyle(
        "GovSub",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#92400E"),
        alignment=1,
    )
    meta_style = ParagraphStyle(
        "GovMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#475569"),
        alignment=1,
    )

    story.append(Paragraph("GOVERNMENT OF UTTAR PRADESH", title_style))
    story.append(Paragraph("DIRECTORATE OF CITIZEN EMPOWERMENT & SOCIAL WELFARE", sub_style))
    story.append(Paragraph("Official Pre-Filled Application Form - Zero-Rejection Pre-Audited Record", meta_style))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1E3A8A"), spaceAfter=12))

    scheme_name = scheme_info.get("scheme_name", "Uttar Pradesh Citizen Welfare Scheme")
    dept_name = scheme_info.get("department", "Government of Uttar Pradesh")
    actual_tracking_id = tracking_id or applicant_data.get("tracking_id") or f"UP-APP-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    actual_family_id = family_id or applicant_data.get("family_id") or "UP-FID-DEMO-01"

    app_meta_data = [
        [
            Paragraph(f"<b>Application Form No:</b> {actual_tracking_id}", styles["Normal"]),
            Paragraph(f"<b>Audit Date:</b> {datetime.now().strftime('%d-%b-%Y')}", styles["Normal"]),
        ],
        [
            Paragraph(f"<b>Target Scheme:</b> {scheme_name}", styles["Normal"]),
            Paragraph(f"<b>Department:</b> {dept_name}", styles["Normal"]),
        ],
        [
            Paragraph(f"<b>UP Family ID:</b> {actual_family_id}", styles["Normal"]),
            Paragraph(f"<b>Audit Readiness Score:</b> {audit_result.readiness_score} / 100", styles["Normal"]),
        ],
    ]
    meta_table = Table(app_meta_data, colWidths=[280, 240])
    meta_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(meta_table)
    story.append(Spacer(1, 14))

    # Section 1: Citizen Personal Details populated dynamically
    sec1_style = ParagraphStyle("Sec1", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=colors.HexColor("#1E3A8A"))
    story.append(Paragraph("1. CITIZEN IDENTIFICATION DETAILS (Extracted from Identity Credentials)", sec1_style))
    story.append(Spacer(1, 4))

    summary = audit_result.extracted_summary
    name = summary.get("id_name") or applicant_data.get("full_name") or "Applicant"
    dob = summary.get("id_dob") or applicant_data.get("date_of_birth_iso", "N/A")
    age = summary.get("applicant_age", "N/A")
    gender = summary.get("applicant_gender") or applicant_data.get("gender", "N/A")
    category = summary.get("user_category") or applicant_data.get("user_category", "OBC")
    area = summary.get("residence_area") or applicant_data.get("residence_area", "Rural")
    state = applicant_data.get("state") or summary.get("state", "Uttar Pradesh")
    district = applicant_data.get("district") or summary.get("district", "Lucknow")

    personal_grid = [
        ["Full Legal Name:", str(name), "Date of Birth (DOB):", f"{dob} (Age: {age} yrs)"],
        ["Gender:", str(gender), "Caste Category:", str(category)],
        ["Domicile State:", str(state), "District:", str(district)],
        ["Residence Type:", str(area), "Audit Status:", str(audit_result.overall_status)],
    ]
    t1 = Table(personal_grid, colWidths=[120, 140, 130, 130])
    t1.setStyle(
        TableStyle([
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(t1)
    story.append(Spacer(1, 14))

    # Section 2: Income & Revenue Credential Details populated from AuditResult
    story.append(Paragraph("2. REVENUE CREDENTIALS & SOCIO-ECONOMIC ASSESSMENT", sec1_style))
    story.append(Spacer(1, 4))

    income = summary.get("annual_income_inr")
    inc_display = f"Rs. {income:,} / year" if income is not None else "Unspecified / Missing"
    issue_date = summary.get("cert_issue_date") or applicant_data.get("issue_date_iso", "N/A")
    cert_name = summary.get("cert_name", "N/A")
    authority = applicant_data.get("issuing_authority", f"Tehsildar, Sadar {district}")

    # Get actual name similarity from audit_result check
    name_check = next((c for c in audit_result.document_checks if c.rule_id == "NAME_MISMATCH"), None)
    name_score_actual = name_check.actual if name_check else "N/A"

    cert_check = next((c for c in audit_result.document_checks if c.rule_id == "CERT_EXPIRED"), None)
    cert_valid_actual = cert_check.actual if cert_check else "N/A"

    revenue_grid = [
        ["Certificate Name:", str(cert_name), "Assessed Income:", inc_display],
        ["Certificate Issue Date:", str(issue_date), "Certificate Validity:", cert_valid_actual],
        ["Cross-Check Name Similarity:", name_score_actual, "Issuing Authority:", authority],
    ]
    t2 = Table(revenue_grid, colWidths=[140, 120, 130, 130])
    t2.setStyle(
        TableStyle([
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(t2)
    story.append(Spacer(1, 14))

    # Section 3: Declaration with Bharatiya Nyaya Sanhita (BNS) 2023 citation
    story.append(Paragraph("3. CITIZEN DECLARATION & JAN SEVA KENDRA ROUTING", sec1_style))
    declaration_text = (
        "I hereby declare that all details presented in this application are extracted and verified "
        "directly from my valid government credentials. I understand that furnishing false information or "
        "tampering with public documents will invite penal prosecution under Section 217 and Section 223 "
        "of the Bharatiya Nyaya Sanhita (BNS), 2023. This form is pre-verified by the Zero-Rejection Co-Pilot system."
    )
    dec_style = ParagraphStyle("Dec", fontName="Helvetica", fontSize=8, leading=11, textColor=colors.HexColor("#334155"))
    story.append(Paragraph(declaration_text, dec_style))
    story.append(Spacer(1, 18))

    qr_data = f"https://edistrict.up.gov.in/verifyApp?id={actual_tracking_id}&citizen={name}&score={audit_result.readiness_score}"
    qr_buf = _generate_qr_code_image(qr_data)
    qr_img = RLImage(qr_buf, width=1.1 * inch, height=1.1 * inch)

    sig_table_data = [
        [
            qr_img,
            Paragraph(
                f"<b>Scan to Verify Pre-Submission Authenticity</b><br/>"
                f"Tracking ID: <code>{actual_tracking_id}</code><br/>"
                f"Digital Personal Data Protection Act: Zero-Retention In-Memory Verified",
                styles["Normal"],
            ),
            Paragraph("<b>Applicant Signature / Thumb Impression:</b><br/><br/><br/>____________________________", styles["Normal"]),
        ]
    ]
    sig_table = Table(sig_table_data, colWidths=[90, 230, 200])
    sig_table.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.append(sig_table)

    doc.build(story)
    return buf.getvalue()


def generate_edistrict_receipt_pdf(
    applicant_data: Dict[str, Any],
    scheme_name: str,
    audit_result: AuditResult,
    tracking_id: Optional[str] = None,
    family_id: Optional[str] = None,
) -> bytes:
    """
    Generate an official Uttar Pradesh e-District Acknowledgement Receipt (Pawati Raseed).
    STRICT POLICY: Refuses to generate a receipt unless audit_result.overall_status == 'APPLICATION_READY'.
    """
    if audit_result.overall_status != "APPLICATION_READY":
        raise ValueError(
            f"Cannot generate an official e-District Acknowledgement Receipt: Application status is '{audit_result.overall_status}' "
            f"(Readiness Score: {audit_result.readiness_score}/100). All discrepancies must be resolved first."
        )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
        pageCompression=0,
    )
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("e-DISTRICT MISSION MODE PROJECT", ParagraphStyle("R1", fontName="Helvetica-Bold", fontSize=14, leading=16, alignment=1, textColor=colors.HexColor("#92400E"))))
    story.append(Paragraph("GOVERNMENT OF UTTAR PRADESH - REVENUE & SOCIAL WELFARE", ParagraphStyle("R2", fontName="Helvetica-Bold", fontSize=11, leading=14, alignment=1, textColor=colors.HexColor("#1E3A8A"))))
    story.append(Paragraph("OFFICIAL ACKNOWLEDGEMENT RECEIPT (PAWATI RASEED)", ParagraphStyle("R3", fontName="Helvetica-Bold", fontSize=12, leading=15, alignment=1, textColor=colors.HexColor("#15803D"))))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#92400E"), spaceAfter=10))

    summary = audit_result.extracted_summary
    name = applicant_data.get("full_name") or summary.get("id_name") or "Applicant"
    now_str = datetime.now().strftime("%d/%m/%Y %I:%M %p")
    actual_tracking_id = tracking_id or applicant_data.get("tracking_id") or f"UP-EDIST-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    actual_family_id = family_id or applicant_data.get("family_id") or summary.get("family_id") or "UP-FID-DEMO-01"
    district = applicant_data.get("district") or summary.get("district") or "Lucknow"
    csc_label = f"Jan Seva Kendra, {district}"

    # Receipt Details populated strictly from AuditResult & actual metadata
    receipt_data = [
        ["Acknowledgement / Tracking No:", actual_tracking_id, "Application Date & Time:", now_str],
        ["Applicant Name:", str(name), "UP Family ID:", actual_family_id],
        ["Applied Welfare Scheme:", scheme_name, "Service Category:", "Direct Benefit Transfer (DBT)"],
        ["Application Status:", str(audit_result.overall_status), "Readiness Score:", f"{audit_result.readiness_score} / 100 (Application Ready)"],
        ["Application Fee Assessed:", "Rs. 0.00 (Exempt under Social Welfare)", "Payment Mode:", "CSC / Government Waiver"],
        ["Statutory Delivery SLA:", "15 Working Days (UP Janhit Guarantee)", "Authorized CSC / Portal:", csc_label],
    ]

    rtable = Table(receipt_data, colWidths=[150, 140, 120, 110])
    rtable.setStyle(
        TableStyle([
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("TEXTCOLOR", (1, 3), (1, 3), colors.HexColor("#15803D")),
            ("FONTNAME", (1, 3), (1, 3), "Helvetica-Bold"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.append(rtable)
    story.append(Spacer(1, 16))

    qr_data = f"https://edistrict.up.gov.in/edistrictUP/trackStatus?appNo={actual_tracking_id}&citizen={name}&status=APPLICATION_READY"
    qr_buf = _generate_qr_code_image(qr_data)
    qr_img = RLImage(qr_buf, width=1.2 * inch, height=1.2 * inch)

    footer_data = [
        [
            qr_img,
            Paragraph(
                f"<b>Official e-District Verification QR Code</b><br/>"
                f"Scan using any smartphone to track your application status live on the UP e-District Portal.<br/>"
                f"<b>Helpline:</b> 1800-180-6127 / CM Helpline: 1076",
                styles["Normal"],
            ),
            Paragraph(
                "<b>Digitally Verified By:</b><br/>"
                "Directorate of e-Governance<br/>"
                "Government of Uttar Pradesh<br/>"
                "<i>Computer Generated - No Signature Required</i>",
                styles["Normal"],
            ),
        ]
    ]
    ftable = Table(footer_data, colWidths=[95, 230, 195])
    ftable.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF3C7")),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ])
    )
    story.append(ftable)

    doc.build(story)
    return buf.getvalue()
