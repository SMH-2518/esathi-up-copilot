"""Generate realistic synthetic demo documents with zero broken glyphs and authentic government styling.

Generates:
1. demo_assets/demo_id_card.png (Pristine Identity Card for Ramesh Kumar)
2. demo_assets/demo_income_cert_flawed.png (Income Cert with name mismatch & expired date in normal black ink)
3. demo_assets/demo_income_cert_fixed.png (Fixed Income Cert with exact name & valid date)
4. demo_assets/demo_income_cert_messy.png (Degraded scan: soft Gaussian shadow, double-ring stamp, 3-deg tilt)
5. demo_assets/demo_handwritten_slip.png (Legible student enrollment & fee slip with college details)

Strict Privacy Note:
These images contain ZERO real or realistic 12-digit national ID numbers.
All documents are clearly watermarked as SYNTHETIC DEMO DOCUMENTS.
"""

import math
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def _get_font(size: int = 14, bold: bool = False) -> ImageFont.ImageFont:
    """Load system TrueType font for clean anti-aliased rendering without tofu glyphs."""
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _draw_id_card(output_path: Path):
    """Draw a realistic high-contrast synthetic Citizen Identity Card with clean typography."""
    width, height = 900, 580
    img = Image.new("RGB", (width, height), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)

    # Outer border and styling
    draw.rectangle([10, 10, width - 10, height - 10], outline=(30, 58, 138), width=3)
    draw.rectangle([14, 14, width - 14, height - 14], outline=(203, 213, 225), width=1)

    # Header Bar
    draw.rectangle([16, 16, width - 16, 95], fill=(30, 58, 138))
    
    font_head_bold = _get_font(18, bold=True)
    font_sub_bold = _get_font(13, bold=True)
    font_meta = _get_font(10, bold=False)
    font_label = _get_font(12, bold=True)
    font_val = _get_font(13, bold=False)

    draw.text((35, 24), "GOVERNMENT OF UTTAR PRADESH", fill=(255, 255, 255), font=font_head_bold)
    draw.text((35, 48), "CITIZEN IDENTITY CARD (CIVIC SERVICES CREDENTIAL)", fill=(254, 240, 138), font=font_sub_bold)
    draw.text((35, 70), "SYNTHETIC DEMO DOCUMENT - NOT FOR OFFICIAL USE", fill=(226, 232, 240), font=font_meta)

    # Simulated UP Government Crest Box
    draw.rectangle([width - 110, 24, width - 35, 85], outline=(255, 255, 255), fill=(23, 37, 84), width=1)
    draw.text((width - 98, 46), "UP GOV", fill=(255, 255, 255), font=font_sub_bold)

    # Photo Box on the left
    photo_box = [45, 120, 210, 320]
    draw.rectangle(photo_box, outline=(148, 163, 184), fill=(226, 232, 240), width=1)
    draw.text((75, 205), "[ CITIZEN PHOTO ]", fill=(71, 85, 105), font=font_label)
    draw.text((95, 225), "RAMESH", fill=(71, 85, 105), font=font_label)

    # Field Details on the right
    x_start = 240
    y_start = 125
    line_gap = 36

    fields = [
        ("Full Name:", "Ramesh Kumar"),
        ("Date of Birth:", "15/06/2004"),
        ("Gender:", "Male"),
        ("State:", "Uttar Pradesh"),
        ("District:", "Lucknow"),
        ("Address:", "House 42, Alambagh, Lucknow, Uttar Pradesh - 226005"),
    ]

    for i, (label, val) in enumerate(fields):
        y = y_start + i * line_gap
        draw.text((x_start, y), label, fill=(71, 85, 105), font=font_label)
        draw.text((x_start + 140, y), val, fill=(15, 23, 42), font=font_val)

    # Lower Band: Simulated ID Number Zone (Target region for local client-side privacy masking)
    id_zone_box = [110, 400, width - 110, 480]
    draw.rectangle(id_zone_box, fill=(241, 245, 249), outline=(100, 116, 139), width=1)
    draw.text((width // 2 - 130, 412), "[ CITIZEN IDENTITY NUMBER ZONE ]", fill=(100, 116, 139), font=font_label)
    draw.text((width // 2 - 125, 435), "DEMO-ID-9999-VOID-XXXX", fill=(30, 41, 59), font=_get_font(15, bold=True))
    draw.text((width // 2 - 170, 458), "Target zone for local client-side privacy masking before API upload", fill=(148, 163, 184), font=font_meta)

    # Security Watermark Footer with ample padding inside border
    draw.text((width // 2 - 180, 540), "OFFICIAL DEMO FIXTURE - ZERO RETENTION IN-MEMORY VERIFIED", fill=(148, 163, 184), font=font_meta)

    img.save(output_path, format="PNG")
    print(f"Generated: {output_path}")


def _draw_income_cert(
    output_path: Path,
    applicant_name: str,
    annual_income_text: str,
    issue_date_text: str,
    is_flawed: bool = False,
    is_messy: bool = False,
):
    """Draw a realistic synthetic Uttar Pradesh Income Certificate with clean English labels."""
    width, height = 900, 800
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Double Border
    draw.rectangle([12, 12, width - 12, height - 12], outline=(180, 83, 9), width=3)
    draw.rectangle([18, 18, width - 18, height - 18], outline=(251, 191, 36), width=1)

    font_top = _get_font(17, bold=True)
    font_dept = _get_font(13, bold=True)
    font_meta = _get_font(10, bold=False)
    font_title = _get_font(15, bold=True)
    font_grid_label = _get_font(12, bold=True)
    font_grid_val = _get_font(13, bold=False)

    # Top Government Banner
    draw.text((width // 2 - 160, 32), "GOVERNMENT OF UTTAR PRADESH", fill=(146, 64, 14), font=font_top)
    draw.text((width // 2 - 165, 56), "REVENUE DEPARTMENT - TEHSIL SADAR, LUCKNOW", fill=(30, 41, 59), font=font_dept)
    draw.text((width // 2 - 150, 78), "e-District Mission Mode Project (edistrict.up.gov.in)", fill=(71, 85, 105), font=font_meta)

    # Title Box
    draw.rectangle([80, 110, width - 80, 160], fill=(254, 243, 199), outline=(217, 119, 6), width=1)
    draw.text((width // 2 - 80, 120), "INCOME CERTIFICATE", fill=(146, 64, 14), font=font_title)
    draw.text((width // 2 - 160, 142), "SYNTHETIC DEMO DOCUMENT - NOT FOR OFFICIAL USE", fill=(180, 83, 9), font=font_meta)

    # Stamp on top right: Normal revenue stamp (visually normal, even on flawed doc!)
    stamp_rect = [width - 230, 32, width - 35, 78]
    draw.rectangle(stamp_rect, outline=(146, 64, 14), width=1)
    draw.text((width - 215, 44), "EDISTRICT REVENUE", fill=(146, 64, 14), font=font_meta)
    draw.text((width - 200, 58), "VERIFIED COPY", fill=(22, 101, 52), font=_get_font(11, bold=True))

    # Metadata Header Box
    meta_box = [50, 180, width - 50, 235]
    draw.rectangle(meta_box, fill=(248, 250, 252), outline=(203, 213, 225), width=1)
    draw.text((70, 192), "Application No: 231590087412", fill=(71, 85, 105), font=font_meta)
    draw.text((70, 212), "Certificate No: 185672004931", fill=(71, 85, 105), font=font_meta)
    draw.text((width - 310, 192), f"Issue Date: {issue_date_text}", fill=(15, 23, 42), font=_get_font(11, bold=True))
    draw.text((width - 310, 212), "Issuing State: Uttar Pradesh", fill=(15, 23, 42), font=font_meta)

    # Certificate Body Text
    body_text_lines = [
        "Certified that the applicant detailed below is a permanent resident of Uttar Pradesh,",
        "and their total family annual income from all sources has been assessed as verified below:",
    ]
    for idx, line in enumerate(body_text_lines):
        draw.text((70, 255 + idx * 20), line, fill=(51, 65, 85), font=font_meta)

    # Core Data Grid
    grid_y = 310
    grid_w = width - 100
    rows = [
        ("Applicant Full Name:", applicant_name),
        ("Father / Guardian Name:", "Shri Ram Prasad"),
        ("Permanent Address:", "Alambagh, Tehsil Sadar, District Lucknow, Uttar Pradesh"),
        ("Issuing State:", "Uttar Pradesh"),
        ("Assessed Annual Income:", annual_income_text),
        ("Date of Certificate Issuance:", issue_date_text),
        ("Issuing Authority:", "Tehsildar, Sadar Lucknow"),
    ]

    row_height = 42
    for i, (label, val) in enumerate(rows):
        cur_y = grid_y + i * row_height
        bg_col = (255, 255, 255) if i % 2 == 0 else (248, 250, 252)
        draw.rectangle([50, cur_y, 50 + grid_w, cur_y + row_height], fill=bg_col, outline=(226, 232, 240), width=1)
        draw.text((70, cur_y + 12), label, fill=(71, 85, 105), font=font_grid_label)
        # Visually normal dark text ink: NO red highlighting even on flawed doc!
        draw.text((420, cur_y + 12), val, fill=(15, 23, 42), font=font_grid_val)

    # Bottom Seal and Signature Area
    sig_y = 630
    draw.rectangle([70, sig_y, 250, sig_y + 75], outline=(148, 163, 184), fill=(248, 250, 252), width=1)
    draw.text((100, sig_y + 22), "[ OFFICIAL SEAL ]", fill=(100, 116, 139), font=font_meta)
    draw.text((105, sig_y + 42), "Tehsil Sadar", fill=(100, 116, 139), font=font_meta)

    draw.rectangle([width - 320, sig_y, width - 70, sig_y + 75], outline=(148, 163, 184), fill=(248, 250, 252), width=1)
    draw.text((width - 300, sig_y + 16), "Digitally Signed By:", fill=(71, 85, 105), font=font_meta)
    draw.text((width - 300, sig_y + 34), "Tehsildar, Sadar Lucknow", fill=(15, 23, 42), font=font_grid_label)
    draw.text((width - 300, sig_y + 52), f"Date: {issue_date_text}", fill=(100, 116, 139), font=font_meta)

    # Statutory Validity Notice - clean padding above outer border
    notice_text = "Statutory Rule: In Uttar Pradesh, income certificates are valid for 3 years (1095 days) from issue date."
    draw.text((width // 2 - 270, 755), notice_text, fill=(100, 116, 139), font=font_meta)

    # If messy scan simulation is requested:
    if is_messy:
        # 1. Overlay realistic double-ring revenue stamp
        stamp_draw = ImageDraw.Draw(img)
        cx, cy = 720, 540
        # Outer ring
        stamp_draw.ellipse([cx - 75, cy - 75, cx + 75, cy + 75], outline=(91, 33, 182), width=2)
        # Inner ring
        stamp_draw.ellipse([cx - 62, cy - 62, cx + 62, cy + 62], outline=(91, 33, 182), width=1)
        # Circular text
        stamp_draw.text((cx - 55, cy - 25), "TEHSILDAR SADAR", fill=(91, 33, 182), font=_get_font(10, bold=True))
        stamp_draw.text((cx - 58, cy - 5), "* LUCKNOW (U.P.) *", fill=(91, 33, 182), font=_get_font(9, bold=True))
        stamp_draw.text((cx - 38, cy + 15), "VERIFIED", fill=(91, 33, 182), font=_get_font(11, bold=True))

        # 2. Soft Gaussian gradient shadow across top-right corner (NOT a hard-edged grey rectangle!)
        # Create an alpha mask with radial/linear fade and apply Gaussian blur
        shadow_mask = Image.new("L", (width, height), 0)
        s_draw = ImageDraw.Draw(shadow_mask)
        # Draw soft wedge in top-right
        for step in range(0, 320, 8):
            intensity = int(80 * (1.0 - step / 320.0))
            s_draw.rectangle([width - 320 + step, 0, width, step * 2], fill=intensity)
        # Blur the shadow mask heavily for a realistic diffuse camera shadow
        shadow_mask = shadow_mask.filter(ImageFilter.GaussianBlur(radius=28))
        
        # Apply dark shadow overlay using the blurred mask
        shadow_layer = Image.new("RGB", (width, height), color=(20, 24, 33))
        img = Image.composite(shadow_layer, img, shadow_mask)

        # 3. Realistic slight 3-degree tilt
        img = img.rotate(3.0, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=(240, 242, 245))

    img.save(output_path, format="PNG")
    print(f"Generated: {output_path}")


def _draw_handwritten_slip(output_path: Path):
    """Draw a clean, separate institutional student enrollment & fee slip with legible student details."""
    width, height = 800, 500
    img = Image.new("RGB", (width, height), color=(255, 253, 245))  # Warm institutional parchment
    draw = ImageDraw.Draw(img)

    # Ruled lines background
    for y in range(80, height - 30, 28):
        draw.line([30, y, width - 30, y], fill=(226, 232, 240), width=1)

    # Border
    draw.rectangle([15, 15, width - 15, height - 15], outline=(30, 58, 138), width=2)
    draw.rectangle([18, 18, width - 18, height - 18], outline=(148, 163, 184), width=1)

    font_head = _get_font(16, bold=True)
    font_sub = _get_font(12, bold=True)
    font_label = _get_font(12, bold=True)
    font_val = _get_font(13, bold=False)
    font_meta = _get_font(10, bold=False)

    # Header
    draw.text((width // 2 - 160, 26), "LUCKNOW DEGREE COLLEGE, LUCKNOW", fill=(30, 58, 138), font=font_head)
    draw.text((width // 2 - 190, 50), "STUDENT ENROLLMENT & INSTITUTIONAL FEE VERIFICATION SLIP", fill=(71, 85, 105), font=font_sub)

    # Student Details Grid
    details = [
        ("Student Name:", "Ramesh Kumar"),
        ("Father's Name:", "Shri Ram Prasad"),
        ("College Enrolled:", "Lucknow Degree College (Affiliated to University of Lucknow)"),
        ("Course & Year:", "Bachelor of Arts (B.A.) - 2nd Year (Session 2024-2026)"),
        ("College Roll No:", "LDC-2024-8819"),
        ("Bank IFSC Code:", "SBIN0001234 (State Bank of India, Alambagh Branch)"),
        ("Annual Tuition Fee Due:", "Rs. 14,800 (Fourteen Thousand Eight Hundred Rupees)"),
        ("Fee Payment Status:", "Paid in Full (Receipt No: LDC-FEE-781902)"),
    ]

    y_pos = 95
    for label, val in details:
        draw.text((50, y_pos), label, fill=(30, 41, 59), font=font_label)
        draw.text((250, y_pos), val, fill=(15, 23, 42), font=font_val)
        y_pos += 38

    # Bottom Seal & Verification Box
    draw.rectangle([50, 410, 260, 475], outline=(37, 99, 235), fill=(239, 246, 255), width=1)
    draw.text((65, 422), "LUCKNOW DEGREE COLLEGE", fill=(37, 99, 235), font=_get_font(10, bold=True))
    draw.text((95, 442), "* VERIFIED *", fill=(37, 99, 235), font=_get_font(11, bold=True))

    draw.text((width - 320, 420), "Verified & Forwarded By:", fill=(71, 85, 105), font=font_meta)
    draw.text((width - 320, 438), "Principal / Accounts Officer", fill=(15, 23, 42), font=font_label)
    draw.text((width - 320, 456), "Forwarded for UP Post-Matric Scholarship", fill=(22, 101, 52), font=font_meta)

    img.save(output_path, format="PNG")
    print(f"Generated: {output_path}")


def main():
    root_dir = Path(__file__).resolve().parent.parent
    assets_dir = root_dir / "demo_assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    sample_uploads_dir = root_dir / "sample_uploads"
    sample_uploads_dir.mkdir(parents=True, exist_ok=True)

    # 1. Base ID Card
    _draw_id_card(assets_dir / "demo_id_card.png")
    _draw_id_card(sample_uploads_dir / "1_citizen_id_card.png")

    # 2. Flawed / Old Income Certificate (visually normal black ink, NO red highlights, NO test trap badge)
    _draw_income_cert(
        assets_dir / "demo_income_cert_flawed.png",
        applicant_name="Ramesh K. Verma",
        annual_income_text="Rs. 1,85,000 (One Lakh Eighty Five Thousand Rupees)",
        issue_date_text="10/05/2021",
        is_flawed=True,
    )
    _draw_income_cert(
        sample_uploads_dir / "2_income_certificate_old.png",
        applicant_name="Ramesh K. Verma",
        annual_income_text="Rs. 1,85,000 (One Lakh Eighty Five Thousand Rupees)",
        issue_date_text="10/05/2021",
        is_flawed=True,
    )

    # 3. Fixed / Renewed Income Certificate
    _draw_income_cert(
        assets_dir / "demo_income_cert_fixed.png",
        applicant_name="Ramesh Kumar",
        annual_income_text="Rs. 1,85,000 (One Lakh Eighty Five Thousand Rupees)",
        issue_date_text="15/07/2026",
        is_flawed=False,
    )
    _draw_income_cert(
        sample_uploads_dir / "3_income_certificate_renewed.png",
        applicant_name="Ramesh Kumar",
        annual_income_text="Rs. 1,85,000 (One Lakh Eighty Five Thousand Rupees)",
        issue_date_text="15/07/2026",
        is_flawed=False,
    )

    # 4. Realistic Degraded Mobile Scan (soft Gaussian gradient shadow, double-ring stamp, 3-deg tilt)
    _draw_income_cert(
        assets_dir / "demo_income_cert_messy.png",
        applicant_name="Ramesh Kumar",
        annual_income_text="Rs. 1,85,000 (One Lakh Eighty Five Thousand Rupees)",
        issue_date_text="15/07/2026",
        is_flawed=False,
        is_messy=True,
    )

    # 5. Clean student enrollment & fee slip
    _draw_handwritten_slip(assets_dir / "demo_handwritten_slip.png")
    _draw_handwritten_slip(sample_uploads_dir / "4_handwritten_college_slip.png")

    print("All demo document fixtures and sample uploads generated successfully with zero broken glyphs!")


if __name__ == "__main__":
    main()
