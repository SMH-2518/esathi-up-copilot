"""Generate 5 Official-Order Bilingual Specimen Document Kits inside `demo_kits/`.

Uses PyMuPDF (`fitz.Story`) with bundled `assets/fonts/NotoSansDevanagari-Regular.ttf`
rendered to crisp 200-DPI PNGs, complete with diagonal `SPECIMEN — HACKATHON DEMO ONLY`
watermark and zero real/fictional 12-digit Aadhaar numbers (`[Aadhaar Redacted]`).
"""

from __future__ import annotations

from datetime import date, timedelta
import html as html_lib
import io
from pathlib import Path
from typing import Dict, List, Tuple

import fitz

ROOT = Path(__file__).resolve().parent.parent
FONT_PATH = ROOT / "assets" / "fonts" / "NotoSansDevanagari-Regular.ttf"
KITS_DIR = ROOT / "demo_kits"


def _render_specimen_png(
    out_path: Path,
    title_hi: str,
    title_en: str,
    subtitle_en: str,
    accent_hex: str,
    rows: List[Tuple[str, str]],
    footer_note: str = "",
) -> Path:
    """Render a crisp 200-DPI bilingual PNG document via PyMuPDF HarfBuzz Story + diagonal watermark."""
    arch = fitz.Archive()
    font_css = ""
    font_fam = "sans-serif"
    if FONT_PATH.exists():
        arch.add(FONT_PATH.read_bytes(), FONT_PATH.name)
        font_css = f"@font-face {{ font-family: 'DevaSpec'; src: url('{FONT_PATH.name}'); }}"
        font_fam = "'DevaSpec', sans-serif"

    rows_html = "".join(
        f"<tr><td class='k'>{html_lib.escape(k)}</td><td class='v'>{html_lib.escape(v)}</td></tr>"
        for k, v in rows
    )

    css = f"""
    {font_css}
    @page {{ size: 620pt 430pt; margin: 22pt; }}
    body {{ font-family: {font_fam}; font-size: 10pt; color: #0F172A; line-height: 1.35; }}
    .card {{ border: 2pt solid {accent_hex}; border-radius: 6pt; padding: 14pt; background: #FFFFFF; }}
    .hdr {{ border-bottom: 1.5pt solid {accent_hex}; padding-bottom: 8pt; margin-bottom: 10pt; text-align: center; }}
    .gov {{ font-size: 11pt; font-weight: bold; color: {accent_hex}; }}
    .title-hi {{ font-size: 13pt; font-weight: bold; color: #111827; margin-top: 2pt; }}
    .title-en {{ font-size: 11pt; font-weight: bold; color: #1E293B; }}
    .sub {{ font-size: 8.5pt; color: #475569; margin-top: 2pt; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 6pt; }}
    td {{ border: 0.7pt solid #CBD5E1; padding: 5.5pt 8pt; vertical-align: top; }}
    td.k {{ width: 38%; background: #F8FAFC; font-weight: bold; color: #334155; }}
    td.v {{ width: 62%; font-weight: bold; color: #0F172A; }}
    .ftr {{ margin-top: 10pt; font-size: 8.5pt; color: #475569; border-top: 0.7pt dashed #94A3B8; padding-top: 6pt; }}
    """

    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'></head><body>"
        "<div class='card'>"
        "<div class='hdr'>"
        "<div class='gov'>उत्तर प्रदेश शासन | GOVERNMENT OF UTTAR PRADESH</div>"
        f"<div class='title-hi'>{html_lib.escape(title_hi)}</div>"
        f"<div class='title-en'>{html_lib.escape(title_en)}</div>"
        f"<div class='sub'>{html_lib.escape(subtitle_en)}</div>"
        "</div>"
        f"<table>{rows_html}</table>"
        + (f"<div class='ftr'>{html_lib.escape(footer_note)}</div>" if footer_note else "")
        + "</div></body></html>"
    )

    story = fitz.Story(html=html, user_css=css, archive=arch)
    buf = io.BytesIO()
    writer = fitz.DocumentWriter(buf)
    box = fitz.Rect(0, 0, 620, 430)
    dev = writer.begin_page(box)
    story.place(box + (18, 18, -18, -18))
    story.draw(dev, None)
    writer.end_page()
    writer.close()

    doc = fitz.open(stream=buf.getvalue(), filetype="pdf")
    page = doc[0]
    # Soft translucent watermark placed BEHIND foreground text so both humans and OCR read cleanly
    mat = fitz.Matrix(-25)
    page.insert_text(
        fitz.Point(90, 320),
        "SPECIMEN - HACKATHON DEMO ONLY",
        fontsize=24,
        fontname="helv",
        color=(0.88, 0.72, 0.72),
        morph=(fitz.Point(310, 215), mat),
        overlay=False,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pix = page.get_pixmap(dpi=200)
    pix.save(str(out_path))
    doc.close()
    return out_path


def generate_all_demo_kits() -> Dict[str, List[str]]:
    today = date.today()
    iso_30d = (today - timedelta(days=30)).isoformat()
    iso_60d = (today - timedelta(days=60)).isoformat()
    iso_25d = (today - timedelta(days=25)).isoformat()
    iso_20d = (today - timedelta(days=20)).isoformat()

    created: Dict[str, List[str]] = {}

    # 1. Ramesh Kumar (Lucknow Urban OBC - OBC Scholarship)
    k1 = KITS_DIR / "01_ramesh_kumar_obc_scholarship"
    created["01_ramesh_kumar_obc_scholarship"] = [
        str(_render_specimen_png(
            k1 / "01_identity_card.png",
            "नागरिक पहचान पत्र (नमूना)",
            "Citizen Identity Card",
            "UP Family ID: UP-FID-2026-881942 | Privacy Masked Specimen",
            "#1E3A8A",
            [
                ("Full Name / पूरा नाम", "Ramesh Kumar"),
                ("Father's Name / पिता का नाम", "Ram Prasad"),
                ("Date of Birth / जन्म तिथि", "2004-05-14"),
                ("Gender / लिंग", "Male"),
                ("District / जनपद", "Lucknow"),
                ("State / राज्य", "Uttar Pradesh"),
                ("Identity Ref / पहचान संदर्भ", "[Aadhaar Redacted]"),
            ],
            "Zero-Retention Citizen Privacy Compliant — Aadhaar digits redacted.",
        )),
        str(_render_specimen_png(
            k1 / "02_income_cert_BROKEN.png",
            "आय प्रमाण पत्र (अमान्य / त्रुटिपूर्ण नमूना)",
            "UP e-District Income Certificate (REJECTION TEST)",
            "Department of Revenue, Government of Uttar Pradesh",
            "#B91C1C",
            [
                ("Application No / आवेदन संख्या", "261570010099111"),
                ("Certificate No / प्रमाण पत्र क्रमांक", "UP-INC-2021-ERR01"),
                ("Applicant Name / आवेदक का नाम", "Ramesh Kr"),
                ("Father's Name / पिता का नाम", "Ram Prasad"),
                ("Address / पता", "Alambagh, Tehsil Sadar, District Lucknow, Uttar Pradesh"),
                ("Annual Family Income / वार्षिक आय", "245000 INR"),
                ("Issue Date / जारी दिनांक", "2021-01-10"),
                ("Issuing Authority / जारीकर्ता", "Tehsildar, Sadar Lucknow"),
            ],
            "Intentional Rejection Specimen: Name Mismatch ('Ramesh Kr'), Income Rs 2,45,000 > Rs 2,00,000, and Expired (>1095 days).",
        )),
        str(_render_specimen_png(
            k1 / "02_income_cert_VALID.png",
            "उत्तर प्रदेश ई-डिस्ट्रिक्ट आय प्रमाण पत्र",
            "UP e-District Income Certificate",
            "Department of Revenue, Government of Uttar Pradesh",
            "#15803D",
            [
                ("Application No / आवेदन संख्या", "261570010088194"),
                ("Certificate No / प्रमाण पत्र क्रमांक", "UP-INC-LKO-2026-8819"),
                ("Applicant Name / आवेदक का नाम", "Ramesh Kumar"),
                ("Father's Name / पिता का नाम", "Ram Prasad"),
                ("Address / पता", "Alambagh Ward 12, Urban, Tehsil Sadar, District Lucknow, Uttar Pradesh"),
                ("Annual Family Income / वार्षिक आय", "185000 INR"),
                ("Issue Date / जारी दिनांक", iso_30d),
                ("Issuing Authority / जारीकर्ता", "Tehsildar, Sadar Lucknow"),
            ],
            "Valid e-District Revenue Credential (Within 1095-day statutory validity).",
        )),
        str(_render_specimen_png(
            k1 / "03_caste_cert_obc.png",
            "उत्तर प्रदेश ई-डिस्ट्रिक्ट जाति प्रमाण पत्र (OBC)",
            "UP e-District Caste Certificate (Other Backward Class)",
            "Office of the Tehsildar, Lucknow, Uttar Pradesh",
            "#1E3A8A",
            [
                ("Certificate No / प्रमाण पत्र क्रमांक", "UP-CST-LKO-2026-4410"),
                ("Applicant Name / आवेदक का नाम", "Ramesh Kumar"),
                ("Father's Name / पिता का नाम", "Ram Prasad"),
                ("Caste Category / श्रेणी", "OBC (Other Backward Class)"),
                ("Sub-Caste / उपजाति", "Kushwaha"),
                ("District & State", "Lucknow, Uttar Pradesh"),
                ("Issue Date / जारी दिनांक", iso_60d),
                ("Issuing Authority", "Tehsildar, Sadar Lucknow"),
            ],
        )),
        str(_render_specimen_png(
            k1 / "04_marksheet_btech.png",
            "गत परीक्षा अंकपत्र (बी.टेक द्वितीय वर्ष)",
            "Previous Qualifying Examination Marksheet",
            "Dr. A.P.J. Abdul Kalam Technical University (AKTU), Lucknow, UP",
            "#1E3A8A",
            [
                ("Student Name / छात्र का नाम", "Ramesh Kumar"),
                ("Father's Name / पिता का नाम", "Ram Prasad"),
                ("Institution / विश्वविद्यालय", "Dr. APJ Abdul Kalam Technical University Lucknow"),
                ("Course & Year / पाठ्यक्रम", "B.Tech 2nd Year (Computer Science)"),
                ("Result Status / परीक्षाफल", "Passed"),
                ("Academic Session", "2025-26"),
            ],
        )),
        str(_render_specimen_png(
            k1 / "05_fee_receipt_bonafide.png",
            "शुल्क रसीद एवं बोनाफाइड प्रमाण पत्र",
            "Current Fee Receipt & Bonafide Enrollment Certificate",
            "Dr. A.P.J. Abdul Kalam Technical University, Lucknow",
            "#1E3A8A",
            [
                ("Student Name / छात्र का नाम", "Ramesh Kumar"),
                ("Institution", "Dr. APJ Abdul Kalam Technical University Lucknow"),
                ("Course / पाठ्यक्रम", "B.Tech 3rd Year (Regular)"),
                ("Non-Refundable Tuition Fee", "65000 INR"),
                ("Bank IFSC (DBT Reference)", "SBIN0001234"),
                ("Academic Year / शैक्षणिक सत्र", "2026-27"),
            ],
        )),
        str(_render_specimen_png(
            k1 / "06_bank_passbook.png",
            "बैंक पासबुक (NPCI / DBT सक्रिय)",
            "Bank Passbook First Page (Aadhaar Seeded)",
            "State Bank of India — Alambagh Branch, Lucknow, UP",
            "#0F766E",
            [
                ("Account Holder Name / खाताधारक", "Ramesh Kumar"),
                ("Bank Name & Branch", "State Bank of India, Alambagh Lucknow"),
                ("Specimen Account Ref", "ACCT-SPECIMEN-8819 (Last 4: 8819)"),
                ("IFSC Code / आईएफएससी कोड", "SBIN0001234"),
                ("DBT / NPCI Mapping", "Active / Aadhaar Seeded"),
            ],
        )),
    ]

    # 2. Sunita Devi (Varanasi Rural SC - Widow Pension)
    k2 = KITS_DIR / "02_sunita_devi_widow_pension"
    created["02_sunita_devi_widow_pension"] = [
        str(_render_specimen_png(
            k2 / "01_identity_card.png",
            "नागरिक पहचान पत्र (महिला लाभार्थी)",
            "Citizen Identity Card",
            "UP Family ID: UP-FID-2026-410285 | Privacy Masked Specimen",
            "#1E3A8A",
            [
                ("Full Name / पूरा नाम", "Sunita Devi"),
                ("Date of Birth / जन्म तिथि", "1984-03-10"),
                ("Gender / लिंग", "Female"),
                ("Residence Area / क्षेत्र", "Phoolpur, Tehsil Pindra, Rural"),
                ("District & State", "Varanasi, Uttar Pradesh"),
                ("Identity Ref", "[Aadhaar Redacted]"),
            ],
        )),
        str(_render_specimen_png(
            k2 / "02_income_cert.png",
            "उत्तर प्रदेश ई-डिस्ट्रिक्ट ग्रामीण आय प्रमाण पत्र",
            "UP e-District Rural Income Certificate",
            "Department of Revenue, Varanasi, Uttar Pradesh",
            "#15803D",
            [
                ("Certificate No / प्रमाण पत्र क्रमांक", "UP-INC-VNS-2026-4102"),
                ("Applicant Name / आवेदक का नाम", "Sunita Devi"),
                ("Address / पता", "Phoolpur Gram Sabha, Rural, Pindra, Varanasi, Uttar Pradesh"),
                ("Annual Family Income / वार्षिक आय", "44000 INR"),
                ("Issue Date / जारी दिनांक", iso_25d),
                ("Issuing Authority", "Tehsildar, Pindra Varanasi"),
            ],
        )),
        str(_render_specimen_png(
            k2 / "03_husband_death_cert.png",
            "मृत्यु प्रमाण पत्र (फॉर्म संख्या 6 - CRS)",
            "UP CRS Form No. 6 — Death Certificate",
            "Chief Registrar of Births & Deaths, Govt. of Uttar Pradesh",
            "#7C2D12",
            [
                ("Document Subtype", "Death Certificate"),
                ("CRS Registration No / पंजीकरण संख्या", "CRS-UP-VNS-2025-4412"),
                ("Name of Deceased Husband / मृतक पति का नाम", "Mohan Ram"),
                ("Spouse / Widow Name / पत्नी का नाम", "Sunita Devi"),
                ("Date of Death / मृत्यु तिथि", "2025-08-15"),
                ("Place / District", "Varanasi, Uttar Pradesh"),
                ("Issuing Authority", "Gram Panchayat Registrar, Pindra Varanasi"),
            ],
        )),
        str(_render_specimen_png(
            k2 / "04_bank_passbook.png",
            "बैंक पासबुक (निराश्रित महिला पेंशन DBT)",
            "Bank Passbook First Page",
            "Bank of Baroda — Pindra Branch, Varanasi, UP",
            "#0F766E",
            [
                ("Account Holder Name / खाताधारक", "Sunita Devi"),
                ("Bank Name & Branch", "Bank of Baroda, Pindra Varanasi"),
                ("Specimen Account Ref", "ACCT-SPECIMEN-4102 (Last 4: 4102)"),
                ("IFSC Code", "BARB0VARANA"),
                ("DBT / NPCI Status", "Seeded & Active"),
            ],
        )),
    ]

    # 3. Mahendra Singh Yadav (Jhansi Rural OBC - PM-KISAN & AgriStack)
    k3 = KITS_DIR / "03_mahendra_yadav_pm_kisan"
    created["03_mahendra_yadav_pm_kisan"] = [
        str(_render_specimen_png(
            k3 / "01_identity_card.png",
            "नागरिक / कृषक पहचान पत्र",
            "Citizen Identity Card",
            "UP Family ID: UP-FID-2026-614720 | Privacy Masked Specimen",
            "#1E3A8A",
            [
                ("Full Name / पूरा नाम", "Mahendra Singh Yadav"),
                ("Date of Birth / जन्म तिथि", "1979-07-22"),
                ("Gender / लिंग", "Male"),
                ("Residence Area", "Chirgaon Rural, Tehsil Moth"),
                ("District & State", "Jhansi, Uttar Pradesh"),
                ("Identity Ref", "[Aadhaar Redacted]"),
            ],
        )),
        str(_render_specimen_png(
            k3 / "02_khatauni_land_record.png",
            "उत्तर प्रदेश भूलेख — उद्धरण खतौनी (अधिकार अभिलेख)",
            "UP Bhulekh Khatauni Record of Rights (RoR)",
            "Board of Revenue, Uttar Pradesh (upbhulekh.gov.in)",
            "#15803D",
            [
                ("Document Subtype", "Khatauni RoR"),
                ("District / जनपद", "Jhansi"),
                ("Tehsil / तहसील", "Moth"),
                ("Village / ग्राम", "Rampura"),
                ("Fasli Year / फसली वर्ष", "1433"),
                ("Khata Number / खाता संख्या", "00142"),
                ("Khatedar Name / खातेदार का नाम", "Mahendra Singh Yadav"),
                ("Khasra / Gata No / गाटा संख्या", "418"),
                ("Cultivable Land Area / क्षेत्रफल", "1.45 Hectares"),
            ],
        )),
        str(_render_specimen_png(
            k3 / "03_bank_passbook.png",
            "कृषक बैंक पासबुक (DBT सक्रिय)",
            "Bank Passbook First Page",
            "Punjab National Bank — Moth Branch, Jhansi, UP",
            "#0F766E",
            [
                ("Account Holder Name / खाताधारक", "Mahendra Singh Yadav"),
                ("Bank Name & Branch", "Punjab National Bank, Moth Jhansi"),
                ("Specimen Account Ref", "ACCT-SPECIMEN-6147 (Last 4: 6147)"),
                ("IFSC Code", "PUNB0061400"),
                ("DBT / NPCI Status", "Active for PM-KISAN DBT"),
            ],
        )),
    ]

    # 4. Shanaya Pandey (Ayodhya Rural General - MKSY Girl Child)
    k4 = KITS_DIR / "04_shanaya_pandey_mksy"
    created["04_shanaya_pandey_mksy"] = [
        str(_render_specimen_png(
            k4 / "01_identity_card.png",
            "बालिका पहचान पत्र (कन्या सुमंगला लाभार्थी)",
            "Girl Child / Beneficiary Identity Card",
            "UP Family ID: UP-FID-2026-309184 | Privacy Masked Specimen",
            "#1E3A8A",
            [
                ("Full Name / लाभार्थी नाम", "Shanaya Pandey"),
                ("Date of Birth / जन्म तिथि", "2025-06-15"),
                ("Gender / लिंग", "Female"),
                ("Mother / Guardian Name", "Pooja Pandey"),
                ("Father Name", "Arvind Pandey"),
                ("District & State", "Ayodhya, Uttar Pradesh"),
                ("Identity Ref", "[Aadhaar Redacted]"),
            ],
        )),
        str(_render_specimen_png(
            k4 / "02_income_cert.png",
            "उत्तर प्रदेश ई-डिस्ट्रिक्ट आय प्रमाण पत्र",
            "UP e-District Family Income Certificate",
            "Department of Revenue, Ayodhya, Uttar Pradesh",
            "#15803D",
            [
                ("Certificate No / प्रमाण पत्र क्रमांक", "UP-INC-AYO-2026-3091"),
                ("Applicant Name / आवेदक का नाम", "Shanaya Pandey"),
                ("Parent / Guardian Reference", "C/O Arvind Pandey & Pooja Pandey"),
                ("Address", "Sohawal Rural, Bikapur, District Ayodhya, Uttar Pradesh"),
                ("Annual Family Income / वार्षिक आय", "280000 INR"),
                ("Issue Date / जारी दिनांक", iso_20d),
                ("Issuing Authority", "Tehsildar, Bikapur Ayodhya"),
            ],
        )),
        str(_render_specimen_png(
            k4 / "03_birth_cert_form5.png",
            "जन्म प्रमाण पत्र (फॉर्म संख्या 5 - CRS)",
            "UP CRS Form No. 5 — Official Birth Certificate",
            "Chief Registrar of Births & Deaths, Govt. of Uttar Pradesh",
            "#9333EA",
            [
                ("Document Subtype", "Birth Certificate"),
                ("Registration No / पंजीकरण संख्या", "CRS-UP-AYO-2025-9910"),
                ("Name of Child / बालिका का नाम", "Shanaya Pandey"),
                ("Sex / लिंग", "Female"),
                ("Date of Birth / जन्म तिथि", "2025-06-15"),
                ("Name of Mother / माता का नाम", "Pooja Pandey"),
                ("Name of Father / पिता का नाम", "Arvind Pandey"),
                ("District & State", "Ayodhya, Uttar Pradesh"),
            ],
        )),
        str(_render_specimen_png(
            k4 / "04_immunization_card.png",
            "संपूर्ण टीकाकरण प्रमाण पत्र (प्रथम वर्ष)",
            "Full Year-1 Immunization & Vaccination Record",
            "Community Health Centre (CHC), Sohawal, Ayodhya, UP",
            "#1E3A8A",
            [
                ("Child / Applicant Name", "Shanaya Pandey"),
                ("Stage / Course Verification", "MKSY Stage 2 - Full 1st Year Immunization Completed"),
                ("Vaccines Completed", "BCG, OPV 1/2/3, Pentavalent 1/2/3, Measles-Rubella 1"),
                ("Medical Officer / Health Centre", "Ayodhya CHC, Uttar Pradesh"),
                ("Verification Status", "Completed & Passed"),
            ],
        )),
        str(_render_specimen_png(
            k4 / "05_bank_passbook.png",
            "बैंक पासबुक (संयुक्त / अवयस्क खाता)",
            "Bank Passbook First Page",
            "State Bank of India — Bikapur, Ayodhya, UP",
            "#0F766E",
            [
                ("Account Holder Name / खाताधारक", "Shanaya Pandey"),
                ("Guardian / Mother", "Pooja Pandey"),
                ("Specimen Account Ref", "ACCT-SPECIMEN-3091 (Last 4: 3091)"),
                ("IFSC Code", "SBIN0003091"),
                ("DBT Status", "Active & Aadhaar Seeded"),
            ],
        )),
    ]

    # 5. Manish Saini (Meerut Urban OBC - CM-YUVA & Vishwakarma 2.0)
    k5 = KITS_DIR / "05_manish_saini_cm_yuva_vishwakarma"
    created["05_manish_saini_cm_yuva_vishwakarma"] = [
        str(_render_specimen_png(
            k5 / "01_identity_card.png",
            "नागरिक पहचान पत्र (युवा उद्यमी / कारीगर)",
            "Citizen Identity Card",
            "UP Family ID: UP-FID-2026-771532 | Privacy Masked Specimen",
            "#1E3A8A",
            [
                ("Full Name / पूरा नाम", "Manish Saini"),
                ("Father's Name / पिता का नाम", "Suresh Saini"),
                ("Date of Birth / जन्म तिथि", "2000-02-18"),
                ("Gender / लिंग", "Male"),
                ("Residence Area", "Shastri Nagar Ward 31, Urban"),
                ("District & State", "Meerut, Uttar Pradesh"),
                ("Identity Ref", "[Aadhaar Redacted]"),
            ],
        )),
        str(_render_specimen_png(
            k5 / "02_pan_card.png",
            "स्थायी खाता संख्या कार्ड (पैन नमूना)",
            "Permanent Account Number (PAN) Specimen",
            "Income Tax Department Reference Format",
            "#1E3A8A",
            [
                ("Full Legal Name / नाम", "Manish Saini"),
                ("Father's Name / पिता का नाम", "Suresh Saini"),
                ("Date of Birth / जन्म तिथि", "2000-02-18"),
                ("PAN Identifier (Specimen Format)", "SPECIMEN01P"),
                ("State", "Uttar Pradesh"),
            ],
        )),
        str(_render_specimen_png(
            k5 / "03_class12_marksheet.png",
            "माध्यमिक शिक्षा परिषद उ.प्र. — कक्षा 12 अंकपत्र",
            "UP Board Class 12 Intermediate Marksheet",
            "Board of High School & Intermediate Education, Uttar Pradesh",
            "#1E3A8A",
            [
                ("Student Name / छात्र का नाम", "Manish Saini"),
                ("Issuing Board / बोर्ड", "UPMSP Allahabad"),
                ("Highest Class Passed / उत्तीर्ण कक्षा", "Class 12 (Intermediate)"),
                ("Result Status / परीक्षाफल", "Passed"),
                ("District", "Meerut, Uttar Pradesh"),
            ],
        )),
        str(_render_specimen_png(
            k5 / "04_skill_and_trade_cert.png",
            "कौशल प्रशिक्षण एवं पारंपरिक कारीगर ट्रेड प्रमाण पत्र",
            "Certified Skill Training & Traditional Trade Certificate",
            "RSETI Meerut / Nagar Nigam Verification — Govt. of UP MSME",
            "#15803D",
            [
                ("Trainee / Artisan Name", "Manish Saini"),
                ("Skill Certificate Number", "RSETI-UP-MRT-2024-7715"),
                ("Notified Trade Name / ट्रेड", "Mobile Repair Technician"),
                ("Course / Training Completed", "Smartphone & Electronics Hardware Repair"),
                ("Issuing Body", "RSETI Meerut & Ward Verification, UP"),
                ("Result Status", "Completed & Passed"),
            ],
        )),
        str(_render_specimen_png(
            k5 / "05_project_report.png",
            "सूक्ष्म उद्यम परियोजना रिपोर्ट (DPR - CM-YUVA)",
            "Micro-Enterprise Detailed Project Report (DPR)",
            "CM-YUVA Entrepreneur Proposal — Meerut, Uttar Pradesh",
            "#1E3A8A",
            [
                ("Applicant / Entrepreneur Name", "Manish Saini"),
                ("Document Subtype", "Detailed Project Report"),
                ("Enterprise Unit Name", "Saini Mobile Repair Center, Meerut"),
                ("Trade / Activity", "Mobile Repair Technician"),
                ("Total Project Cost / परियोजना लागत", "450000 INR"),
                ("District & State", "Meerut, Uttar Pradesh"),
            ],
        )),
        str(_render_specimen_png(
            k5 / "06_bank_passbook.png",
            "बैंक पासबुक (DBT / उद्यम ऋण खाता)",
            "Bank Passbook First Page",
            "Canara Bank — Shastri Nagar Branch, Meerut, UP",
            "#0F766E",
            [
                ("Account Holder Name / खाताधारक", "Manish Saini"),
                ("Bank Name & Branch", "Canara Bank, Shastri Nagar Meerut"),
                ("Specimen Account Ref", "ACCT-SPECIMEN-7715 (Last 4: 7715)"),
                ("IFSC Code", "CNRB0007715"),
                ("DBT Status", "Active / Seeded"),
            ],
        )),
    ]

    return created


if __name__ == "__main__":
    out = generate_all_demo_kits()
    total = sum(len(v) for v in out.values())
    print(f"Generated {total} specimen PNGs across {len(out)} demo kits in {KITS_DIR}")
    for k, files in out.items():
        print(f"  - {k}: {len(files)} files")
