# 🏛️ ई-साथी : शून्य-अस्वीकृति नागरिक सह-पायलट
### e-Sathi | Citizen Services Co-Pilot for Uttar Pradesh welfare schemes

> **Hackathon prototype using synthetic household records. e-Sathi helps a family find relevant schemes, check its documents, correct mistakes and prepare an application pack. Live filing takes place on the department website.**

---

## ⚡ The Core Problem & Engineering Philosophy
The prototype checks common application problems before a citizen leaves for a department portal.
- Subtle spelling discrepancies between Aadhaar/Citizen IDs and Revenue Income Certificates.
- Expired certificates (UP revenue guidelines strictly mandate a 3-year / 1095-day expiry limit).
- Rural vs. Urban income cap thresholds discovered only after weeks of bureaucratic delay.

### Why Generic Chatbots & myScheme Fail:
1. **Chatbot Fatigue:** Rural citizens cannot reliably type complex income/caste details into a 15-turn chatbot.
2. **LLM Math Hallucination:** LLMs frequently hallucinate eligibility math and date calculations.

### The Zero-Rejection Architecture:
```text
  [ UP Family ID (Ek Parivar, Ek Pehchan) ]
  └── Proactive Scheme Discovery across Household Members
                 │
                 ▼
  [ Document-First Intake: 2 Uploaded Photos ]
                 │
                 ▼
  [ Local Privacy Shield (RAM Only) ]
  ├── 1. Auto-Deskew & Contrast Normalization (CLAHE)
  ├── 2. Laplacian Blur Check (Score < 60.0)
  ├── 3. Local masking of detected ID numbers and identity QR codes
  └── 4. Adaptive JPEG Compression (Guaranteed ≤ 100 KB)
                 │
                 ▼
  [ Neural Layer: Gemini 2.5 Flash (v1beta) ]
  └── Unstructured Multimodal OCR strictly to Pydantic v2 JSON
                 │
                 ▼
  [ Symbolic Layer: Pure Python + RapidFuzz ]
  ├── 1. Cross-Doc Name Audit (RapidFuzz token_sort_ratio >= 85.0%)
  ├── 2. Date Validity Math (today - issue_date <= 1095 days)
  └── 3. Declarative 2026 UP Welfare Scheme Rules (rules/up_schemes.json)
                 │
                 ▼
  [ Pan-India Vernacular Layer: Gemini / Groq translation ]
  ├── All 22 Scheduled Languages + Bhojpuri (bho) + Awadhi (awa) + Urdu (ur, RTL)
  ├── Spoken Vernacular Audio Guidance (Edge Neural TTS)
  └── "साथी" (Sathi): Conversational plain-language explainer
                 │
                 ▼
  [ Sandbox Assisted Filing Package ]
  ├── Prefilled application PDF using a form template or an e-Sathi preparation copy
  └── Sandbox pre-audit package receipt (PDF + Scannable QR Code)
```

---

## 🏛️ Supported Uttar Pradesh Welfare Schemes (2026 Rules)

1. **UP Post-Matric Scholarship (OBC)**:
   - Domicile: Uttar Pradesh | Category: OBC
   - Income Cap: $\le$ ₹2,00,000 / year | Age: 15–35 years
   - Certificate Validity: $\le$ 1095 days (3 years)
2. **UP Post-Matric Scholarship (SC/ST)**:
   - Domicile: Uttar Pradesh | Category: SC / ST
   - Income Cap: $\le$ ₹2,50,000 / year | Age: 15–35 years
   - Benefit: 100% Fee Waiver + DBT Stipend
3. **UP Vridhavastha (Old Age) Pension Scheme (SSPY)**:
   - Domicile: Uttar Pradesh | Age: $\ge$ 60 years
   - Income Cap: Rural $\le$ ₹46,080 / year | Urban $\le$ ₹56,460 / year
   - Benefit: ₹1,000 / month Direct Benefit Transfer
4. **Mukhyamantri Kanya Sumangala Yojana (MKSY)**:
   - Domicile: Uttar Pradesh | Target: Female Child (Age 0–25)
   - Family Income Cap: $\le$ ₹3,00,000 / year
   - 2026 Enhanced Benefit: **₹25,000 total assistance** across 6 developmental milestones

---

## ♿ GIGW 3.0 Accessibility Features
- **Utility Bar:** Includes "Skip to Main Content" screen reader skip-links.
- **Font Resizer:** Real-time font scaling (`A-`, `A`, `A+`) across the entire portal.
- **High Contrast Mode:** Instant toggle between standard UP Gov Navy/Saffron theme and High-Contrast (Black/Yellow).
- **RTL Support:** Complete Right-to-Left bidirectional layout support when viewing in Urdu (`ur`).

---

## 🚀 Quick Start Guide

### Saved citizen conversations

After verification, select a household member. Choose **Save this chat** to keep the conversation in progress, or **New saved chat** to start another. Each thread retains its latest 50 question-and-reply pairs. Under **Previous chats**, click a title to pick up where you left off. Titles summarize the scheme and topics discussed across saved questions and replies, and update as the conversation progresses. The most recently updated conversation appears first. The list belongs to this browser and member. After signing out or moving to another browser, enter a conversation’s private recovery code under **Resume chat** once to add it to that browser’s list. **Delete saved chat** removes that conversation. Uploads and audit sessions keep their existing lifetimes.

Local development creates `.chat-data/history.sqlite3` on first save. To use Aiven PostgreSQL on Render, set the backend environment variable `DATABASE_URL` to the private service URI from the Aiven service overview, including its TLS parameters. The database user needs permission to create the `esathi_chats` table and read and write rows. On first save the application creates the table. Production requires PostgreSQL for saved chats. [Aiven connection instructions](https://aiven.io/docs/products/postgresql/howto/connect-psql)

### Saved documents and filing

On the home page, enter a demo Family ID to open guided verification and chat. **Manual Input** opens the operator workflow. In guided chat, choose **Saved documents** to keep selected photos for seven days. The citizen can reopen the folder on another browser with the same verified household and the private folder code, then download, reuse or delete a photo. Keep the code separately from chat recovery codes. Saving a new photo in an existing slot replaces that copy and starts its seven days again.

Saved photos use application-level encryption. The backend creates `esathi_saved_documents` in the existing PostgreSQL database configured by `DATABASE_URL`. Local development uses SQLite. A production instance needs PostgreSQL for this feature. `VERIFY_HMAC_SECRET` signs the short-lived household JWT and receipt verification links through separate signing contexts. Keep it stable across instances. The demo OTP and DigiLocker consent screen use synthetic records.

After a ready audit, choose **Review submission form** in either workspace. Check the scheme-specific form in its new tab and select **Submit sandbox form** for a practice reference. **Open official portal** takes the citizen to the department. The department handles its own sign-in, fields and final submission.

### Audit result retention

An audit ID is a private access link. It opens that audit and its permitted downloads for 10 minutes from completion, including after other citizens run audits. Reopening or filing keeps the original expiry. PostgreSQL uses the existing `DATABASE_URL`. The backend creates `esathi_audit_results` and `esathi_audit_files` using the database account's table and index creation privileges. Without a database URL, audits use instance-local SQLite at `.chat-data/audits.sqlite3` (override with `AUDIT_SQLITE_PATH`). Use PostgreSQL to share results across Render instances and redeploys.

The store encrypts audit metadata and the compressed attachments needed for ready-to-file ZIPs. Original uploads are processed in memory. The database holds a digest of the private audit ID. Reads enforce expiry immediately. The running service deletes expired rows and attachments on its minute cleanup cycle and when saving a new result. Database backup retention is managed separately.

### 1. Install Dependencies & Configure Environment
```bash
pip install -r requirements.txt
```
Optionally copy `.env.example` to `.env` and add your `GEMINI_API_KEY` (or `GROQ_API_KEY`) for live OCR and translation fallbacks.

#### Configure chatbot failover

Set the following in the backend's local `.env` or the Render service's **Environment** settings. Replace the placeholders with your own credentials and omit providers you do not use. Restart the backend after editing the settings.

```dotenv
CHAT_PROVIDER_ORDER=groq,gemini,mistral
GROQ_CHAT_API_KEYS=your-groq-key-1,your-groq-key-2
GEMINI_CHAT_API_KEYS=your-gemini-chat-key
MISTRAL_CHAT_API_KEYS=your-mistral-key
```

Both chat endpoints try one key from each configured provider in order, then additional keys. They reuse the current conversation context on each attempt. After a rate limit, the backend observes `Retry-After` when provided. A rejected key is temporarily skipped, and a connection error or provider outage briefly pauses that provider. Keys on the same project can share a quota. For independent capacity, configure another provider or a separately provisioned quota.

Set `GROQ_CHAT_MODEL`, `GEMINI_CHAT_MODEL` or `MISTRAL_CHAT_MODEL` to choose a model your account can access. Existing `GROQ_API_KEY` and `GEMINI_CHAT_API_KEY` settings still work. Use a separate Gemini project for chat to preserve the OCR quota. If every provider is unavailable, the citizen chat continues with the local scheme catalogue. Citizen replies use the e-Sathi name. The guided chat can identify when it used the local scheme catalogue.

### 2. Run Pytest Verification
```bash
pytest -v
```
The suite covers eligibility rules, consent, preprocessing, OCR fallbacks, PDF generation, ZIP exports and API routes.

### 3. Launch the FastAPI Portal
```bash
python server.py
```
Or run Uvicorn directly:
```bash
python -m uvicorn server:app --host 127.0.0.1 --port 8011 --reload
```
Use [the local verification gate](http://127.0.0.1:8011/) with the reload command above. If Send OTP returns HTTP 404 while the gate loads, an older backend may still own the port. Restart that project process and refresh the page.

With the server running, execute `python scripts/verify_live_4_families.py` in another terminal. It checks sandbox consent, physical uploads, family and scheme catalogs, signed receipts and downloads. If the full-size jury kits are absent, it creates temporary test scans for the land-record and regional blur checks. The Linux peak memory check is skipped on a local Windows server.

---

## Hackathon demonstration

The [readiness report](HACKATHON_READINESS.md) includes a timed walkthrough, verified flows and the remaining production dependencies.

The home page serves its utility styles from the repository. After changing Tailwind class names in the frontend, rebuild the CSS with `npx --yes tailwindcss@3.4.17 --content "./frontend/*.{html,js}" --output ./frontend/utility.css --minify`. The web server serves the compiled file directly.

### Audit estimates and receipt signing

The unit-economics panel models costs at USD 0.075 per million input tokens and USD 0.30 per million output tokens, using INR 86/USD. The 10,000-applicant projection and 14/21-day savings are modeled estimates. The demo does not measure government turnaround times or reconcile provider invoices.

Set `VERIFY_HMAC_SECRET` in production. Local runs use a random process-scoped key, so restarting invalidates locally signed QR links. Finalizing a sandbox package does not submit an application to the government portal.

To rebuild the bundled demo images locally from the clean synthetic archive, run `python scripts/build_20_family_kits.py --frontend-specimens "path/to/Dummy Data.zip"`.
