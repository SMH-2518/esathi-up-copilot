# e-Sathi Zero-Rejection Co-Pilot — Implemented Features Inventory

**Project:** UP Family ID Citizen Co-Pilot (`esathi-up-copilot`)  
**Architecture:** Neuro-Symbolic (Multimodal AI for OCR & Vernacular Explanation + 100% Deterministic Python Rule Engine for Eligibility & Document Auditing)  
**Primary Standards:** Government of India Guidelines for Indian Government Websites (GIGW 3.0) & WCAG AAA High Contrast

---

## 1. Citizen Onboarding & Navigation (3-Step Institutional Flow)
- **First-Visit Welcome Language & Path Modal (`#welcomeModal`):**
  - Automatically opens on first visit (`localStorage` key `esathi_onboarded`) and can be reopened anytime via the **Guide** (`#openWelcomeBtn`) button in the utility bar.
  - **Step 1 — Language Selection:** 5 large tap-friendly cards (**हिन्दी**, **भोजपुरी**, **अवधी**, **اردو**, **English**) that immediately translate both the modal and the portal and persist `esathi_lang`.
  - **Step 2 — Citizen Path Selection:** Two clear starting cards:
    - *I have a UP Family ID / Ration Card* → goes to Step 1 lookup and focuses `#familyIdInput`.
    - *Check My Documents Directly* → opens Step 2 Direct Mode with scheme/category/area selectors.
- **3-Step Wizard (`switchStep`):**
  1. **Step 1 — Citizen Intake**
  2. **Step 2 — Document Audit**
  3. **Step 3 — Review & File**
  - Honest completion tracking: tabs only turn green (`completed`) when intake and a passing `APPLICATION_READY` audit are actually achieved.
  - Clean state reset (`resetAuditState()`) when switching Family IDs, switching family members, entering Direct Mode, or clicking **Verify Another Member / Back to Start**.

---

## 2. Step 1 — UP Family ID (`Ek Parivar, Ek Pehchan`) Intake & Proactive Discovery
- **Blank Initial State:** `#familyIdInput` starts empty (`""`) and `#householdDisplayArea` starts hidden.
- **20-Household UP Sandbox Registry (`data/family_registry.json`, `src/family_id.py`):**
  - Covers 20 UP households (`UP-FID-2026-881942`, `UP-FID-2026-307925`, etc.) across Groups 1–4, accessible via quick sample chips or the collapsible **Try Sandbox Family IDs** picker (`GET /api/demo-families`).
  - Persistent **Verified ✓** badge (`#familyVerifiedBadge`) appears on successful lookup.
- **Proactive Eligibility Surfacing (`proactive_family_audit`):**
  - Evaluates every household member deterministically against `rules/up_schemes.json` and displays eligible schemes, blocked reasons (e.g., Urban vs. Rural income cap exceeded), and one-click **Apply** buttons per member/scheme.
- **Direct Citizen Upload Mode:** Allows citizens without a Family ID to select any of the 11 schemes, caste category (`OBC`, `SC`, `ST`, `General`), and domicile area (`Rural`, `Urban`).

---

## 3. Step 2 — Dynamic Document Matrix, In-RAM Pre-Flight & OCR Cascade
- **Schema-Driven Dynamic Upload Slots (`renderSchemeDocumentMatrix`):**
  - Dynamically renders the exact mandatory and optional upload cards required for the selected scheme from `rules/up_schemes.json` (`GET /api/schemes`), including portal format/KB limits (`PDF <= 100 KB`, `200 KB`, `JPG <= 50 KB`), Hindi/English labels, and citizen photo tips (`"Flat paper • Good light • Clear text"`).
  - Includes a live **Upload Readiness Progress Bar** (`X / Y Mandatory Documents Ready (%)`), green `.slot-card-ready` highlights, **Clear All Files** (`#btnClearAllFiles`), mobile camera capture (`capture="environment"`), and official portal links (`#schemePortalLinksRow`).
- **Stateless In-Memory Pre-Processing (`src/preprocessor.py`, zero disk retention):**
  - **Privacy Masking:** Locally masks the sensitive Aadhaar/ID number band before sending images to external AI APIs.
  - **Blur Detection:** Laplacian variance check (`detect_blur`) flags blurry/unreadable scans (`DOC_BLURRY`).
  - **Auto-Deskew:** Corrects tilted scans (`enhance_and_deskew_scan`).
  - **Portal Compression:** Iteratively compresses uploads to meet government portal KB limits (`<= 100 KB` / `200 KB`).
  - **10 MB Upload Guard:** `POST /api/audit` enforces a `10 MB` per-file limit (`HTTP 413`).
- **Multi-Provider Multimodal OCR Cascade (`src/extractor.py`, `src/local_ocr.py`):**
  - **Primary:** Google Gemini Vision (`gemini-3.5-flash-lite` / `gemini-3.1-flash-lite` / `gemini-3.5-flash`) with Pydantic v2 structured JSON extraction.
  - **Failover:** Automatic failover to Groq Vision (`qwen/qwen3.8-27b` / Llama-4-Scout) on `400 FAILED_PRECONDITION` (geo/IP block), `429`, `503`, or `404`, plus lazy local OCR fallback (`tesseract` when installed) and clear network-block error messages.

---

## 4. Deterministic Symbolic Rule Engine — 11 UP Welfare Schemes (`src/rule_engine.py`, `rules/up_schemes.json`)
All eligibility math, date arithmetic (`date.today()`), and cross-document checks run in pure Python:
1. `up_post_matric_obc` — **UP Post-Matric Scholarship (OBC)** (Backward Classes Welfare Dept.)
2. `up_post_matric_sc_st` — **UP Post-Matric Scholarship (SC/ST)** (Social Welfare Dept.)
3. `up_kanya_sumangala` — **Mukhyamantri Kanya Sumangala Yojana (MKSY)** (Women & Child Development Dept.)
4. `up_old_age_pension` — **UP Vriddhavastha (Old Age) Pension** (Social Welfare Dept. — SSPY)
5. `up_widow_pension` — **UP Nirashrit Mahila (Widow) Pension** (Women Welfare Dept. — SSPY)
6. `up_divyang_pension` — **UP Divyangjan (Disability) Pension** (Dept. of Empowerment of Persons with Disabilities — SSPY)
7. `up_samuhik_vivah` — **Mukhyamantri Samuhik Vivah Yojana** (Social Welfare Dept.)
8. `up_pm_kisan_agristack` — **PM-KISAN & UP AgriStack Farmer DBT** (Agriculture Dept.)
9. `up_krishak_durghatna` — **Mukhyamantri Krishak Durghatna Kalyan Yojana** (Revenue Dept. — Board of Revenue)
10. `up_cm_yuva` — **CM-YUVA (Mukhyamantri Yuva Udyami Vikas Abhiyan)** (MSME & Export Promotion Dept.)
11. `up_vishwakarma_2` — **Vishwakarma Shram Samman Yojana 2.0** (MSME & Export Promotion Dept., including 25 trades)

**Deterministic Checks Enforced:**
- Strict `target_scheme_id` enforcement (never approves an ineligible scheme just because another scheme passes).
- RapidFuzz cross-document name matching (`>= 85.0%` similarity).
- Income Certificate 3-year (`1095` days) validity check using `date.today()`.
- UP domicile & issuing state verification.
- Fail-closed validation on missing DOB, income, state, MKSY `gender`, blurry/unreadable documents (`DOC_BLURRY`), and scheme-specific fields (bank IFSC, Khatauni plot/land area, disability percentage, widow/death cert, accident window, etc.).

---

## 5. Floating Multi-Turn Vernacular Assistant ("Sathi AI") & Speech (`src/vernacular_client.py`)
- **Global Floating FAB & Popover (`#sathiFab`, `#sathiPopover`):**
  - Accessible across all steps, with a red rejection indicator dot (`#sathiErrorDot`), animated thinking bubble (`#sathiThinkingBubble`), localized quick-chip questions, Web Speech API mic input, audio clip upload (`POST /api/transcribe`), and **"Ask Sathi how to fix this →"** buttons directly on Step 2 rejection cards.
- **Grounded Multi-Turn Context:**
  - Parses both `dict` and Pydantic `AuditResult` safely (`_field()`), injects the last 6 conversation turns, active `rules/up_schemes.json` rules, and actual Family ID / Direct Mode context—never leaking another user's cached reply.
- **Honest 2-Tier Translation & TTS:**
  - Text chat supports multiple Groq, Gemini and Mistral keys. It retries the same conversation with another configured provider or key after rate limits and service errors. The citizen conversation shows the active model or a local catalogue fallback. Speech uses **Edge-TTS** (`hi-IN-SwaraNeural`, `ur-PK-UzmaNeural`, `en-IN-NeerjaNeural`) or **Sarvam AI** (`SARVAM_API_KEY` when configured).

---

## 6. Step 3 — Review, Simulated e-District Filing, PDFs & Portal-Ready ZIP Pack
- **Lock Guard & Session Binding (`AUDIT_SESSIONS`):**
  - Step 3 stays locked until a real `audit_id` achieves `APPLICATION_READY`.
- **Simulated e-District Filing (`POST /api/file`):**
  - Generates a tracking ID (`UP-2026-EDIST-...`) and spoken vernacular confirmation.
- **Dynamic PDF & ZIP Exports (`src/pdf_generator.py`, `src/portal_pack.py`):**
  - **Pre-Filled Application PDF (`GET/POST /api/pdf/application`):** Populates real audited citizen data (including official AcroForm / Devanagari HarfBuzz overlay rendering for offline schemes).
  - **Official Acknowledgement Receipt PDF (`GET/POST /api/pdf/receipt`):** Includes QR code and real applicant/scheme details; refuses non-ready audits with `HTTP 400`.
  - **Portal-Ready ZIP (`GET /api/export/portal-pack/{audit_id}`):** Bundles `00_Filled_Application_Form.pdf`, `00_Portal_Upload_Order_Guide.txt`, and compressed portal-compliant slot files (`<= 50/100/200 KB`).

---

## 7. Accessibility, Localization, Security & Telemetry
- **5 Fully Working Languages:** English (`en`), Hindi (`hi`), Urdu (`ur` with full-page `<html dir="rtl" lang="ur">`), Bhojpuri (`bho`), and Awadhi (`awa`).
- **Eye-Friendly WCAG AAA High Contrast Mode (`#highContrastBtn`, `styles.css`):**
  - Slate-Charcoal (`#0B1120` / `#111827`) + Warm Gold (`#FDE047`) + Sky Blue (`#38BDF8`) palette with `aria-pressed` state, semantic dark-tinted alert cards, and zero neon glare.
- **Font Scaler (`A-` / `A` / `A+`):** Scales root font size smoothly (`12px`–`19px`).
- **Security Hardening:** Safe CORS configuration (`allow_credentials=False` with wildcard origins), no Family ID enumeration on `404`, no process memory disclosure on `/health`, strict `audit_id` validation, and `10 MB` upload size cap.
- **Technical Audit Trace Drawer (`#techDrawer`):** Displays active OCR/MT/TTS/Chat providers, raw local OCR trace, masked JSON extractions, and deterministic rule checks for judges and evaluators.
