/**
 * e-Sathi Zero-Rejection Co-Pilot - Government of Uttar Pradesh GIGW 3.0 Client Application.
 * 3-Step Institutional Flow (Intake -> Audit & Sathi -> Review, File & PDFs),
 * Full Localization (en, hi, ur, bho, awa), RTL support (ur/ks/sd), and Real Audit Sessions.
 */

const UI_STRINGS = {
  en: {
    auditRetry: "The audit could not finish. Your documents are ready to retry.",
    noSchemeFound: "No matching scheme found. Try its name or a different keyword.",
    certExpired: "Income Cert Expired (> 3 yrs)",
    certValid: "Income Cert Active (<= 3 yrs)",
    otherSite: "AgriStack / MSME Link",
    officialSite: "Official Website",
    applyPortal: "Direct Apply Portal",
    certificateRuleCriteria: "Income & Caste valid 3.0 yrs from issue",
    certificateRule: "UP certificate rules",
    up_vishwakarma_2Criteria: "25 Trades, 24-Mo Toolkit Cooldown",
    up_vishwakarma_2: "Vishwakarma Shram Samman Yojana 2.0",
    up_cm_yuvaCriteria: "Age 21–40, Class 8+, Skill Cert Required",
    up_cm_yuva: "CM-YUVA (Mukhyamantri Yuva Udyami Vikas Abhiyan)",
    up_krishak_durghatnaCriteria: "Age 18–70, Claim <= 75 Days Hard Cap",
    up_krishak_durghatna: "Mukhyamantri Krishak Durghatna Kalyan Yojana",
    up_pm_kisan_agristackCriteria: "UP Khatauni Landowner, Non-Taxpayer",
    up_pm_kisan_agristack: "PM-KISAN & UP AgriStack Farmer DBT",
    up_samuhik_vivahCriteria: "Bride Age >= 18, Income <= ₹3,00,000",
    up_samuhik_vivah: "Mukhyamantri Samuhik Vivah Yojana",
    up_kanya_sumangalaCriteria: "Income <= ₹3,00,000, <= 2 Children",
    up_kanya_sumangala: "Mukhyamantri Kanya Sumangala Yojana (MKSY)",
    up_widow_pensionCriteria: "Age >= 18, Female Widow, Income <= ₹2,00,000",
    up_widow_pension: "UP Nirashrit Mahila (Widow) Pension",
    up_divyang_pensionCriteria: "Disability >= 40%; Rural ₹46,080 / Urban ₹56,460",
    up_divyang_pension: "UP Divyangjan (Disability) Pension",
    up_old_age_pensionCriteria: "Age >= 60; Rural ₹46,080 / Urban ₹56,460",
    up_old_age_pension: "UP Vriddhavastha (Old Age) Pension",
    up_post_matric_sc_stCriteria: "Income <= ₹2,50,000, Post-Class 10",
    up_post_matric_sc_st: "UP Post-Matric Scholarship (SC/ST)",
    up_post_matric_obcCriteria: "Income <= ₹2,00,000, Post-Class 10",
    up_post_matric_obc: "UP Post-Matric Scholarship (OBC)",
    expiredAudit: "Your audit session expired. Please select your files again and run the audit.",
    loadingServer: "Waking backend server...",
    loadingFamilies: "Loading 20 UP Sandbox Households...",
    loadingSlots: "Loading required documents...",
    applicant: "Citizen Applicant",
    maskStage: "1. Edge PII Masking",
    blurStage: "2. Regional 4×4 Blur Scan",
    ocrStage: "3. Concurrent Vision OCR",
    ruleStage: "4. Statutory Rules & Matrix",
    kitFiles: "Contains 00_Filled_Application_Form.pdf + exact-order KB-capped scans",
    kitForm: "Devanagari-safe official section replica + numbered Enclosures checklist",
    copyHelp: "Fields ordered identically to the official government online portal sections for zero-typo 1-click entry.",
    zipShort: "Portal-Ready ZIP",
    anotherQuestion: "Need to audit another household member or verify a different UP Family ID?",
    listening: "Listening... Speak now in Hindi or English",
    preflight: "Pre-Flight",
    vision: "Vision OCR",
    rulesLabel: "Symbolic Rules",
    retained: "Audit access window",
    privacyProof: "Responsible AI & Edge Privacy Proof — What the AI Actually Saw",
    privacyInfo: "Audit results and download files are encrypted and available for 10 minutes.",
    privacyRules: "Vision LLM = Pixel Extraction Only | Deterministic Python Engine = 100% of Statutory Eligibility Decisions",
    waiting: "Awaiting audit...",
    economics: "Unit Economics & Civic Turnaround Savings",
    costPer: "Cost / Application",
    citizens: "10,000 Citizens",
    tokens: "Vision Tokens",
    savedDays: "Tehsil Days Saved",
    presets: "Boundary Presets:",
    student: "Enrolled Post-10 Student",
    hasLand: "Has Khatauni Land Record",
    claimDays: "Accident Claim Days Ago",
    toolkit: "VSSY Trade / Toolkit Mo",
    eligible: "Eligible Schemes:",
    benefitPool: "Annual Benefit Pool:",
    evaluation: "Python Eval:",
    policyTable: "View Statutory Policy Thresholds (rules/up_schemes.json — All 11 Schemes)",
    general: "General",
    generalEws: "General / EWS",
    policyButton: "Policy Rules & What-If Simulator",
    sandboxLabel: "Try Sandbox Family IDs (20 UP Profiles · Groups 1–4)",
    registryLabel: "Sandbox Registry (20 UP Households — API Setu / familyid.up.gov.in Adapter Ready)",
    replay: "Replay",
    stopAudio: "Stop",
    voiceOff: "Voice Guide: OFF",
    voiceOn: "Voice Guide: ON",
    benefitTotal: "Total Potential Welfare Unlocked",
    benefitSubtitle: "Deterministic Family ID entitlement sum",
    matchedSchemes: "Eligible Schemes Matched",
    matchedMembers: "Across verified household members",
    blockedCases: "Statutory Rejections Prevented",
    blockedSubtitle: "Boundary & eligibility traps caught early",
    demoPanel: "Live Jury Sandbox",
    demoHelp: "1-click prefill real specimen scans and run full server audit (Zero mocks):",
    demoBlur: "Load Blurry Fail Specimen",
    demoObc: "Load Valid OBC Specimen",
    demoWidow: "Load Valid Widow Pension Specimen",
    kitTitle: "Portal-Ready Filing Kit & Official Submission Portals",
    kitDesc: "Every uploaded document is formatted & compressed strictly under official UP portal KB/format caps in memory.",
    zipLabel: "Download Portal-Ready Attachments (.ZIP)",
    pdfLabel: "Download Filled Application Form (.PDF)",
    linkTitle: "Direct Official Government Portal Links (Submit Manually Without Scraping)",
    copyPanel: "Portal-Order Copy-Paste Assist Panel",
    anotherMember: "Verify Another Member of This Family",
    anotherId: "Check Different Family ID",
    simHeading: "UP Policy Rules & Interactive What-If Simulator",
    closeModal: "Close ✕",
    ageYears: "Age (yrs)",
    annualIncome: "Annual Income (INR)",
    certAge: "Income Cert Age (yrs)",
    disability: "Disability (%)",
    category: "Caste Category",
    residence: "Residence Area",
    rural: "Rural",
    urban: "Urban",
    gender: "Gender",
    male: "Male",
    female: "Female",
    marital: "Marital Status",
    single: "Single",
    married: "Married",
    widow: "Widow",
    slots: "{required} Mandatory / {total} Total Portal Slots",
    copy: "Copy",
    manualCopy: "Selected — copy manually",
    copied: "Copied!",
    govTagline: "उत्तर प्रदेश सरकार | Government of Uttar Pradesh",
    skipToMain: "Skip to Main Content",
    darkModeLabel: "Dark mode",
    lightModeLabel: "Light Mode",
    navHomeLabel: "Home",
    btnBackHome: "Home",
    btnBackToStep1: "Back to Step 1 (Family & Schemes)",
    btnBackToStep2: "Back to Step 2 (Document Audit)",
    homeHeroBadge: "UP Family ID · Welfare scheme demo",
    homeHeroTitle: "Verify Welfare Eligibility & Documents Before You Apply",
    homeHeroSub: "Discover eligible UP welfare schemes with your Family ID or scan your certificates directly to catch blur, expiry, and name mismatches before e-District submission.",
    homeCtaFamily: "Start with UP Family ID",
    homeCtaDirect: "Check Documents Directly",
    carouselHeading: "Featured UP Welfare Schemes",
    homePillar1Title: "1. Pre-Flight Blur & Edge Privacy",
    homePillar1Desc: "Detects regional document smears locally and redacts 12-digit ID numbers before Vision OCR ever sees your scan.",
    homePillar2Title: "2. Deterministic UP Statutory Rules",
    homePillar2Desc: "100% of income caps, 3-year certificate validity, age math, and consistency checks run in verifiable Python.",
    homePillar3Title: "3. Portal-Ready PDF & ZIP Pack",
    homePillar3Desc: "Exports KB-capped portal attachments, Devanagari-safe filled forms, and a copy-paste assist panel.",
    portalHeading: "UP Family ID Citizen Co-Pilot",
    portalSubheading: "Department of Social Welfare & Revenue • Simulated e-District Portal",
    btnTraceLabel: "Technical Audit Trace",
    step1Title: "Step 1",
    step1Desc: "Citizen Intake",
    step2Title: "Step 2",
    step2Desc: "Audit & Sathi Co-Pilot",
    step3Title: "Step 3",
    step3Desc: "Review and download",
    s1Heading: "UP Family ID (Ek Parivar, Ek Pehchan) Lookup",
    s1Subheading: "Use a sample Family ID to explore the demo. Keep personal records off this prototype.",
    familyIdPlaceholder: "e.g. UP-FID-2026-881942",
    btnVerifyFamily: "Verify Family ID",
    verifyingLabel: "Verifying...",
    testFamilyHint: "Official Test Family ID:",
    familyNotFoundMsg: "Family ID not found. Please enter a valid UP Family ID (e.g. UP-FID-2026-881942).",
    familyEmptyMsg: "Please enter a valid UP Family ID or Ration Card number.",
    noFamilyPromptBold: "Don't have a UP Family ID?",
    noFamilyPrompt: "Applying as an individual citizen or from another household?",
    btnDirectModeText: "Upload Citizen Documents Directly",
    hHeadLabel: "Household Head",
    hLocationLabel: "District & Tehsil",
    hCategoryLabel: "Category & Area",
    hIncomeLabel: "Income Status",
    hIncomePending: "Pending Document Audit",
    hRationLabel: "Ration Card No",
    householdMembersHeading: "Household Members & Proactively Surfaced Schemes",
    proactiveDiscoveredSuffix: "Proactive Entitlements Discovered",
    thNameRelation: "Member Name & Relation",
    thAgeGender: "Age & Gender",
    thOccupation: "Occupation",
    thSchemes: "Proactively Surfaced UP Schemes",
    thAction: "Action",
    noActiveSchemes: "No active schemes",
    btnApplyCoPilot: "Apply",
    yrsLabel: "yrs",
    activeCitizenApp: "Active Citizen Application",
    modeBadgeHousehold: "Active Household Member Application",
    modeBadgeDirect: "Direct Individual Mode (No Family ID)",
    directApplicantName: "Direct Citizen Applicant",
    targetSchemePrefix: "Target Scheme:",
    directSchemeLabel: "Target Scheme:",
    directCategoryLabel: "Category:",
    directAreaLabel: "Domicile Area:",
    dropIdTitle: "Citizen Identity Card *",
    dropIdSubtitle: "Aadhaar, Voter ID, or Photo ID",
    dropRequiredBadge: "Required",
    dropOptionalBadge: "Optional",
    dropPromptClick: "Click or Drag & Drop",
    btnRemove: "Remove",
    dropIncomeTitle: "UP Income Certificate *",
    dropIncomeSubtitle: "Tehsil Revenue Department",
    dropHwTitle: "College / Fee Slip",
    dropHwSubtitle: "Handwritten fee/roll verification",
    dropSuppTitle: "Supporting Credential",
    dropSuppSubtitle: "Caste / Domicile / Bank Passbook",
    btnRunAuditText: "Run Pre-Submission Audit",
    auditingLabel: "Analyzing Documents (Hybrid OCR + Rule Engine)...",
    missingDocsError: "Please upload both a Citizen Identity Card and an Income Certificate before running the audit.",
    telemetryStripTitle: "Document Processing & Audit Retention",
    lblIdZoneMask: "ID Zone Privacy Mask:",
    badgeMaskStatus: "Masked Before Upload",
    lblIdBlurQuality: "Identity Blur Quality:",
    lblDeskewAngle: "Scan Deskew Angle:",
    lblGovPortalSize: "Government Portal Size:",
    blurryTag: "Blurry",
    cleanTag: "Clean",
    deskewCorrectedTag: "auto-corrected",
    portalUnder100Tag: "(<= 100 KB)",
    rejectionRisksTitle: "REJECTION RISKS DETECTED",
    readinessScorePrefix: "Readiness Score:",
    actionRequiredTitle: "Action Required Before Government Submission",
    submittingNowWarning: "Submitting now would lead to immediate rejection by Tehsil / Social Welfare Department. Resolve these discrepancies first:",
    lblExactObservation: "Exact Observation:",
    lblThreshold: "Threshold:",
    lblHowToFix: "How to Fix:",
    appReadyTitle: "Your application pack is ready",
    readyToSubmitTitle: "Application pack ready for assisted filing",
    readyDesc: "Zero name discrepancies, income is within statutory limits, and certificate issue date is verified.",
    btnProceedToFile: "Proceed to Review & File",
    audioAdvisoryTitle: "Spoken Vernacular Advisory",
    sathiTitle: "Sathi • Vernacular Citizens Assistant",
    sathiSubtitle: "Grounded in UP Welfare Rules & Your Live Audit",
    sathiBadge5: "5 Languages Active",
    sathiWelcomeText: "Namaste! I am Sathi, your digital citizens services assistant. Ask me anything about your documents, UP scholarship rules, or income certificate renewal.",
    chipFixName: "Fix Name Discrepancy?",
    chipFixNameQuery: "How do I fix the name discrepancy on my Income Certificate?",
    chipIncomeCap: "Income Cap Thresholds?",
    chipIncomeCapQuery: "What is the annual income cap for UP Post-Matric OBC scholarship?",
    chipValidityRule: "3-Year Validity Rule?",
    chipValidityRuleQuery: "How many days is an income certificate valid in Uttar Pradesh?",
    chatInputPlaceholder: "Type or speak your question in Hindi, Bhojpuri, Awadhi, Urdu, or English...",
    sendChatBtn: "Send",
    listenLabel: "Listen",
    chatErrorPrefix: "Sorry, service interrupted:",
    speechUnsupportedMsg: "Speech recognition is not supported in this browser. Please use the clip button to upload a voice recording.",
    voiceTranscribeError: "Couldn’t transcribe the recording. You can type your question.",
    step3LockedTitle: "Application Filing Locked",
    step3LockedDesc: "Complete the document checks in Step 2 to unlock your e-Sathi application pack.",
    btnResolveRejections: "Go to Step 2 to Resolve Rejections",
    step3UnlockedHeading: "Pre-Filled UP Welfare Scheme Application",
    step3UnlockedSub: "Review the details from your documents. You can download the pack or try a sandbox submission.",
    formLblName: "Full Legal Name:",
    formLblScheme: "Target Welfare Scheme:",
    formLblIncome: "Assessed Annual Income:",
    formLblCategory: "Caste & Domicile:",
    formLblFamilyId: "UP Family ID:",
    formLblCsc: "Authorized CSC Center:",
    incomeUnspecified: "Unspecified",
    cscPrefix: "Jan Seva Kendra, Tehsil Sadar",
    perYearSuffix: "/ year",
    btnFileAppText: "Confirm & File on UP e-District (Simulated)",
    filingLabel: "Preparing your practice receipt…",
    receiptSubmittedBadge: "PRE-AUDIT PACKAGE FINALIZED",
    receiptHeading: "Sandbox Pre-Audit Receipt",
    receiptTrackingPrefix: "Tracking Number:",
    btnDownloadAppPdfText: "Pre-Filled Application PDF",
    btnDownloadReceiptPdfText: "Sandbox Receipt PDF",
    drawerTitle: "Technical Audit Trace & Telemetry",
    drawerArchHeading: "Architecture & Active Providers",
    drawerArchBody: "Strict Neuro-Symbolic Separation: Gemini Vision (with Groq Llama-4 Scout & Tesseract-OCR fallbacks) extracts structured JSON; 100% of eligibility caps, age math, and discrepancy logic execute in deterministic Python.",
    drawerLocalOcrLbl: "Raw Local Tesseract-OCR Preview (RAM)",
    drawerIdLbl: "Extracted Identity OCR Schema (Masked)",
    drawerIncomeLbl: "Extracted Income OCR Schema (Deskewed)",
    drawerHwLbl: "Extracted Handwritten Slip Schema",
    drawerSuppLbl: "Extracted Supporting Credential Schema",
    drawerChecksLbl: "Deterministic Rule Engine Discrepancy Checks",
    footerTitle: "e-Sathi · Uttar Pradesh welfare scheme demo",
    footerSub: "Simulated e-District Mission Mode Project & Ek Parivar, Ek Pehchan Initiative",
    footerPoweredBy: "Powered by Google GenAI + Edge-TTS + Tesseract-OCR + ReportLab",
    btnWelcomeGuide: "Guide",
    welcomeTitle: "Welcome to e-Sathi UP Welfare Portal",
    welcomeSubtitle: "Check scheme eligibility & verify documents before submission so your application is not rejected.",
    welcomeLangStep: "1. Choose Your Preferred Language / अपनी भाषा चुनें",
    welcomePathStep: "2. How would you like to begin?",
    welcomeFamilyTitle: "Verify with Family ID",
    welcomeFamilyDesc: "Enter your UP Family ID to automatically see which schemes your family members qualify for.",
    welcomeDirectTitle: "Check My Documents Directly",
    welcomeDirectDesc: "Don't have a Family ID handy? Pick a scheme and upload your documents directly for instant checking.",
    welcomeStartArrow: "Start Here →",
    welcomeUploadArrow: "Upload Documents →",
  },
  hi: {
    auditRetry: "जाँच पूरी नहीं हो सकी। आपके दस्तावेज़ तैयार हैं, फिर कोशिश करें।",
    noSchemeFound: "कोई योजना नहीं मिली। योजना का नाम या कोई दूसरा शब्द आज़माएँ।",
    certExpired: "आय प्रमाणपत्र समाप्त (> 3 वर्ष)",
    certValid: "आय प्रमाणपत्र मान्य (≤ 3 वर्ष)",
    otherSite: "एग्रीस्टैक / एमएसएमई लिंक",
    officialSite: "सरकारी वेबसाइट",
    applyPortal: "आवेदन पोर्टल",
    certificateRuleCriteria: "आय और जाति प्रमाणपत्र जारी होने से 3 वर्ष तक मान्य",
    certificateRule: "यूपी प्रमाणपत्र नियम",
    up_vishwakarma_2Criteria: "25 व्यवसाय, टूलकिट के लिए 24 महीने का अंतराल",
    up_cm_yuvaCriteria: "आयु 21–40 वर्ष, कक्षा 8 या अधिक, कौशल प्रमाणपत्र आवश्यक",
    up_krishak_durghatnaCriteria: "आयु 18–70 वर्ष, दावा अधिकतम 75 दिन में",
    up_pm_kisan_agristackCriteria: "यूपी खतौनी में दर्ज भूस्वामी, गैर-करदाता",
    up_samuhik_vivahCriteria: "वधू की आयु ≥ 18 वर्ष, आय ≤ ₹3,00,000",
    up_kanya_sumangalaCriteria: "आय ≤ ₹3,00,000, अधिकतम 2 बच्चे",
    up_widow_pensionCriteria: "विधवा, आयु ≥ 18 वर्ष, आय ≤ ₹2,00,000",
    up_divyang_pensionCriteria: "दिव्यांगता ≥ 40%, ग्रामीण ₹46,080 / शहरी ₹56,460",
    up_old_age_pensionCriteria: "आयु ≥ 60 वर्ष, ग्रामीण ₹46,080 / शहरी ₹56,460",
    up_post_matric_sc_stCriteria: "दसवीं के बाद, आय ≤ ₹2,50,000",
    up_post_matric_obcCriteria: "दसवीं के बाद, आय ≤ ₹2,00,000",
    expiredAudit: "जाँच सत्र समाप्त हो गया है। फ़ाइलें दोबारा चुनकर जाँच करें।",
    up_post_matric_obc: "दशमोत्तर छात्रवृत्ति (ओबीसी)",
    up_post_matric_sc_st: "दशमोत्तर छात्रवृत्ति (एससी/एसटी)",
    up_kanya_sumangala: "मुख्यमंत्री कन्या सुमंगला योजना",
    up_old_age_pension: "वृद्धावस्था पेंशन",
    up_widow_pension: "निराश्रित महिला पेंशन",
    up_divyang_pension: "दिव्यांगजन पेंशन",
    up_samuhik_vivah: "मुख्यमंत्री सामूहिक विवाह योजना",
    up_pm_kisan_agristack: "पीएम-किसान और यूपी एग्रीस्टैक",
    up_krishak_durghatna: "मुख्यमंत्री कृषक दुर्घटना कल्याण योजना",
    up_cm_yuva: "मुख्यमंत्री युवा उद्यमी विकास अभियान",
    up_vishwakarma_2: "विश्वकर्मा श्रम सम्मान योजना 2.0",
    loadingServer: "सेवा शुरू हो रही है…",
    loadingFamilies: "नमूना परिवार लोड हो रहे हैं…",
    loadingSlots: "ज़रूरी दस्तावेज़ लोड हो रहे हैं…",
    applicant: "आवेदक",
    maskStage: "1. पहचान विवरण छिपाना",
    blurStage: "2. धुंधले हिस्सों की जाँच",
    ocrStage: "3. चित्र से पाठ पढ़ना",
    ruleStage: "4. नियमों के अनुसार जाँच",
    kitFiles: "भरा हुआ आवेदन और क्रमवार संलग्नक",
    kitForm: "आवेदन के खंड और संलग्नकों की सूची",
    copyHelp: "जानकारी सरकारी पोर्टल के क्रम में दी गई है।",
    zipShort: "पोर्टल के लिए ZIP",
    anotherQuestion: "अन्य सदस्य या परिवार आईडी की जाँच करें?",
    listening: "सुन रहे हैं… अब बोलें।",
    preflight: "प्रारंभिक जाँच",
    vision: "चित्र से पाठ",
    rulesLabel: "पात्रता नियम",
    retained: "ऑडिट की उपलब्धता",
    privacyProof: "गोपनीयता जाँच · एआई को भेजा गया चित्र",
    privacyInfo: "ऑडिट परिणाम और डाउनलोड फ़ाइलें एन्क्रिप्टेड हैं और 10 मिनट तक उपलब्ध हैं।",
    privacyRules: "चित्र से जानकारी एआई पढ़ता है। पात्रता का निर्णय पायथन के नियम करते हैं।",
    waiting: "जाँच की प्रतीक्षा…",
    economics: "लागत और अनुमानित समय बचत",
    costPer: "प्रति आवेदन लागत",
    citizens: "10,000 नागरिक",
    tokens: "चित्र विश्लेषण टोकन",
    savedDays: "तहसील के अनुमानित बचे दिन",
    presets: "सीमा परीक्षण के उदाहरण",
    student: "दसवीं के बाद पढ़ाई जारी",
    hasLand: "खतौनी उपलब्ध है",
    claimDays: "दुर्घटना के दावे को कितने दिन हुए",
    toolkit: "व्यवसाय / टूलकिट के बाद महीने",
    eligible: "पात्र योजनाएँ",
    benefitPool: "कुल वार्षिक लाभ",
    evaluation: "गणना का समय",
    policyTable: "सभी 11 योजनाओं की पात्रता सीमाएँ देखें",
    general: "सामान्य",
    generalEws: "सामान्य / ईडब्ल्यूएस",
    policyButton: "योजना नियम और पात्रता जाँच",
    sandboxLabel: "नमूना परिवार आईडी आज़माएँ (20 परिवार)",
    registryLabel: "परीक्षण रजिस्टर · उत्तर प्रदेश के 20 नमूना परिवार",
    replay: "फिर सुनें",
    stopAudio: "रोकें",
    voiceOff: "आवाज़ से मार्गदर्शन बंद",
    voiceOn: "आवाज़ से मार्गदर्शन चालू",
    benefitTotal: "कुल संभावित लाभ",
    benefitSubtitle: "परिवार आईडी के अनुसार कुल लाभ",
    matchedSchemes: "पात्र योजनाएँ",
    matchedMembers: "सत्यापित परिवार के सदस्यों के लिए",
    blockedCases: "पहले पहचाने गए अपात्र मामले",
    blockedSubtitle: "सीमा और पात्रता की शुरुआती जाँच",
    demoPanel: "निर्णायकों के लिए परीक्षण",
    demoHelp: "नमूना चुनकर दस्तावेज़ों की पूरी जाँच करें।",
    demoBlur: "धुंधला नमूना चुनें",
    demoObc: "सही ओबीसी नमूना चुनें",
    demoWidow: "सही विधवा पेंशन नमूना चुनें",
    kitTitle: "पोर्टल पर आवेदन के दस्तावेज़ और सरकारी लिंक",
    kitDesc: "दस्तावेज़ पोर्टल के आकार और प्रारूप में तैयार हैं।",
    zipLabel: "सभी संलग्नक डाउनलोड करें (.ZIP)",
    pdfLabel: "भरा हुआ आवेदन डाउनलोड करें (.PDF)",
    linkTitle: "सरकारी पोर्टल पर स्वयं आवेदन करें",
    copyPanel: "पोर्टल के क्रम में जानकारी कॉपी करें",
    anotherMember: "इस परिवार के अन्य सदस्य की जाँच करें",
    anotherId: "दूसरी परिवार आईडी जाँचें",
    simHeading: "यूपी योजना नियम और पात्रता की जाँच",
    closeModal: "बंद करें ✕",
    ageYears: "आयु (वर्ष)",
    annualIncome: "वार्षिक आय (₹)",
    certAge: "आय प्रमाणपत्र की आयु (वर्ष)",
    disability: "दिव्यांगता (%)",
    category: "जाति वर्ग",
    residence: "निवास क्षेत्र",
    rural: "ग्रामीण",
    urban: "शहरी",
    gender: "लिंग",
    male: "पुरुष",
    female: "महिला",
    marital: "वैवाहिक स्थिति",
    single: "अविवाहित",
    married: "विवाहित",
    widow: "विधवा",
    slots: "कुल {total} दस्तावेज़, {required} अनिवार्य",
    copy: "कॉपी करें",
    manualCopy: "चयनित — स्वयं कॉपी करें",
    copied: "कॉपी हो गया",
    govTagline: "उत्तर प्रदेश सरकार | Government of Uttar Pradesh",
    skipToMain: "मुख्य सामग्री पर जाएँ",
    darkModeLabel: "डार्क मोड",
    lightModeLabel: "लाइट मोड",
    navHomeLabel: "होम",
    btnBackHome: "होम",
    btnBackToStep1: "चरण 1 पर वापस जाएँ (परिवार एवं योजना)",
    btnBackToStep2: "चरण 2 पर वापस जाएँ (दस्तावेज़ ऑडिट)",
    homeHeroBadge: "यूपी परिवार आईडी · योजनाओं का डेमो",
    homeHeroTitle: "आवेदन से पहले योजना पात्रता और दस्तावेज़ सत्यापित करें",
    homeHeroSub: "अपनी फैमिली आईडी से पात्र यूपी योजनाएं खोजें या ई-डिस्ट्रिक्ट जमा करने से पहले धुंधलापन, समाप्ति तिथि और नाम की त्रुटि पकड़ने के लिए सीधे दस्तावेज़ जांचें।",
    homeCtaFamily: "यूपी फैमिली आईडी से शुरू करें",
    homeCtaDirect: "सीधे दस्तावेज़ जांचें",
    carouselHeading: "प्रमुख यूपी कल्याण योजनाएं",
    homePillar1Title: "1. प्री-फ़्लाइट धुंधलापन एवं गोपनीयता",
    homePillar1Desc: "स्थानीय स्तर पर धुंधले हिस्से जांचता है और Vision OCR से पहले 12-अंकीय आईडी नंबर छुपाता है।",
    homePillar2Title: "2. सटीक यूपी सरकारी नियम",
    homePillar2Desc: "आय सीमा, 3-वर्षीय प्रमाणपत्र वैधता, आयु और नाम मिलान की 100% जांच सत्यापित Python में होती है।",
    homePillar3Title: "3. पोर्टल-रेडी PDF एवं ZIP पैक",
    homePillar3Desc: "KB-सीमित दस्तावेज़, देवनागरी-सुरक्षित भरा फॉर्म और कॉपी-पेस्ट सहायता पैनल डाउनलोड करें।",
    portalHeading: "यूपी परिवार पहचान नागरिक सह-पायलट",
    portalSubheading: "समाज कल्याण एवं राजस्व विभाग • सिमुलेटेड ई-डिस्ट्रिक्ट पोर्टल",
    btnTraceLabel: "तकनीकी ऑडिट ट्रेस",
    step1Title: "चरण 1",
    step1Desc: "नागरिक पंजीकरण",
    step2Title: "चरण 2",
    step2Desc: "ऑडिट एवं साथी सहायक",
    step3Title: "चरण 3",
    step3Desc: "जाँचें और डाउनलोड करें",
    s1Heading: "यूपी फैमिली आईडी (एक परिवार, एक पहचान) खोज",
    s1Subheading: "डेमो के लिए नमूना परिवार आईडी चुनें। निजी जानकारी दर्ज न करें।",
    familyIdPlaceholder: "उदा. UP-FID-2026-881942",
    btnVerifyFamily: "परिवार पहचान सत्यापित करें",
    verifyingLabel: "सत्यापन हो रहा है...",
    testFamilyHint: "आधिकारिक परीक्षण फैमिली आईडी:",
    familyNotFoundMsg: "परिवार पहचान संख्या नहीं मिली। कृपया मान्य फैमिली आईडी दर्ज करें।",
    familyEmptyMsg: "कृपया मान्य UP Family ID या राशन कार्ड संख्या दर्ज करें।",
    noFamilyPromptBold: "क्या आपके पास UP Family ID नहीं है?",
    noFamilyPrompt: "एकल नागरिक के रूप में सीधे दस्तावेज़ अपलोड करें?",
    btnDirectModeText: "नागरिक दस्तावेज़ सीधे अपलोड करें",
    hHeadLabel: "परिवार का मुखिया",
    hLocationLabel: "जिला एवं तहसील",
    hCategoryLabel: "श्रेणी एवं क्षेत्र",
    hIncomeLabel: "आय स्थिति",
    hIncomePending: "दस्तावेज़ ऑडिट लंबित",
    hRationLabel: "राशन कार्ड संख्या",
    householdMembersHeading: "परिवार के सदस्य एवं पूर्व-सत्यापित सरकारी योजनाएँ",
    proactiveDiscoveredSuffix: "सत्यापित योजनाएँ उपलब्ध",
    thNameRelation: "सदस्य का नाम एवं संबंध",
    thAgeGender: "आयु एवं लिंग",
    thOccupation: "व्यवसाय",
    thSchemes: "उपलब्ध उत्तर प्रदेश योजनाएँ",
    thAction: "कार्रवाई",
    noActiveSchemes: "कोई सक्रिय योजना नहीं",
    btnApplyCoPilot: "आवेदन करें",
    yrsLabel: "वर्ष",
    activeCitizenApp: "सक्रिय नागरिक आवेदन",
    modeBadgeHousehold: "सक्रिय पारिवारिक सदस्य आवेदन",
    modeBadgeDirect: "प्रत्यक्ष नागरिक मोड (बिना फैमिली आईडी)",
    directApplicantName: "प्रत्यक्ष नागरिक आवेदक",
    targetSchemePrefix: "लक्षित योजना:",
    directSchemeLabel: "लक्षित योजना:",
    directCategoryLabel: "वर्ग/जाति:",
    directAreaLabel: "निवास क्षेत्र:",
    dropIdTitle: "नागरिक पहचान पत्र *",
    dropIdSubtitle: "आधार, मतदाता पहचान पत्र, या फोटो पहचान",
    dropRequiredBadge: "अनिवार्य",
    dropOptionalBadge: "वैकल्पिक",
    dropPromptClick: "क्लिक करें या फाइल छोड़ें",
    btnRemove: "हटाएँ",
    dropIncomeTitle: "उत्तर प्रदेश आय प्रमाण पत्र *",
    dropIncomeSubtitle: "तहसील राजस्व विभाग",
    dropHwTitle: "कॉलेज / शुल्क पर्ची",
    dropHwSubtitle: "हस्तलिखित शुल्क/नामांकन सत्यापन",
    dropSuppTitle: "अतिरिक्त सहायक दस्तावेज़",
    dropSuppSubtitle: "जाति / निवास प्रमाण पत्र / पासबुक",
    btnRunAuditText: "दस्तावेज़ पूर्व-सत्यापन ऑडिट शुरू करें",
    auditingLabel: "दस्तावेज़ों की जाँच हो रही है...",
    missingDocsError: "ऑडिट शुरू करने से पहले कृपया पहचान पत्र और आय प्रमाण पत्र दोनों अपलोड करें।",
    telemetryStripTitle: "स्थानीय पूर्व-प्रसंस्करण एवं गोपनीयता टेलीमेट्री",
    lblIdZoneMask: "पहचान पत्र मास्क:",
    badgeMaskStatus: "अपलोड से पूर्व मास्क किया गया",
    lblIdBlurQuality: "पहचान स्पष्टता स्तर:",
    lblDeskewAngle: "स्कैन झुकाव सुधार:",
    lblGovPortalSize: "पोर्टल हेतु फाइल आकार:",
    blurryTag: "धुंधला",
    cleanTag: "स्पष्ट",
    deskewCorrectedTag: "सुधारा गया",
    portalUnder100Tag: "(<= 100 KB)",
    rejectionRisksTitle: "अस्वीकृति जोखिम पाए गए",
    readinessScorePrefix: "तैयारी स्कोर:",
    actionRequiredTitle: "सरकारी पोर्टल पर जमा करने से पूर्व सुधार आवश्यक",
    submittingNowWarning: "वर्तमान स्थिति में आवेदन करने पर तत्काल अस्वीकृति हो जाएगी। पहले ये सुधार करें:",
    lblExactObservation: "वास्तविक स्थिति:",
    lblThreshold: "मानक नियम:",
    lblHowToFix: "सुधार का तरीका:",
    appReadyTitle: "आपका आवेदन पैक तैयार है",
    readyToSubmitTitle: "सहायता से आवेदन हेतु पैकेज तैयार",
    readyDesc: "नाम में कोई भिन्नता नहीं है, आय निर्धारित सीमा के भीतर है तथा प्रमाण पत्र वैधता सत्यापित है।",
    btnProceedToFile: "समीक्षा एवं दाखिला हेतु आगे बढ़ें",
    audioAdvisoryTitle: "बोली जाने वाली स्थानीय सलाह",
    sathiTitle: "साथी • जन सेवा डिजिटल सहायक",
    sathiSubtitle: "उत्तर प्रदेश सरकारी नियमों एवं लाइव ऑडिट पर आधारित",
    sathiBadge5: "5 भाषाएँ सक्रिय",
    sathiWelcomeText: "नमस्ते! मैं आपका डिजिटल सहायक साथी हूँ। आपके दस्तावेज़ों, छात्रवृत्ति नियमों या आय प्रमाण पत्र नवीनीकरण के बारे में पूछें।",
    chipFixName: "नाम की वर्तनी कैसे सुधारें?",
    chipFixNameQuery: "मैं अपने आय प्रमाण पत्र में नाम की भिन्नता कैसे सुधारूँ?",
    chipIncomeCap: "आय सीमा के क्या नियम हैं?",
    chipIncomeCapQuery: "यूपी पोस्ट-मैट्रिक ओबीसी छात्रवृत्ति के लिए वार्षिक आय सीमा क्या है?",
    chipValidityRule: "आय प्रमाण पत्र की 3-वर्षीय वैधता?",
    chipValidityRuleQuery: "उत्तर प्रदेश में आय प्रमाण पत्र कितने दिनों तक मान्य रहता है?",
    chatInputPlaceholder: "हिंदी, भोजपुरी, अवधी, उर्दू या अंग्रेजी में प्रश्न पूछें...",
    sendChatBtn: "भेजें",
    listenLabel: "सुनें",
    chatErrorPrefix: "क्षमा करें, सेवा में त्रुटि आई:",
    speechUnsupportedMsg: "इस ब्राउज़र में वॉइस इनपुट समर्थित नहीं है। कृपया क्लिप बटन से ऑडियो अपलोड करें।",
    voiceTranscribeError: "रिकॉर्डिंग समझ नहीं आई। आप अपना सवाल लिख सकते हैं।",
    step3LockedTitle: "आवेदन दाखिला अभी लॉक है",
    step3LockedDesc: "आवेदन पैक खोलने के लिए दूसरे चरण में दस्तावेज़ों की जाँच पूरी करें।",
    btnResolveRejections: "त्रुटि सुधार हेतु चरण 2 पर जाएँ",
    step3UnlockedHeading: "पूर्व-सत्यापित उत्तर प्रदेश योजना आवेदन",
    step3UnlockedSub: "अपने दस्तावेज़ों की जानकारी जाँचें। पैक डाउनलोड करें या अभ्यास आवेदन जमा करें।",
    formLblName: "पूर्ण कानूनी नाम:",
    formLblScheme: "लक्षित कल्याण योजना:",
    formLblIncome: "सत्यापित वार्षिक आय:",
    formLblCategory: "जाति एवं निवास:",
    formLblFamilyId: "UP Family ID:",
    formLblCsc: "अधिकृत जन सेवा केंद्र (CSC):",
    incomeUnspecified: "अनिर्दिष्ट",
    cscPrefix: "जन सेवा केंद्र, तहसील सदर",
    perYearSuffix: "/ वर्ष",
    btnFileAppText: "पुष्टि करें एवं ई-डिस्ट्रिक्ट पर दाखिल करें (सिमुलेटेड)",
    filingLabel: "अभ्यास रसीद तैयार हो रही है…",
    receiptSubmittedBadge: "पूर्व-जाँच पैकेज तैयार",
    receiptHeading: "सैंडबॉक्स पूर्व-जाँच रसीद",
    receiptTrackingPrefix: "ट्रैकिंग नंबर:",
    btnDownloadAppPdfText: "भरा हुआ आवेदन पत्र (PDF)",
    btnDownloadReceiptPdfText: "सैंडबॉक्स रसीद पीडीएफ",
    drawerTitle: "तकनीकी ऑडिट ट्रेस एवं टेलीमेट्री",
    drawerArchHeading: "आर्किटेक्चर एवं सक्रिय प्रदाता",
    drawerArchBody: "सख्त न्यूरो-सिम्बोलिक पृथक्करण: Gemini Vision (Groq Llama-4 Scout और Tesseract-OCR फ़ॉलबैक के साथ) संरचित JSON निकालता है; सभी पात्रता सीमाएँ, आयु और तिथि नियम शुद्ध Python में चलते हैं।",
    drawerLocalOcrLbl: "स्थानीय Tesseract-OCR टेक्स्ट (RAM)",
    drawerIdLbl: "पहचान पत्र OCR स्कीमा (मास्क किया गया)",
    drawerIncomeLbl: "आय प्रमाण पत्र OCR स्कीमा (सीधा किया गया)",
    drawerHwLbl: "हस्तलिखित पर्ची स्कीमा",
    drawerSuppLbl: "सहायक दस्तावेज़ स्कीमा",
    drawerChecksLbl: "नियम इंजन सत्यापन जाँच",
    footerTitle: "ई-साथी · उत्तर प्रदेश की योजनाओं का डेमो",
    footerSub: "सिमुलेटेड ई-डिस्ट्रिक्ट मिशन मोड प्रोजेक्ट एवं एक परिवार, एक पहचान पहल",
    footerPoweredBy: "Google GenAI + Edge-TTS + Tesseract-OCR + ReportLab द्वारा संचालित",
    btnWelcomeGuide: "मार्गदर्शिका",
    welcomeTitle: "ई-साथी यूपी कल्याण पोर्टल पर आपका स्वागत है",
    welcomeSubtitle: "आवेदन जमा करने से पहले योजना पात्रता और दस्तावेज़ जांचें ताकि आपका फॉर्म अस्वीकृत न हो।",
    welcomeLangStep: "1. अपनी पसंदीदा भाषा चुनें / Choose Language",
    welcomePathStep: "2. आप कैसे शुरुआत करना चाहेंगे?",
    welcomeFamilyTitle: "फैमिली आईडी से जांचें",
    welcomeFamilyDesc: "अपनी यूपी फैमिली आईडी दर्ज करें और तुरंत देखें कि आपका परिवार किन योजनाओं के लिए पात्र है।",
    welcomeDirectTitle: "सीधे दस्तावेज़ अपलोड करके जांचें",
    welcomeDirectDesc: "फैमिली आईडी नहीं है? योजना चुनें और तुरंत जांच के लिए अपने दस्तावेज़ अपलोड करें।",
    welcomeStartArrow: "यहाँ से शुरू करें →",
    welcomeUploadArrow: "दस्तावेज़ अपलोड करें →",
  },
  bho: {
    auditRetry: "जाँच पूरा ना हो पावल। कागज तैयार बा, फेर कोशिश करीं।",
    noSchemeFound: "कवनो योजना ना मिलल। योजना के नाम भा दोसर शब्द लिखीं।",
    certExpired: "आय प्रमाणपत्र समाप्त (> 3 वर्ष)",
    certValid: "आय प्रमाणपत्र मान्य (≤ 3 वर्ष)",
    otherSite: "एग्रीस्टैक / एमएसएमई लिंक",
    officialSite: "सरकारी वेबसाइट",
    applyPortal: "आवेदन पोर्टल",
    certificateRuleCriteria: "आय और जाति प्रमाणपत्र जारी होने से 3 वर्ष तक मान्य",
    certificateRule: "यूपी प्रमाणपत्र नियम",
    up_vishwakarma_2Criteria: "25 व्यवसाय, टूलकिट के लिए 24 महीने का अंतराल",
    up_cm_yuvaCriteria: "आयु 21–40 वर्ष, कक्षा 8 या अधिक, कौशल प्रमाणपत्र आवश्यक",
    up_krishak_durghatnaCriteria: "आयु 18–70 वर्ष, दावा अधिकतम 75 दिन में",
    up_pm_kisan_agristackCriteria: "यूपी खतौनी में दर्ज भूस्वामी, गैर-करदाता",
    up_samuhik_vivahCriteria: "वधू की आयु ≥ 18 वर्ष, आय ≤ ₹3,00,000",
    up_kanya_sumangalaCriteria: "आय ≤ ₹3,00,000, अधिकतम 2 बच्चे",
    up_widow_pensionCriteria: "विधवा, आयु ≥ 18 वर्ष, आय ≤ ₹2,00,000",
    up_divyang_pensionCriteria: "दिव्यांगता ≥ 40%, ग्रामीण ₹46,080 / शहरी ₹56,460",
    up_old_age_pensionCriteria: "आयु ≥ 60 वर्ष, ग्रामीण ₹46,080 / शहरी ₹56,460",
    up_post_matric_sc_stCriteria: "दसवीं के बाद, आय ≤ ₹2,50,000",
    up_post_matric_obcCriteria: "दसवीं के बाद, आय ≤ ₹2,00,000",
    expiredAudit: "जाँच के समय पूरा हो गइल बा। फाइल फेर चुनीं आ जाँच करीं।",
    up_post_matric_obc: "दशमोत्तर छात्रवृत्ति (ओबीसी)",
    up_post_matric_sc_st: "दशमोत्तर छात्रवृत्ति (एससी/एसटी)",
    up_kanya_sumangala: "मुख्यमंत्री कन्या सुमंगला योजना",
    up_old_age_pension: "वृद्धावस्था पेंशन",
    up_widow_pension: "निराश्रित महिला पेंशन",
    up_divyang_pension: "दिव्यांगजन पेंशन",
    up_samuhik_vivah: "मुख्यमंत्री सामूहिक विवाह योजना",
    up_pm_kisan_agristack: "पीएम-किसान और यूपी एग्रीस्टैक",
    up_krishak_durghatna: "मुख्यमंत्री कृषक दुर्घटना कल्याण योजना",
    up_cm_yuva: "मुख्यमंत्री युवा उद्यमी विकास अभियान",
    up_vishwakarma_2: "विश्वकर्मा श्रम सम्मान योजना 2.0",
    loadingServer: "सेवा शुरू होत बा…",
    loadingFamilies: "नमूना परिवार लोड होत बा…",
    loadingSlots: "जरूरी कागज लोड होत बा…",
    applicant: "आवेदक",
    maskStage: "1. पहचान के जानकारी छिपावल",
    blurStage: "2. धुंधला हिस्सा के जाँच",
    ocrStage: "3. फोटो से लिखाई पढ़ल",
    ruleStage: "4. नियम से जाँच",
    kitFiles: "भरल आवेदन आ क्रम से कागज",
    kitForm: "आवेदन के खंड आ कागज के सूची",
    copyHelp: "जानकारी सरकारी पोर्टल के क्रम में बा।",
    zipShort: "पोर्टल खातिर ZIP",
    anotherQuestion: "दोसरा सदस्य भा परिवार आईडी जाँचल चाहीं?",
    listening: "सुनत बानी… अब बोलीं।",
    preflight: "पहिले के जाँच",
    vision: "फोटो से लिखाई",
    rulesLabel: "पात्रता नियम",
    retained: "ऑडिट देखे के समय",
    privacyProof: "गोपनीयता जाँच · एआई के भेजल फोटो",
    privacyInfo: "ऑडिट नतीजा आ डाउनलोड फाइल एन्क्रिप्टेड बा आ 10 मिनट ले मिलेला।",
    privacyRules: "फोटो से जानकारी एआई पढ़ेला। पात्रता पायथन के नियम तय करेला।",
    waiting: "जाँच के इंतजार…",
    economics: "खरचा आ अनुमानित समय बचत",
    costPer: "हर आवेदन के खरचा",
    citizens: "10,000 नागरिक",
    tokens: "फोटो जाँच टोकन",
    savedDays: "तहसील के अनुमानित बचल दिन",
    presets: "सीमा जाँच के उदाहरण",
    student: "दसवीं के बाद पढ़ाई जारी",
    hasLand: "खतौनी बा",
    claimDays: "दावा कइले केतना दिन भइल",
    toolkit: "पेशा / टूलकिट के बाद महीना",
    eligible: "पात्र योजना",
    benefitPool: "कुल सालाना लाभ",
    evaluation: "गणना के समय",
    policyTable: "सभ 11 योजना के पात्रता सीमा देखीं",
    general: "सामान्य",
    generalEws: "सामान्य / ईडब्ल्यूएस",
    policyButton: "योजना के नियम आ पात्रता जाँच",
    sandboxLabel: "नमूना परिवार आईडी आजमाईं (20 परिवार)",
    registryLabel: "परीक्षण रजिस्टर · उत्तर प्रदेश के 20 नमूना परिवार",
    replay: "फेर सुनीं",
    stopAudio: "रोकीं",
    voiceOff: "बोल के मदद बंद बा",
    voiceOn: "बोल के मदद चालू बा",
    benefitTotal: "कुल मिल सके वाला लाभ",
    benefitSubtitle: "परिवार आईडी के हिसाब से कुल लाभ",
    matchedSchemes: "पात्र योजना",
    matchedMembers: "सत्यापित परिवार के सदस्यन खातिर",
    blockedCases: "पहिले से चिन्हाइल अपात्र मामला",
    blockedSubtitle: "सीमा आ पात्रता के पहिले जाँच",
    demoPanel: "निर्णायक लोग खातिर परीक्षण",
    demoHelp: "नमूना चुन के कागज के जाँच करीं।",
    demoBlur: "धुंधला नमूना चुनीं",
    demoObc: "सही ओबीसी नमूना चुनीं",
    demoWidow: "सही विधवा पेंशन नमूना चुनीं",
    kitTitle: "पोर्टल पर आवेदन के कागज आ सरकारी लिंक",
    kitDesc: "कागज पोर्टल के आकार आ रूप में तइयार बा।",
    zipLabel: "सभ कागज डाउनलोड करीं (.ZIP)",
    pdfLabel: "भरल आवेदन डाउनलोड करीं (.PDF)",
    linkTitle: "सरकारी पोर्टल पर खुद आवेदन करीं",
    copyPanel: "पोर्टल के क्रम में जानकारी कॉपी करीं",
    anotherMember: "एह परिवार के दोसरा सदस्य के जाँच करीं",
    anotherId: "दूसर परिवार आईडी जाँचीं",
    simHeading: "यूपी योजना के नियम आ पात्रता जाँच",
    closeModal: "बंद करीं ✕",
    ageYears: "उमिर (साल)",
    annualIncome: "सालाना कमाई (₹)",
    certAge: "आय प्रमाणपत्र के उमिर (साल)",
    disability: "दिव्यांगता (%)",
    category: "जाति वर्ग",
    residence: "रहे के इलाका",
    rural: "गाँव",
    urban: "शहर",
    gender: "लिंग",
    male: "पुरुष",
    female: "महिला",
    marital: "बियाह के स्थिति",
    single: "अविवाहित",
    married: "विवाहित",
    widow: "विधवा",
    slots: "कुल {total} कागज, {required} जरूरी",
    copy: "कॉपी करीं",
    manualCopy: "चुनल बा — कॉपी करीं",
    copied: "कॉपी हो गइल",
    govTagline: "उत्तर प्रदेश सरकार | Government of Uttar Pradesh",
    skipToMain: "मुख्य सामग्री पर जाईं",
    darkModeLabel: "डार्क मोड",
    lightModeLabel: "लाइट मोड",
    navHomeLabel: "होम",
    btnBackHome: "होम",
    btnBackToStep1: "चरण 1 पर वापस जाएँ (परिवार एवं योजना)",
    btnBackToStep2: "चरण 2 पर वापस जाएँ (दस्तावेज़ ऑडिट)",
    homeHeroBadge: "यूपी परिवार आईडी · योजना के डेमो",
    homeHeroTitle: "आवेदन से पहले योजना पात्रता और दस्तावेज़ सत्यापित करें",
    homeHeroSub: "अपनी फैमिली आईडी से पात्र यूपी योजनाएं खोजें या ई-डिस्ट्रिक्ट जमा करने से पहले धुंधलापन, समाप्ति तिथि और नाम की त्रुटि पकड़ने के लिए सीधे दस्तावेज़ जांचें।",
    homeCtaFamily: "यूपी फैमिली आईडी से शुरू करें",
    homeCtaDirect: "सीधे दस्तावेज़ जांचें",
    carouselHeading: "प्रमुख यूपी कल्याण योजनाएं",
    homePillar1Title: "1. प्री-फ़्लाइट धुंधलापन एवं गोपनीयता",
    homePillar1Desc: "स्थानीय स्तर पर धुंधले हिस्से जांचता है और Vision OCR से पहले 12-अंकीय आईडी नंबर छुपाता है।",
    homePillar2Title: "2. सटीक यूपी सरकारी नियम",
    homePillar2Desc: "आय सीमा, 3-वर्षीय प्रमाणपत्र वैधता, आयु और नाम मिलान की 100% जांच सत्यापित Python में होती है।",
    homePillar3Title: "3. पोर्टल-रेडी PDF एवं ZIP पैक",
    homePillar3Desc: "KB-सीमित दस्तावेज़, देवनागरी-सुरक्षित भरा फॉर्म और कॉपी-पेस्ट सहायता पैनल डाउनलोड करें।",
    portalHeading: "यूपी परिवार पहचान नागरिक सह-पायलट",
    portalSubheading: "समाज कल्याण एवं राजस्व विभाग • सिमुलेटेड ई-डिस्ट्रिक्ट पोर्टल",
    btnTraceLabel: "तकनीकी ऑडिट ट्रेस",
    step1Title: "चरण 1",
    step1Desc: "नागरिक जानकारी",
    step2Title: "चरण 2",
    step2Desc: "जांच आउर साथी सहायक",
    step3Title: "चरण 3",
    step3Desc: "जाँचीं आ डाउनलोड करीं",
    s1Heading: "यूपी परिवार पहचान (एक परिवार, एक पहचान) खोज",
    s1Subheading: "डेमो खातिर नमूना परिवार आईडी चुनीं। निजी जानकारी मत भरीं।",
    familyIdPlaceholder: "जइसे UP-FID-2026-881942",
    btnVerifyFamily: "पहचान जांच करीं",
    verifyingLabel: "जांच हो रहल बा...",
    testFamilyHint: "आधिकारिक परीक्षण फैमिली आईडी:",
    familyNotFoundMsg: "परिवार पहचान संख्या ना मिलल। कृपया सही फैमिली आईडी दर्ज करीं।",
    familyEmptyMsg: "कृपया सही UP Family ID भा राशन कार्ड दर्ज करीं।",
    noFamilyPromptBold: "का रउआ लगे UP Family ID नइखे?",
    noFamilyPrompt: "सीधे कागजात जांच करे के बा?",
    btnDirectModeText: "कागजात सीधे अपलोड करीं",
    hHeadLabel: "परिवार के मुखिया",
    hLocationLabel: "जिला आ तहसील",
    hCategoryLabel: "जाति आ क्षेत्र",
    hIncomeLabel: "कमाई स्थिति",
    hIncomePending: "कागजात जांच बाकी बा",
    hRationLabel: "राशन कार्ड नंबर",
    householdMembersHeading: "परिवार के सदस्य आउर सरकारी योजना",
    proactiveDiscoveredSuffix: "योजना के लाभ मिल सकेला",
    thNameRelation: "नाम आउर नाता",
    thAgeGender: "उमिर आ लिंग",
    thOccupation: "काम-धंधा",
    thSchemes: "उपलब्ध सरकारी योजना",
    thAction: "कार्रवाई",
    noActiveSchemes: "कवनो सक्रिय योजना नइखे",
    btnApplyCoPilot: "आवेदन करीं",
    yrsLabel: "साल",
    activeCitizenApp: "नागरिक आवेदन जारी",
    modeBadgeHousehold: "पारिवारिक सदस्य आवेदन",
    modeBadgeDirect: "सीधा नागरिक मोड",
    directApplicantName: "सीधा नागरिक आवेदक",
    targetSchemePrefix: "योजना:",
    directSchemeLabel: "लक्षित योजना:",
    directCategoryLabel: "वर्ग/जाति:",
    directAreaLabel: "इलाका:",
    dropIdTitle: "नागरिक पहचान पत्र *",
    dropIdSubtitle: "आधार कार्ड भा वोटर आईडी",
    dropRequiredBadge: "जरूरी",
    dropOptionalBadge: "ऐच्छिक",
    dropPromptClick: "क्लिक करीं भा खींच के छोड़ीं",
    btnRemove: "हटाईं",
    dropIncomeTitle: "आय प्रमाण पत्र *",
    dropIncomeSubtitle: "तहसील राजस्व विभाग",
    dropHwTitle: "कालेज के रसीद",
    dropHwSubtitle: "हाथ से लिखल पर्ची",
    dropSuppTitle: "अतिरिक्त कागजात",
    dropSuppSubtitle: "जाति / निवास / पासबुक",
    btnRunAuditText: "कागजात के जांच शुरू करीं",
    auditingLabel: "कागजात के जांच चल रहल बा...",
    missingDocsError: "जांच से पहिले कृपया पहचान पत्र आउर आय प्रमाण पत्र दुनो अपलोड करीं।",
    telemetryStripTitle: "स्थानीय सुरक्षा आ टेलीमेट्री",
    lblIdZoneMask: "पहचान मास्क:",
    badgeMaskStatus: "सुरक्षित कइल गइल",
    lblIdBlurQuality: "साफ-सफाई स्तर:",
    lblDeskewAngle: "सीधा कइल कोण:",
    lblGovPortalSize: "फाइल के साइज:",
    blurryTag: "धुंधला",
    cleanTag: "साफ",
    deskewCorrectedTag: "सीधा कइल गइल",
    portalUnder100Tag: "(<= 100 KB)",
    rejectionRisksTitle: "अस्वीकृति के खतरा बा",
    readinessScorePrefix: "तैयारी स्कोर:",
    actionRequiredTitle: "सरकारी पोर्टल पर जमा करे से पहिले सुधार करीं",
    submittingNowWarning: "अभी जमा करब त फार्म खारिज हो जाई। पहिले ई कमी ठीक करीं:",
    lblExactObservation: "का देखल गइल:",
    lblThreshold: "नियम:",
    lblHowToFix: "सुधार के उपाय:",
    appReadyTitle: "रउआ के आवेदन पैक तइयार बा",
    readyToSubmitTitle: "मदद से आवेदन करे के पैकेज तइयार बा",
    readyDesc: "नाम सही बा, आय सीमा में बा आउर प्रमाण पत्र वैध बा।",
    btnProceedToFile: "फार्म देखे आ जमा करे खातिर आगे बढ़ीं",
    audioAdvisoryTitle: "भोजपुरी आवाज में सलाह",
    sathiTitle: "साथी • रउआ सेवा में डिजिटल मददगार",
    sathiSubtitle: "यूपी सरकार के नियम आ लाइव जांच पर आधारित",
    sathiBadge5: "5 भाषा चालू बा",
    sathiWelcomeText: "प्रणाम! हम राउर डिजिटल सहायक साथी हईं। कागजात आ सरकारी योजना के नियम के बारे में जवन मन करे पूछ लीं।",
    chipFixName: "नांव में गलती कइसे सुधारीं?",
    chipFixNameQuery: "हम अपना आय प्रमाण पत्र में नांव के गलती कइसे सुधारीं?",
    chipIncomeCap: "कमाई के सीमा का बा?",
    chipIncomeCapQuery: "यूपी पोस्ट-मैट्रिक ओबीसी छात्रवृत्ति खातिर सालाना कमाई सीमा का बा?",
    chipValidityRule: "आय प्रमाण पत्र 3 साल खातिर बा?",
    chipValidityRuleQuery: "उत्तर प्रदेश में आय प्रमाण पत्र केतना दिन वैध रहेला?",
    chatInputPlaceholder: "भोजपुरी, हिंदी, अवधी, उर्दू भा अंग्रेजी में सवाल पूछीं...",
    sendChatBtn: "भेजीं",
    listenLabel: "सुनीं",
    chatErrorPrefix: "माफ़ करीं, सेवा में दिक्कत आइल:",
    speechUnsupportedMsg: "एह ब्राउज़र में बोल के लिखे के सुविधा नइखे। कृपया क्लिप बटन से ऑडियो अपलोड करीं।",
    voiceTranscribeError: "रिकॉर्डिंग समझ में ना आइल। रउआ आपन सवाल लिख सकत बानी।",
    step3LockedTitle: "फार्म जमा कइल अभी बंद बा",
    step3LockedDesc: "आवेदन पैक खोले खातिर दूसरा चरण में कागज के जाँच पूरा करीं।",
    btnResolveRejections: "कागजात सुधारे खातिर चरण 2 पर जाईं",
    step3UnlockedHeading: "भरल उत्तर प्रदेश सरकारी फार्म",
    step3UnlockedSub: "कागज के जानकारी देख लीं। पैक डाउनलोड करीं भा अभ्यास आवेदन जमा करीं।",
    formLblName: "पूरा नाम:",
    formLblScheme: "सरकारी योजना:",
    formLblIncome: "सालाना कमाई:",
    formLblCategory: "जाति आ निवास:",
    formLblFamilyId: "परिवार पहचान:",
    formLblCsc: "जन सेवा केंद्र (CSC):",
    incomeUnspecified: "अस्पष्ट",
    cscPrefix: "जन सेवा केंद्र, तहसील सदर",
    perYearSuffix: "/ साल",
    btnFileAppText: "ई-डिस्ट्रिक्ट पर जमा करीं (सिमुलेटेड)",
    filingLabel: "अभ्यास रसीद तइयार होत बा…",
    receiptSubmittedBadge: "जाँच के पैकेज तइयार बा",
    receiptHeading: "सैंडबॉक्स जाँच रसीद",
    receiptTrackingPrefix: "रसीद नंबर:",
    btnDownloadAppPdfText: "आवेदन फार्म (PDF)",
    btnDownloadReceiptPdfText: "सैंडबॉक्स रसीद पीडीएफ",
    drawerTitle: "तकनीकी जांच पड़ताल",
    drawerArchHeading: "आर्किटेक्चर आ सक्रिय प्रदाता",
    drawerArchBody: "सख्त न्यूरो-सिम्बोलिक व्यवस्था: Gemini Vision (Groq आ Tesseract-OCR बैकअप के साथ) डेटा निकालेला; सब नियम Python में चलेला।",
    drawerLocalOcrLbl: "स्थानीय Tesseract-OCR टेक्स्ट (RAM)",
    drawerIdLbl: "पहचान पत्र स्कीमा (मास्क)",
    drawerIncomeLbl: "आय प्रमाण पत्र स्कीमा",
    drawerHwLbl: "हाथ से लिखल पर्ची स्कीमा",
    drawerSuppLbl: "सहायक कागजात स्कीमा",
    drawerChecksLbl: "नियम इंजन जांच रिपोर्ट",
    footerTitle: "ई-साथी · उत्तर प्रदेश के योजना के डेमो",
    footerSub: "सिमुलेटेड ई-डिस्ट्रिक्ट आउर एक परिवार, एक पहचान मिशन",
    footerPoweredBy: "Google GenAI + Edge-TTS + Tesseract-OCR + ReportLab से संचालित",
    btnWelcomeGuide: "सहायता",
    welcomeTitle: "ई-साथी यूपी कल्याण पोर्टल पर रउआ स्वागत बा",
    welcomeSubtitle: "फार्म जमा करे से पहिले योजना पात्रता आ कागजात जाँच लीं ताकि आवेदन रद्द ना होखे।",
    welcomeLangStep: "1. आपन भाषा चुनीं / Choose Language",
    welcomePathStep: "2. रउआ कइसे शुरुआत करे के चाहब?",
    welcomeFamilyTitle: "फैमिली आईडी से जाँचीं",
    welcomeFamilyDesc: "आपन यूपी फैमिली आईडी डालीं आ देखीं कि रउआ परिवार के लोग कवन योजना खातिर पात्र बा।",
    welcomeDirectTitle: "सीधे कागजात अपलोड करके जाँचीं",
    welcomeDirectDesc: "फैमिली आईडी नइखे? योजना चुनीं आ तुरंत जाँच खातिर आपन कागजात अपलोड करीं।",
    welcomeStartArrow: "इहाँ से शुरू करीं →",
    welcomeUploadArrow: "कागजात अपलोड करीं →",
  },
  awa: {
    auditRetry: "जाँच पूरी न होइ सकी। कागज तैयार हैं, फेर कोशिश करौ।",
    noSchemeFound: "कउनो योजना नाहीं मिली। योजना का नाम या दूसर शब्द लिखौ।",
    certExpired: "आय प्रमाणपत्र समाप्त (> 3 वर्ष)",
    certValid: "आय प्रमाणपत्र मान्य (≤ 3 वर्ष)",
    otherSite: "एग्रीस्टैक / एमएसएमई लिंक",
    officialSite: "सरकारी वेबसाइट",
    applyPortal: "आवेदन पोर्टल",
    certificateRuleCriteria: "आय और जाति प्रमाणपत्र जारी होने से 3 वर्ष तक मान्य",
    certificateRule: "यूपी प्रमाणपत्र नियम",
    up_vishwakarma_2Criteria: "25 व्यवसाय, टूलकिट के लिए 24 महीने का अंतराल",
    up_cm_yuvaCriteria: "आयु 21–40 वर्ष, कक्षा 8 या अधिक, कौशल प्रमाणपत्र आवश्यक",
    up_krishak_durghatnaCriteria: "आयु 18–70 वर्ष, दावा अधिकतम 75 दिन में",
    up_pm_kisan_agristackCriteria: "यूपी खतौनी में दर्ज भूस्वामी, गैर-करदाता",
    up_samuhik_vivahCriteria: "वधू की आयु ≥ 18 वर्ष, आय ≤ ₹3,00,000",
    up_kanya_sumangalaCriteria: "आय ≤ ₹3,00,000, अधिकतम 2 बच्चे",
    up_widow_pensionCriteria: "विधवा, आयु ≥ 18 वर्ष, आय ≤ ₹2,00,000",
    up_divyang_pensionCriteria: "दिव्यांगता ≥ 40%, ग्रामीण ₹46,080 / शहरी ₹56,460",
    up_old_age_pensionCriteria: "आयु ≥ 60 वर्ष, ग्रामीण ₹46,080 / शहरी ₹56,460",
    up_post_matric_sc_stCriteria: "दसवीं के बाद, आय ≤ ₹2,50,000",
    up_post_matric_obcCriteria: "दसवीं के बाद, आय ≤ ₹2,00,000",
    expiredAudit: "जाँच क समय पूरा होइ गवा। फाइल फेर चुना अउर जाँच करा।",
    up_post_matric_obc: "दशमोत्तर छात्रवृत्ति (ओबीसी)",
    up_post_matric_sc_st: "दशमोत्तर छात्रवृत्ति (एससी/एसटी)",
    up_kanya_sumangala: "मुख्यमंत्री कन्या सुमंगला योजना",
    up_old_age_pension: "वृद्धावस्था पेंशन",
    up_widow_pension: "निराश्रित महिला पेंशन",
    up_divyang_pension: "दिव्यांगजन पेंशन",
    up_samuhik_vivah: "मुख्यमंत्री सामूहिक विवाह योजना",
    up_pm_kisan_agristack: "पीएम-किसान और यूपी एग्रीस्टैक",
    up_krishak_durghatna: "मुख्यमंत्री कृषक दुर्घटना कल्याण योजना",
    up_cm_yuva: "मुख्यमंत्री युवा उद्यमी विकास अभियान",
    up_vishwakarma_2: "विश्वकर्मा श्रम सम्मान योजना 2.0",
    loadingServer: "सेवा शुरू होत अहै…",
    loadingFamilies: "नमूना परिवार लोड होत अहैं…",
    loadingSlots: "जरूरी कागज लोड होत अहैं…",
    applicant: "आवेदक",
    maskStage: "1. पहचान क जानकारी छिपावब",
    blurStage: "2. धुंधरे हिस्सन क जाँच",
    ocrStage: "3. फोटो से लिखाई पढ़ब",
    ruleStage: "4. नियम से जाँच",
    kitFiles: "भरा आवेदन अउर क्रम से कागज",
    kitForm: "आवेदन के खंड अउर कागज क सूची",
    copyHelp: "जानकारी सरकारी पोर्टल के क्रम मा अहै।",
    zipShort: "पोर्टल खातिर ZIP",
    anotherQuestion: "दूसर सदस्य या परिवार आईडी जाँचब चाहत हया?",
    listening: "सुनत अही… अब बोला।",
    preflight: "पहिली जाँच",
    vision: "फोटो से लिखाई",
    rulesLabel: "पात्रता नियम",
    retained: "ऑडिट देखै का समय",
    privacyProof: "गोपनीयता जाँच · एआई का भेजी फोटो",
    privacyInfo: "ऑडिट नतीजे अउर डाउनलोड फाइलें एन्क्रिप्टेड हैं अउर 10 मिनट तक मिलत हैं।",
    privacyRules: "फोटो से जानकारी एआई पढ़त है। पात्रता पायथन के नियम तय करत हैं।",
    waiting: "जाँच क इंतजार…",
    economics: "खरचा अउर अनुमानित समय बचत",
    costPer: "हर आवेदन क खरचा",
    citizens: "10,000 नागरिक",
    tokens: "फोटो जाँच टोकन",
    savedDays: "तहसील के अनुमानित बचे दिन",
    presets: "सीमा जाँच के उदाहरण",
    student: "दसवीं के बाद पढ़ाई जारी",
    hasLand: "खतौनी अहै",
    claimDays: "दावा कीन्हे केतने दिन भए",
    toolkit: "पेशा / टूलकिट के बाद महीना",
    eligible: "पात्र योजना",
    benefitPool: "कुल सालाना लाभ",
    evaluation: "गणना क समय",
    policyTable: "सभै 11 योजना क पात्रता सीमा देखा",
    general: "सामान्य",
    generalEws: "सामान्य / ईडब्ल्यूएस",
    policyButton: "योजना के नियम अउर पात्रता जाँच",
    sandboxLabel: "नमूना परिवार आईडी आजमावा (20 परिवार)",
    registryLabel: "परीक्षण रजिस्टर · उत्तर प्रदेश के 20 नमूना परिवार",
    replay: "फेर सुना",
    stopAudio: "रोका",
    voiceOff: "बोल के मदद बंद अहै",
    voiceOn: "बोल के मदद चालू अहै",
    benefitTotal: "कुल मिल सकइ वाला लाभ",
    benefitSubtitle: "परिवार आईडी के हिसाब से कुल लाभ",
    matchedSchemes: "पात्र योजनाएँ",
    matchedMembers: "सत्यापित परिवार के सदस्यन खातिर",
    blockedCases: "पहिले चिन्हे गए अपात्र मामले",
    blockedSubtitle: "सीमा अउर पात्रता क पहिली जाँच",
    demoPanel: "निर्णायकन खातिर परीक्षण",
    demoHelp: "नमूना चुनि के कागज जाँचा।",
    demoBlur: "धुंधला नमूना चुना",
    demoObc: "सही ओबीसी नमूना चुना",
    demoWidow: "सही विधवा पेंशन नमूना चुना",
    kitTitle: "पोर्टल प आवेदन के कागज अउर सरकारी लिंक",
    kitDesc: "कागज पोर्टल के आकार अउर रूप मा तइयार अहैं।",
    zipLabel: "सब कागज डाउनलोड करा (.ZIP)",
    pdfLabel: "भरा आवेदन डाउनलोड करा (.PDF)",
    linkTitle: "सरकारी पोर्टल प खुद आवेदन करा",
    copyPanel: "पोर्टल के क्रम मा जानकारी कॉपी करा",
    anotherMember: "एह परिवार के दूसर सदस्य क जाँच करा",
    anotherId: "दूसर परिवार आईडी जाँचा",
    simHeading: "यूपी योजना के नियम अउर पात्रता जाँच",
    closeModal: "बंद करा ✕",
    ageYears: "उमिर (साल)",
    annualIncome: "साल भर क कमाई (₹)",
    certAge: "आय प्रमाणपत्र क उमिर (साल)",
    disability: "दिव्यांगता (%)",
    category: "जाति वर्ग",
    residence: "रहइ क इलाका",
    rural: "गाँव",
    urban: "शहर",
    gender: "लिंग",
    male: "पुरुष",
    female: "महिला",
    marital: "ब्याह क स्थिति",
    single: "अविवाहित",
    married: "विवाहित",
    widow: "विधवा",
    slots: "कुल {total} कागज, {required} जरूरी",
    copy: "कॉपी करा",
    manualCopy: "चुना अहै — कॉपी करौ",
    copied: "कॉपी होइ गवा",
    govTagline: "उत्तर प्रदेश सरकार | Government of Uttar Pradesh",
    skipToMain: "मुख्य सामग्री पर जावा",
    darkModeLabel: "डार्क मोड",
    lightModeLabel: "लाइट मोड",
    navHomeLabel: "होम",
    btnBackHome: "होम",
    btnBackToStep1: "चरण 1 पर वापस जाएँ (परिवार एवं योजना)",
    btnBackToStep2: "चरण 2 पर वापस जाएँ (दस्तावेज़ ऑडिट)",
    homeHeroBadge: "यूपी परिवार आईडी · योजनन का डेमो",
    homeHeroTitle: "आवेदन से पहले योजना पात्रता और दस्तावेज़ सत्यापित करें",
    homeHeroSub: "अपनी फैमिली आईडी से पात्र यूपी योजनाएं खोजें या ई-डिस्ट्रिक्ट जमा करने से पहले धुंधलापन, समाप्ति तिथि और नाम की त्रुटि पकड़ने के लिए सीधे दस्तावेज़ जांचें।",
    homeCtaFamily: "यूपी फैमिली आईडी से शुरू करें",
    homeCtaDirect: "सीधे दस्तावेज़ जांचें",
    carouselHeading: "प्रमुख यूपी कल्याण योजनाएं",
    homePillar1Title: "1. प्री-फ़्लाइट धुंधलापन एवं गोपनीयता",
    homePillar1Desc: "स्थानीय स्तर पर धुंधले हिस्से जांचता है और Vision OCR से पहले 12-अंकीय आईडी नंबर छुपाता है।",
    homePillar2Title: "2. सटीक यूपी सरकारी नियम",
    homePillar2Desc: "आय सीमा, 3-वर्षीय प्रमाणपत्र वैधता, आयु और नाम मिलान की 100% जांच सत्यापित Python में होती है।",
    homePillar3Title: "3. पोर्टल-रेडी PDF एवं ZIP पैक",
    homePillar3Desc: "KB-सीमित दस्तावेज़, देवनागरी-सुरक्षित भरा फॉर्म और कॉपी-पेस्ट सहायता पैनल डाउनलोड करें।",
    portalHeading: "यूपी परिवार पहचान नागरिक सह-पायलट",
    portalSubheading: "समाज कल्याण एवं राजस्व विभाग • सिमुलेटेड ई-डिस्ट्रिक्ट पोर्टल",
    btnTraceLabel: "तकनीकी ऑडिट ट्रेस",
    step1Title: "पहिल चरण",
    step1Desc: "नागरिक पंजीकरण",
    step2Title: "दूसर चरण",
    step2Desc: "पड़ताल अउर साथी",
    step3Title: "तीसर चरण",
    step3Desc: "जाँचौ अउर डाउनलोड करौ",
    s1Heading: "यूपी परिवार पहचान (एक परिवार, एक पहचान) खोज",
    s1Subheading: "डेमो खातिर नमूना परिवार आईडी चुनौ। निजी जानकारी न भरौ।",
    familyIdPlaceholder: "जइसे UP-FID-2026-881942",
    btnVerifyFamily: "पहचान जांचौ",
    verifyingLabel: "जांच होत अहइ...",
    testFamilyHint: "सरकारी टेस्ट फैमिली आईडी:",
    familyNotFoundMsg: "परिवार पहचान संख्या नाहीं मिली। कृपया सही आईडी दर्ज करा।",
    familyEmptyMsg: "कृपया सही UP Family ID अथवा राशन कार्ड नंबर दर्ज करा।",
    noFamilyPromptBold: "का आपके लगे UP Family ID नाहीं बाटै?",
    noFamilyPrompt: "सीधे कागजात जांचे का चाहित हौ?",
    btnDirectModeText: "कागजात सीधे अपलोड करा",
    hHeadLabel: "परिवार का मुखिया",
    hLocationLabel: "जिला अउर तहसील",
    hCategoryLabel: "जाति अउर इलाका",
    hIncomeLabel: "कमाई के स्थिति",
    hIncomePending: "कागजात जांच बाकी अहइ",
    hRationLabel: "राशन कार्ड नंबर",
    householdMembersHeading: "परिवार के सदस्य अउर सरकारी योजनान के लाभ",
    proactiveDiscoveredSuffix: "सरकारी योजना मिली सकित हईं",
    thNameRelation: "नाम अउर संबंध",
    thAgeGender: "उमिर अउर लिंग",
    thOccupation: "कामकाज",
    thSchemes: "उपलब्ध योजनान",
    thAction: "कार्रवाई",
    noActiveSchemes: "कउनो योजना नाहीं बाटै",
    btnApplyCoPilot: "आवेदन करा",
    yrsLabel: "बरिस",
    activeCitizenApp: "नागरिक आवेदन चालू",
    modeBadgeHousehold: "पारिवारिक आवेदन",
    modeBadgeDirect: "सीधा नागरिक मोड",
    directApplicantName: "सीधा नागरिक आवेदक",
    targetSchemePrefix: "योजना:",
    directSchemeLabel: "लक्षित योजना:",
    directCategoryLabel: "वर्ग/जाति:",
    directAreaLabel: "इलाका:",
    dropIdTitle: "पहचान पत्र *",
    dropIdSubtitle: "आधार कार्ड अथवा वोटर कार्ड",
    dropRequiredBadge: "जरूरी",
    dropOptionalBadge: "मर्जी बाटै",
    dropPromptClick: "क्लिक करा अथवा खींच के धरा",
    btnRemove: "हटाव",
    dropIncomeTitle: "आय प्रमाण पत्र *",
    dropIncomeSubtitle: "तहसील से बनल",
    dropHwTitle: "कालेज दाखिला रसीद",
    dropHwSubtitle: "हाथ के लिखल पर्ची",
    dropSuppTitle: "अतिरिक्त कागजात",
    dropSuppSubtitle: "जाति / निवास / पासबुक",
    btnRunAuditText: "कागजात पूर्व-सत्यापन जांच चालू करा",
    auditingLabel: "कागजात के पड़ताल चलत अहइ...",
    missingDocsError: "जांच बदे कृपया पहचान पत्र अउर आय प्रमाण पत्र दुन्नो अपलोड करा।",
    telemetryStripTitle: "स्थानीय सुरक्षा अउर टेलीमेट्री",
    lblIdZoneMask: "पहचान मास्क:",
    badgeMaskStatus: "सुरक्षित कीन गवा",
    lblIdBlurQuality: "साफ लिखाई स्तर:",
    lblDeskewAngle: "सीधा कीन कोण:",
    lblGovPortalSize: "फाइल के साइज:",
    blurryTag: "धुंधला",
    cleanTag: "साफ",
    deskewCorrectedTag: "सीधा कीन गवा",
    portalUnder100Tag: "(<= 100 KB)",
    rejectionRisksTitle: "कागजात मा खोट मिली बाटै",
    readinessScorePrefix: "तैयारी स्कोर:",
    actionRequiredTitle: "सरकारी पोर्टल पर जमा करे से पहिले सुधार करा",
    submittingNowWarning: "अबहीं जमा करबो त फार्म खारिज होइ जाई। पहिले ई सुधार करा:",
    lblExactObservation: "का मिला अहइ:",
    lblThreshold: "नियम:",
    lblHowToFix: "सुधार का तरीका:",
    appReadyTitle: "आपक आवेदन पैक तैयार अहै",
    readyToSubmitTitle: "सहायता से आवेदन करै का पैकेज तैयार अहै",
    readyDesc: "नाम सही अहइ, कमाई सीमा मा बाटै अउर प्रमाण पत्र वैध अहइ।",
    btnProceedToFile: "फार्म देखे अउर जमा करे बदे आगे बढ़ा",
    audioAdvisoryTitle: "अवधी बोली मा सलाह",
    sathiTitle: "साथी • जन सेवा डिजिटल मददगार",
    sathiSubtitle: "यूपी सरकार के नियमन पर आधारित",
    sathiBadge5: "5 भाषा चालू बाटै",
    sathiWelcomeText: "राम-राम! हम आपके डिजिटल सहायक साथी अही। आपन कागजात अउर छात्रवृत्ति योजनान के बारे मा पूछ सकित हौ।",
    chipFixName: "नाम मा गलती कइसे सुधारी?",
    chipFixNameQuery: "हम आपन आय प्रमाण पत्र मा नाम के गलती कइसे सुधारी?",
    chipIncomeCap: "कमाई के नियम का बाटै?",
    chipIncomeCapQuery: "यूपी पोस्ट-मैट्रिक ओबीसी छात्रवृत्ति बदे सालाना आमदनी के सीमा का बाटै?",
    chipValidityRule: "आय प्रमाण पत्र 3 साल वैलिड अहइ?",
    chipValidityRuleQuery: "उत्तर प्रदेश मा आय प्रमाण पत्र केतने दिन वैध रहत अहइ?",
    chatInputPlaceholder: "अवधी, हिंदी, भोजपुरी, उर्दू अथवा अंग्रेजी मा सवाल पूछौ...",
    sendChatBtn: "भेजौ",
    listenLabel: "सुनौ",
    chatErrorPrefix: "माफ़ करा, सेवा मा रुकावट आइ:",
    speechUnsupportedMsg: "ई ब्राउज़र मा बोल के लिखे के सुविधा नाहीं बाटै। कृपया क्लिप बटन से ऑडियो अपलोड करा।",
    voiceTranscribeError: "रिकॉर्डिंग समझ मा नाहीं आइ। आप आपन सवाल लिखि सकत हय।",
    step3LockedTitle: "आवेदन दाखिला अबहीं बंद बाटै",
    step3LockedDesc: "आवेदन पैक खोलै खातिर दूसरे चरण मा कागज जँचवावौ।",
    btnResolveRejections: "कागजात सुधारे बदे चरण 2 पर जावा",
    step3UnlockedHeading: "सत्यापित उत्तर प्रदेश सरकारी फार्म",
    step3UnlockedSub: "आपन कागज देखि ल्या। पैक डाउनलोड करौ या अभ्यास आवेदन जमा करौ।",
    formLblName: "पूरा नाम:",
    formLblScheme: "सरकारी योजना:",
    formLblIncome: "सालाना आमदनी:",
    formLblCategory: "जाति अउर निवास:",
    formLblFamilyId: "परिवार पहचान:",
    formLblCsc: "जन सेवा केंद्र (CSC):",
    incomeUnspecified: "अस्पष्ट",
    cscPrefix: "जन सेवा केंद्र, तहसील सदर",
    perYearSuffix: "/ बरिस",
    btnFileAppText: "ई-डिस्ट्रिक्ट पर दाखिल करा (सिमुलेटेड)",
    filingLabel: "अभ्यास रसीद तैयार होत अहै…",
    receiptSubmittedBadge: "जाँच क पैकेज तइयार अहै",
    receiptHeading: "सैंडबॉक्स जाँच रसीद",
    receiptTrackingPrefix: "ट्रैकिंग नंबर:",
    btnDownloadAppPdfText: "भरा हुआ फार्म (PDF)",
    btnDownloadReceiptPdfText: "सैंडबॉक्स रसीद पीडीएफ",
    drawerTitle: "तकनीकी जांच पड़ताल",
    drawerArchHeading: "आर्किटेक्चर अउर सक्रिय प्रदाता",
    drawerArchBody: "सख्त न्यूरो-सिम्बोलिक व्यवस्था: Gemini Vision (Groq अउर Tesseract-OCR बैकअप के साथ) डेटा निकालत अहइ; सब नियम Python मा चलत हईं।",
    drawerLocalOcrLbl: "स्थानीय Tesseract-OCR टेक्स्ट (RAM)",
    drawerIdLbl: "पहचान पत्र स्कीमा (मास्क)",
    drawerIncomeLbl: "आय प्रमाण पत्र स्कीमा",
    drawerHwLbl: "हाथ के लिखल पर्ची स्कीमा",
    drawerSuppLbl: "सहायक कागजात स्कीमा",
    drawerChecksLbl: "नियम इंजन जांच रिपोर्ट",
    footerTitle: "ई-साथी · उत्तर प्रदेश की योजनन का डेमो",
    footerSub: "सिमुलेटेड ई-डिस्ट्रिक्ट अउर एक परिवार, एक पहचान मिशन",
    footerPoweredBy: "Google GenAI + Edge-TTS + Tesseract-OCR + ReportLab द्वारा संचालित",
    btnWelcomeGuide: "मार्गदर्शिका",
    welcomeTitle: "ई-साथी यूपी कल्याण पोर्टल मा आपन स्वागत हय",
    welcomeSubtitle: "फार्म जमा करै से पहिले योजना पात्रता अउर कागजात जांच लेव ताकि आवेदन रद्द न होय।",
    welcomeLangStep: "1. आपन पसंदीदा भाषा चुनव / Choose Language",
    welcomePathStep: "2. आप कैसे शुरुआत करब चाहत हव?",
    welcomeFamilyTitle: "फैमिली आईडी से जांचव",
    welcomeFamilyDesc: "आपन यूपी फैमिली आईडी डालव अउर देखव कि आपन परिवार के लोग कौन योजना के पात्र हईं।",
    welcomeDirectTitle: "सीधे कागजात अपलोड कइके जांचव",
    welcomeDirectDesc: "फैमिली आईडी नाहीं हय? योजना चुनव अउर तुरंत जांच खातिर आपन कागजात अपलोड करव।",
    welcomeStartArrow: "इहाँ से शुरू करव →",
    welcomeUploadArrow: "कागजात अपलोड करव →",
  },
  ur: {
    auditRetry: "جانچ مکمل نہیں ہو سکی۔ آپ کی دستاویزات تیار ہیں، دوبارہ کوشش کریں۔",
    noSchemeFound: "کوئی اسکیم نہیں ملی۔ اسکیم کا نام یا کوئی دوسرا لفظ آزمائیں۔",
    certExpired: "آمدنی کے سرٹیفکیٹ کی مدت ختم (> ۳ سال)",
    certValid: "آمدنی کا سرٹیفکیٹ معتبر (≤ ۳ سال)",
    otherSite: "ایگری اسٹیک / ایم ایس ایم ای ربط",
    officialSite: "سرکاری ویب سائٹ",
    applyPortal: "درخواست پورٹل",
    certificateRuleCriteria: "آمدنی اور ذات کے سرٹیفکیٹ اجرا کے بعد ۳ سال تک معتبر",
    certificateRule: "یو پی سرٹیفکیٹ کے قواعد",
    up_vishwakarma_2Criteria: "۲۵ پیشے، ٹول کٹ کے لیے ۲۴ ماہ کا وقفہ",
    up_cm_yuvaCriteria: "عمر ۲۱ تا ۴۰ سال، آٹھویں یا زیادہ، ہنر کا سرٹیفکیٹ لازم",
    up_krishak_durghatnaCriteria: "عمر ۱۸ تا ۷۰ سال، دعویٰ زیادہ سے زیادہ ۷۵ دن میں",
    up_pm_kisan_agristackCriteria: "یو پی کھتونی میں درج مالک، غیر ٹیکس دہندہ",
    up_samuhik_vivahCriteria: "دلہن کی عمر ≥ ۱۸ سال، آمدنی ≤ ₹۳٬۰۰٬۰۰۰",
    up_kanya_sumangalaCriteria: "آمدنی ≤ ₹۳٬۰۰٬۰۰۰، زیادہ سے زیادہ ۲ بچے",
    up_widow_pensionCriteria: "بیوہ، عمر ≥ ۱۸ سال، آمدنی ≤ ₹۲٬۰۰٬۰۰۰",
    up_divyang_pensionCriteria: "معذوری ≥ ۴۰٪، دیہی ₹۴۶٬۰۸۰ / شہری ₹۵۶٬۴۶۰",
    up_old_age_pensionCriteria: "عمر ≥ ۶۰ سال، دیہی ₹۴۶٬۰۸۰ / شہری ₹۵۶٬۴۶۰",
    up_post_matric_sc_stCriteria: "دسویں کے بعد، آمدنی ≤ ₹۲٬۵۰٬۰۰۰",
    up_post_matric_obcCriteria: "دسویں کے بعد، آمدنی ≤ ₹۲٬۰۰٬۰۰۰",
    expiredAudit: "جانچ کا سیشن ختم ہو گیا ہے۔ فائلیں دوبارہ منتخب کر کے جانچ کریں۔",
    up_post_matric_obc: "دسویں کے بعد وظیفہ (او بی سی)",
    up_post_matric_sc_st: "دسویں کے بعد وظیفہ (ایس سی / ایس ٹی)",
    up_kanya_sumangala: "وزیر اعلیٰ کنیا سمنگلا اسکیم",
    up_old_age_pension: "بزرگوں کی پنشن",
    up_widow_pension: "بے سہارا خواتین کی پنشن",
    up_divyang_pension: "معذور افراد کی پنشن",
    up_samuhik_vivah: "وزیر اعلیٰ اجتماعی شادی اسکیم",
    up_pm_kisan_agristack: "پی ایم کسان اور یو پی ایگری اسٹیک",
    up_krishak_durghatna: "وزیر اعلیٰ کسان حادثہ فلاحی اسکیم",
    up_cm_yuva: "وزیر اعلیٰ نوجوان کاروباری ترقی مہم",
    up_vishwakarma_2: "وشوکرما شرم سمان اسکیم ۲.۰",
    loadingServer: "سروس شروع ہو رہی ہے…",
    loadingFamilies: "نمونہ خاندان لوڈ ہو رہے ہیں…",
    loadingSlots: "ضروری دستاویزات لوڈ ہو رہی ہیں…",
    applicant: "درخواست گزار",
    maskStage: "۱۔ شناختی تفصیلات چھپانا",
    blurStage: "۲۔ دھندلے حصوں کی جانچ",
    ocrStage: "۳۔ تصویر سے متن پڑھنا",
    ruleStage: "۴۔ قواعد کے مطابق جانچ",
    kitFiles: "بھرا ہوا فارم اور ترتیب وار منسلکات",
    kitForm: "فارم کے حصے اور منسلکات کی فہرست",
    copyHelp: "تفصیلات سرکاری پورٹل کی ترتیب سے دی گئی ہیں۔",
    zipShort: "پورٹل کے لیے ZIP",
    anotherQuestion: "کسی دوسرے فرد یا خاندانی شناخت کی جانچ کرنی ہے؟",
    listening: "سن رہے ہیں… اب بولیں۔",
    preflight: "ابتدائی جانچ",
    vision: "تصویر سے متن",
    rulesLabel: "اہلیت کے قواعد",
    retained: "آڈٹ دیکھنے کی مدت",
    privacyProof: "رازداری کی جانچ · اے آئی کو بھیجی گئی تصویر",
    privacyInfo: "آڈٹ کے نتائج اور ڈاؤن لوڈ فائلیں خفیہ صورت میں ۱۰ منٹ تک دستیاب رہتی ہیں۔",
    privacyRules: "اے آئی تصویر پڑھتا ہے۔ اہلیت کا فیصلہ پائتھن کے قواعد کرتے ہیں۔",
    waiting: "جانچ کا انتظار…",
    economics: "لاگت اور متوقع وقت کی بچت",
    costPer: "فی درخواست لاگت",
    citizens: "۱۰٬۰۰۰ شہری",
    tokens: "تصویری جانچ کے ٹوکن",
    savedDays: "تحصیل کے متوقع بچنے والے دن",
    presets: "حدود کی جانچ کی مثالیں",
    student: "دسویں کے بعد زیر تعلیم",
    hasLand: "کھتونی موجود ہے",
    claimDays: "حادثے کے دعوے کو کتنے دن ہوئے",
    toolkit: "پیشہ / ٹول کٹ کے بعد مہینے",
    eligible: "اہل اسکیمیں",
    benefitPool: "کل سالانہ فائدہ",
    evaluation: "حساب کا وقت",
    policyTable: "تمام ۱۱ اسکیموں کی اہلیت کی حدود دیکھیں",
    general: "عام",
    generalEws: "عام / معاشی طور پر کمزور",
    policyButton: "اسکیم کے قواعد اور اہلیت کی جانچ",
    sandboxLabel: "نمونہ خاندانی شناخت آزمائیں (۲۰ خاندان)",
    registryLabel: "آزمائشی رجسٹر · اتر پردیش کے ۲۰ نمونہ خاندان",
    replay: "دوبارہ سنیں",
    stopAudio: "روکیں",
    voiceOff: "صوتی رہنمائی بند",
    voiceOn: "صوتی رہنمائی جاری",
    benefitTotal: "کل ممکنہ فائدہ",
    benefitSubtitle: "خاندانی شناخت کے مطابق کل فائدہ",
    matchedSchemes: "اہل اسکیمیں",
    matchedMembers: "تصدیق شدہ افراد کے لیے",
    blockedCases: "پہلے سے شناخت شدہ نااہل درخواستیں",
    blockedSubtitle: "حدود اور اہلیت کی ابتدائی جانچ",
    demoPanel: "منصفین کے لیے آزمائش",
    demoHelp: "نمونہ منتخب کر کے دستاویزات کی جانچ کریں۔",
    demoBlur: "دھندلا نمونہ منتخب کریں",
    demoObc: "درست او بی سی نمونہ منتخب کریں",
    demoWidow: "بیوہ پنشن کا درست نمونہ منتخب کریں",
    kitTitle: "پورٹل پر درخواست کے کاغذات اور سرکاری روابط",
    kitDesc: "دستاویزات پورٹل کے حجم اور فارمیٹ کے مطابق تیار ہیں۔",
    zipLabel: "تمام منسلکات ڈاؤن لوڈ کریں (.ZIP)",
    pdfLabel: "بھرا ہوا فارم ڈاؤن لوڈ کریں (.PDF)",
    linkTitle: "سرکاری پورٹل پر خود درخواست دیں",
    copyPanel: "پورٹل کی ترتیب کے مطابق تفصیلات نقل کریں",
    anotherMember: "اسی خاندان کے دوسرے فرد کی تصدیق کریں",
    anotherId: "دوسری خاندانی شناخت کی جانچ کریں",
    simHeading: "اتر پردیش کی اسکیموں کے قواعد اور اہلیت کی جانچ",
    closeModal: "بند کریں ✕",
    ageYears: "عمر (سال)",
    annualIncome: "سالانہ آمدنی (₹)",
    certAge: "آمدنی کے سرٹیفکیٹ کی عمر (سال)",
    disability: "معذوری (%)",
    category: "ذات کا زمرہ",
    residence: "رہائشی علاقہ",
    rural: "دیہی",
    urban: "شہری",
    gender: "جنس",
    male: "مرد",
    female: "عورت",
    marital: "ازدواجی حیثیت",
    single: "غیر شادی شدہ",
    married: "شادی شدہ",
    widow: "بیوہ",
    slots: "کل {total} دستاویزات، {required} لازمی",
    copy: "نقل کریں",
    manualCopy: "منتخب ہے — خود کاپی کریں",
    copied: "نقل ہو گیا",
    govTagline: "حکومت اتر پردیش | Government of Uttar Pradesh",
    skipToMain: "مرکزی مواد پر جائیں",
    darkModeLabel: "ڈارک موڈ",
    lightModeLabel: "لائٹ موڈ",
    navHomeLabel: "ہوم",
    btnBackHome: "ہوم",
    btnBackToStep1: "مرحلہ ۱ پر واپس جائیں (خاندان اور اسکیم)",
    btnBackToStep2: "مرحلہ ۲ پر واپس جائیں (دستاویزات آڈٹ)",
    homeHeroBadge: "یو پی فیملی آئی ڈی · اسکیموں کا ڈیمو",
    homeHeroTitle: "درخواست دینے سے پہلے اہلیت اور دستاویزات کی تصدیق کریں",
    homeHeroSub: "اپنی فیملی آئی ڈی سے اہل یو پی اسکیمیں تلاش کریں یا ای-ڈسٹرکٹ پر جمع کرانے سے پہلے دھندلاہٹ، میعاد ختم ہونے اور نام کی غلطی پکڑنے کے لیے دستاویزات کی جانچ کریں۔",
    homeCtaFamily: "یو پی فیملی آئی ڈی سے شروع کریں",
    homeCtaDirect: "براہ راست دستاویزات جانچیں",
    carouselHeading: "اہم یو پی فلاحی اسکیمیں",
    homePillar1Title: "1. پری فلائٹ دھندلاہٹ اور رازداری",
    homePillar1Desc: "مقامی طور پر دھندلے حصوں کی نشاندہی کرتا ہے اور Vision OCR سے پہلے ۱۲ ہندسوں کے شناختی نمبر چھپاتا ہے۔",
    homePillar2Title: "2. یقینی یو پی سرکاری قواعد",
    homePillar2Desc: "آمدنی کی حد، ۳ سالہ سرٹیفکیٹ کی میعاد، عمر اور مطابقت کی ۱۰۰٪ جانچ Python میں ہوتی ہے۔",
    homePillar3Title: "3. پورٹل ریڈی PDF اور ZIP پیک",
    homePillar3Desc: "KB کے مطابق دستاویزات، پر شدہ فارم اور کاپی پیسٹ اسسٹ پینل حاصل کریں۔",
    portalHeading: "یو پی فیملی آئی ڈی شہری معاون",
    portalSubheading: "محکمہ سماجی بہبود و ریونیو • اتر پردیش ای-ڈسٹرکٹ پورٹل",
    btnTraceLabel: "ٹیکنیکل آڈٹ ٹریس",
    step1Title: "مرحلہ ۱",
    step1Desc: "شہری اندراج",
    step2Title: "مرحلہ ۲",
    step2Desc: "جانچ اور ساتھی معاون",
    step3Title: "مرحلہ ۳",
    step3Desc: "جائزہ اور ڈاؤن لوڈ",
    s1Heading: "یو پی فیملی آئی ڈی (ایک خاندان، ایک شناخت) تلاش",
    s1Subheading: "ڈیمو کے لیے نمونہ فیملی آئی ڈی چنیں۔ ذاتی معلومات درج نہ کریں۔",
    familyIdPlaceholder: "مثال: UP-FID-2026-881942",
    btnVerifyFamily: "فیملی آئی ڈی تصدیق کریں",
    verifyingLabel: "تصدیق جاری ہے...",
    testFamilyHint: "سرکاری ٹیسٹ فیملی آئی ڈی:",
    familyNotFoundMsg: "فیملی شناختی نمبر نہیں ملا۔ براہ کرم درست فیملی آئی ڈی درج کریں۔",
    familyEmptyMsg: "براہ کرم درست فیملی آئی ڈی یا راشن کارڈ نمبر درج کریں۔",
    noFamilyPromptBold: "کیا آپ کے پاس فیملی آئی ڈی نہیں ہے؟",
    noFamilyPrompt: "انفرادی شہری کے طور پر براہ راست دستاویزات اپ لوڈ کریں؟",
    btnDirectModeText: "شہری دستاویزات براہ راست اپ لوڈ کریں",
    hHeadLabel: "سربراہ خاندان",
    hLocationLabel: "ضلع و تحصیل",
    hCategoryLabel: "زمرہ و رہائشی علاقہ",
    hIncomeLabel: "آمدنی کی صورتحال",
    hIncomePending: "دستاویزات کی جانچ زیر التواء",
    hRationLabel: "راشن کارڈ نمبر",
    householdMembersHeading: "خاندان کے ارکان اور پیشگی تصدیق شدہ اسکیمیں",
    proactiveDiscoveredSuffix: "پیشگی اسکیمیں دریافت ہوئیں",
    thNameRelation: "نام و رشتہ",
    thAgeGender: "عمر و جنس",
    thOccupation: "پیشہ",
    thSchemes: "دستیاب سرکاری اسکیمیں",
    thAction: "کارروائی",
    noActiveSchemes: "کوئی فعال اسکیم نہیں",
    btnApplyCoPilot: "درخواست دیں",
    yrsLabel: "سال",
    activeCitizenApp: "فعال شہری درخواست",
    modeBadgeHousehold: "خاندانی رکن کی درخواست",
    modeBadgeDirect: "براہ راست شہری موڈ",
    directApplicantName: "براہ راست شہری درخواست گزار",
    targetSchemePrefix: "مطلوبہ اسکیم:",
    directSchemeLabel: "مطلوبہ اسکیم:",
    directCategoryLabel: "زمرہ/ذات:",
    directAreaLabel: "رہائشی علاقہ:",
    dropIdTitle: "شہری شناختی کارڈ *",
    dropIdSubtitle: "آدھار کارڈ یا ووٹر شناختی کارڈ",
    dropRequiredBadge: "لازمی",
    dropOptionalBadge: "اختیاری",
    dropPromptClick: "کلک کریں یا فائل یہاں لائیں",
    btnRemove: "حذف کریں",
    dropIncomeTitle: "آمدنی سرٹیفکیٹ *",
    dropIncomeSubtitle: "تحصیل ریونیو ڈپارٹمنٹ",
    dropHwTitle: "کالج داخلہ اور فیس سلپ",
    dropHwSubtitle: "ہاتھ سے تحریر کردہ سلپ",
    dropSuppTitle: "اضافی تصدیقی دستاویز",
    dropSuppSubtitle: "ذات / رہائشی سرٹیفکیٹ / پاس بک",
    btnRunAuditText: "دستاویزات کی پیشگی جانچ شروع کریں",
    auditingLabel: "دستاویزات کی جانچ جاری ہے...",
    missingDocsError: "براہ کرم جانچ سے پہلے شناختی کارڈ اور آمدنی سرٹیفکیٹ دونوں اپ لوڈ کریں۔",
    telemetryStripTitle: "مقامی رازداری اور پیشگی پروسیسنگ ٹیلی میٹری",
    lblIdZoneMask: "شناختی کارڈ ماسک:",
    badgeMaskStatus: "اپ لوڈ سے پہلے محفوظ کیا گیا",
    lblIdBlurQuality: "دستاویز کی شفافیت:",
    lblDeskewAngle: "ترچھا پن درستگی:",
    lblGovPortalSize: "پورٹل فائل سائز:",
    blurryTag: "دھندلا",
    cleanTag: "واضح",
    deskewCorrectedTag: "درست کیا گیا",
    portalUnder100Tag: "(<= 100 KB)",
    rejectionRisksTitle: "مسترد ہونے کے خدشات پائے گئے",
    readinessScorePrefix: "تیاری کا اسکور:",
    actionRequiredTitle: "سرکاری پورٹل پر جمع کرانے سے قبل اصلاح ضروری ہے",
    submittingNowWarning: "موجودہ حالت میں جمع کرانے پر درخواست فوری مسترد ہو جائے گی۔ پہلے یہ خامیاں درست کریں:",
    lblExactObservation: "اصل مشاہدہ:",
    lblThreshold: "سرکاری معیار:",
    lblHowToFix: "اصلاح کا طریقہ:",
    appReadyTitle: "آپ کا درخواست پیک تیار ہے",
    readyToSubmitTitle: "معاون درخواست کے لیے پیک تیار ہے",
    readyDesc: "نام میں کوئی تضاد نہیں، آمدنی مقررہ حد کے اندر ہے اور سرٹیفکیٹ کارآمد ہے۔",
    btnProceedToFile: "جائزہ اور ادخال کی طرف بڑھیں",
    audioAdvisoryTitle: "آواز میں رہنمائی",
    sathiTitle: "ساتھی • عوامی ڈیجیٹل معاون",
    sathiSubtitle: "یو پی سرکاری قواعد اور لائیو آڈٹ پر مبنی",
    sathiBadge5: "۵ زبانیں فعال ہیں",
    sathiWelcomeText: "آداب! میں آپ کا ڈیجیٹل معاون ساتھی ہوں۔ اپنی دستاویزات اور اسکالرشپ اسکیموں کے متعلق کوئی بھی سوال پوچھیں۔",
    chipFixName: "نام کا تضاد کیسے دور کریں؟",
    chipFixNameQuery: "میں اپنے آمدنی سرٹیفکیٹ میں نام کا تضاد کیسے درست کروں؟",
    chipIncomeCap: "آمدنی کی حد کے قواعد کیا ہیں؟",
    chipIncomeCapQuery: "یو پی پوسٹ میٹرک او بی سی اسکالرشپ کے لیے سالانہ آمدنی کی حد کیا ہے؟",
    chipValidityRule: "آمدنی سرٹیفکیٹ ۳ سال کے لیے کارآمد ہے؟",
    chipValidityRuleQuery: "اتر پردیش میں آمدنی سرٹیفکیٹ کتنے دن تک کارآمد رہتا ہے؟",
    chatInputPlaceholder: "اردو، ہندی، بھوجپوری، اودھی یا انگریزی میں سوال پوچھیں...",
    sendChatBtn: "ارسال کریں",
    listenLabel: "سنیں",
    chatErrorPrefix: "معذرت، سروس میں خلل آیا:",
    speechUnsupportedMsg: "اس براؤزر میں آواز کی شناخت دستیاب نہیں ہے۔ براہ کرم کلپ بٹن سے آڈیو اپ لوڈ کریں۔",
    voiceTranscribeError: "ریکارڈنگ سمجھ نہیں آئی۔ آپ اپنا سوال لکھ سکتے ہیں۔",
    step3LockedTitle: "درخواست کا ادخال فی الحال مقفل ہے",
    step3LockedDesc: "اپنا درخواست پیک کھولنے کے لیے دوسرے مرحلے میں کاغذات کی جانچ مکمل کریں۔",
    btnResolveRejections: "اصلاح کے لیے مرحلہ ۲ پر جائیں",
    step3UnlockedHeading: "پیشگی تصدیق شدہ سرکاری درخواست",
    step3UnlockedSub: "اپنے کاغذات کی معلومات دیکھیں۔ پیک ڈاؤن لوڈ کریں یا مشقی درخواست جمع کریں۔",
    formLblName: "مکمل قانونی نام:",
    formLblScheme: "مطلوبہ فلاحی اسکیم:",
    formLblIncome: "تصدیق شدہ سالانہ آمدنی:",
    formLblCategory: "ذات اور رہائش:",
    formLblFamilyId: "یو پی فیملی شناختی کارڈ:",
    formLblCsc: "مجاز جن سیوا کیندر (CSC):",
    incomeUnspecified: "غیر واضح",
    cscPrefix: "جن سیوا کیندر، تحصیل صدر",
    perYearSuffix: "/ سال",
    btnFileAppText: "تصدیق کریں اور ای-ڈسٹرکٹ پر جمع کرائیں",
    filingLabel: "مشق کی رسید تیار ہو رہی ہے…",
    receiptSubmittedBadge: "ابتدائی جانچ کا پیکیج تیار ہے",
    receiptHeading: "آزمائشی ابتدائی جانچ کی رسید",
    receiptTrackingPrefix: "ٹریکنگ نمبر:",
    btnDownloadAppPdfText: "پر شدہ درخواست فارم (PDF)",
    btnDownloadReceiptPdfText: "آزمائشی رسید پی ڈی ایف",
    drawerTitle: "ٹیکنیکل آڈٹ ٹریس",
    drawerArchHeading: "آرکیٹیکچر اور فعال سروسز",
    drawerArchBody: "سخت نیورو-سمبولک علیحدگی: Gemini Vision (Groq اور Tesseract-OCR بیک اپ کے ساتھ) JSON نکالتا ہے؛ تمام اہلیت کے قواعد Python میں چلتے ہیں۔",
    drawerLocalOcrLbl: "مقامی Tesseract-OCR متن (RAM)",
    drawerIdLbl: "شناختی کارڈ اسکیمہ (ماسک)",
    drawerIncomeLbl: "آمدنی سرٹیفکیٹ اسکیمہ",
    drawerHwLbl: "ہاتھ سے لکھی سلپ اسکیمہ",
    drawerSuppLbl: "اضافی دستاویز اسکیمہ",
    drawerChecksLbl: "رول انجن کی جانچ",
    footerTitle: "ای ساتھی · اتر پردیش کی اسکیموں کا ڈیمو",
    footerSub: "سمیولیٹڈ ای-ڈسٹرکٹ اور ایک خاندان، ایک شناخت پہل",
    footerPoweredBy: "Google GenAI + Edge-TTS + Tesseract-OCR + ReportLab کے ذریعے",
    btnWelcomeGuide: "رہنمائی",
    welcomeTitle: "ای-ساتھی یو پی ویلفیئر پورٹل میں خوش آمدید",
    welcomeSubtitle: "درخواست جمع کرانے سے پہلے اسکیم کی اہلیت اور دستاویزات کی جانچ کریں تاکہ آپ کا فارم مسترد نہ ہو۔",
    welcomeLangStep: "1. اپنی پسندیدہ زبان منتخب کریں / Choose Language",
    welcomePathStep: "2. آپ کیسے آغاز کرنا چاہیں گے؟",
    welcomeFamilyTitle: "فیملی آئی ڈی سے جانچیں",
    welcomeFamilyDesc: "اپنی یو پی فیملی آئی ڈی درج کریں اور دیکھیں کہ آپ کا خاندان کن اسکیموں کا اہل ہے۔",
    welcomeDirectTitle: "براہ راست دستاویزات اپ لوڈ کریں",
    welcomeDirectDesc: "فیملی آئی ڈی نہیں ہے؟ اسکیم منتخب کریں اور فوری جانچ کے لیے دستاویزات اپ لوڈ کریں۔",
    welcomeStartArrow: "یہاں سے شروع کریں →",
    welcomeUploadArrow: "دستاویزات اپ لوڈ کریں →",
  },
};

const RTL_LANGS = ["ur", "ks", "sd"];

// Global Application State
const state = {
  currentView: "home",
  currentStep: 1,
  unlockedStep: 1,
  carouselIdx: 0,
  carouselTimer: null,
  carouselPaused: false,
  targetLang: "en",
  familyId: "",
  familyData: null,
  schemesList: [],
  selectedMember: null,
  selectedSchemeId: "",
  selectedSchemeName: "UP Welfare Scheme",
  isDirectMode: false,
  slotFiles: {},
  auditId: null,
  auditResult: null,
  copyPasteFields: [],
  schemeMeta: null,
  vernacularAdvisory: null,
  pipelineTelemetry: null,
  unitEconomics: null,
  providers: {},
  localOcr: {},
  messages: [],
  isRecording: false,
  recognition: null,
  sathiOpen: false,
  voiceGuideEnabled: false,
  lastVoicePrompt: "",
  citizenGuidePrompt: null,
};

document.addEventListener("DOMContentLoaded", () => {
  const visit = setupLanguageSwitcher();
  setupAccessibilityControls();
  setupVoiceGuideControls();
  setupPolicySimulatorControls();
  setupFamilyInputListeners();
  setupSchemesCarousel();
  renderPlatformShowcase();
  loadSchemesDropdown();
  if (history.state?.civicVisit?.mode !== "citizen") {
    const view = history.state?.view || location.hash.slice(1);
    if (/^step[123]$/.test(view)) {
      if (visit) restoreVisit(visit);
      else navigateTo("step1", {push:false, replace:view !== "step1"});
    } else {
      navigateTo("home", {push:false});
    }
  }
  loadSandboxFamiliesPicker();
  warmUpBackendServer();

  window.addEventListener("popstate", handlePopState);

  const micBtn = document.getElementById("micBtn");
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (micBtn && !SpeechRec) {
    micBtn.classList.add("hidden");
    micBtn.disabled = true;
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (document.getElementById("techDrawer").classList.contains("open")) toggleDrawer(false);
      if (state.sathiOpen) toggleSathiPopover(false);
      const modal = document.getElementById("welcomeModal");
      if (modal && !modal.classList.contains("hidden")) {
        closeWelcomeModal();
      }
      const schemeModal = document.getElementById("schemeDetailModal");
      if (schemeModal && !schemeModal.classList.contains("hidden")) {
        closeSchemeDetailModal();
      }
    }
  });
});

let verificationGeneration = 0;
function resetVerificationState(contextLabel = "") {
  verificationGeneration++;
  if (state.recognition) { state.recognition.onresult = null; state.recognition.abort(); state.recognition = null; }
  state.isRecording = false;
  document.querySelectorAll("#chatMessages audio").forEach(audio => audio.pause());
  state.slotFiles = {};
  state.auditId = null;
  state.auditResult = null;
  state.copyPasteFields = [];
  state.schemeMeta = null;
  state.vernacularAdvisory = null;
  state.pipelineTelemetry = null;
  state.unitEconomics = null;
  state.providers = {};
  state.localOcr = {};

  ["unitEconCostInr", "unitEcon10kInr", "unitEconTokens", "unitEconDaysSaved"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.textContent = id === "unitEconDaysSaved" ? "— days" : (id === "unitEconTokens" ? "—" : "₹—");
  });
  const ueJson = document.getElementById("telemetryUnitEconJson");
  if (ueJson) ueJson.textContent = '{ "status": "Awaiting audit" }';
  const prog = document.getElementById("auditProgressStepper");
  if (prog) prog.classList.add("hidden");

  document.querySelectorAll('#dynamicSlotsGrid input[type="file"]').forEach((inp) => {
    inp.value = "";
  });
  hideAuditError();

  const auditSec = document.getElementById("auditResultsSection");
  if (auditSec) auditSec.classList.add("hidden");

  const proofGrid = document.getElementById("preflightProofGrid");
  if (proofGrid) {
    proofGrid.innerHTML = "";
    proofGrid.classList.add("hidden");
  }

  const scoreCard = document.getElementById("scoreBannerCard");
  if (scoreCard) scoreCard.innerHTML = "";

  const matrixCard = document.getElementById("consistencyMatrixCard");
  if (matrixCard) {
    matrixCard.innerHTML = "";
    matrixCard.classList.add("hidden");
  }

  const audioBox = document.getElementById("vernacularAudioBox");
  if (audioBox) audioBox.classList.add("hidden");
  const audioPlayer = document.getElementById("html5AudioPlayer");
  if (audioPlayer) {
    try { audioPlayer.pause(); } catch (_) {}
    audioPlayer.removeAttribute("src");
  }

  const errDot = document.getElementById("sathiErrorDot");
  if (errDot) errDot.classList.add("hidden");

  const badgeBlur = document.getElementById("badgeIdBlur");
  if (badgeBlur) badgeBlur.textContent = "-";
  const badgeDeskew = document.getElementById("badgeDeskew");
  if (badgeDeskew) badgeDeskew.textContent = "-";
  const badgeSize = document.getElementById("badgeSizeStatus");
  if (badgeSize) badgeSize.textContent = "-";

  // Step 3 lock + disable download links cleanly until a fresh APPLICATION_READY audit completes
  state.unlockedStep = Math.min(state.unlockedStep || 1, 2);
  if (typeof updateStepTabsState === "function") updateStepTabsState();
  const lockedBanner = document.getElementById("step3LockedBanner");
  const unlockedArea = document.getElementById("step3UnlockedArea");
  const receiptCard = document.getElementById("receiptResultCard");
  if (lockedBanner) lockedBanner.classList.remove("hidden");
  if (unlockedArea) unlockedArea.classList.add("hidden");
  if (receiptCard) receiptCard.classList.add("hidden");

  ["kitDownloadPortalZip", "kitDownloadAppPdf", "btnDownloadAppPdf", "btnDownloadPortalZip", "btnDownloadReceiptPdf"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) {
      el.href = "#";
      el.classList.add("pointer-events-none", "opacity-50");
      el.setAttribute("aria-disabled", "true");
    }
  });

  // Reset Technical Audit Trace drawer telemetry
  const telDefaults = {
    telPreflightMs: "— ms",
    telOcrMs: "— ms",
    telRulesMs: "— ms",
    telRetention: "—",
  };
  Object.entries(telDefaults).forEach(([id, txt]) => {
    const el = document.getElementById(id);
    if (el) el.textContent = txt;
  });
  const preIds = {
    edgeRedactionSummary: "Awaiting audit...",
    telemetryProvidersJson: '{ "status": "Awaiting audit" }',
    telemetryLocalOcrJson: '{ "status": "Awaiting scan" }',
    telemetryIdJson: '{ "status": "Awaiting audit" }',
    telemetryIncomeJson: '{ "status": "Awaiting audit" }',
    telemetryHwJson: '{ "status": "No dynamic slots uploaded" }',
    telemetrySuppJson: '{ "status": "No supporting document uploaded" }',
    telemetryChecksJson: '{ "checks": [] }',
  };
  Object.entries(preIds).forEach(([id, txt]) => {
    const el = document.getElementById(id);
    if (el) el.textContent = txt;
  });
  const aiProofGrid = document.getElementById("aiInputProofGrid");
  if (aiProofGrid) aiProofGrid.innerHTML = "";

  // Re-seed Sathi chat thread cleanly so previous member audit context never bleeds
  state.messages = [];
  const chatMessages = document.getElementById("chatMessages");
  if (chatMessages) {
    const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
    const baseWelcome = strings.sathiWelcomeText || "Namaste! I am Sathi, your digital citizens services assistant.";
    const note = contextLabel ? ` Active context: ${contextLabel}.` : "";
    chatMessages.innerHTML = "";
    const row = document.createElement("div");
    row.className = "flex items-start space-x-2";
    const av = document.createElement("div");
    av.className = "w-7 h-7 rounded-full bg-indigo-900 text-white flex items-center justify-center font-bold text-[10px] flex-shrink-0";
    av.textContent = "साथी";
    const bubble = document.createElement("div");
    bubble.className = "bg-white border border-slate-200 rounded-2xl rounded-tl-none p-2.5 text-xs text-slate-800 shadow-sm";
    const p = document.createElement("p");
    p.id = "sathiWelcomeText";
    p.setAttribute("data-i18n", "sathiWelcomeText");
    p.textContent = `${baseWelcome}${note}`;
    bubble.appendChild(p);
    row.appendChild(av);
    row.appendChild(bubble);
    chatMessages.appendChild(row);
  }
}

function warmUpBackendServer() {
  const pill = document.getElementById("serverWarmupPill");
  let settled = false;
  const timer = setTimeout(() => {
    if (!settled && pill) {
      pill.classList.remove("hidden");
    }
  }, 3000);

  fetch("/health")
    .then(() => {})
    .catch(() => {})
    .finally(() => {
      settled = true;
      clearTimeout(timer);
      if (pill) pill.classList.add("hidden");
    });
}

async function compressImageBeforeUpload(file, maxWidth = 1600, maxTargetKb = 450) {
  if (!file || !file.type || !file.type.startsWith("image/")) {
    return file;
  }
  return new Promise((resolve) => {
    const img = new Image();
    const url = URL.createObjectURL(file);
    img.onload = async () => {
      URL.revokeObjectURL(url);
      let w = img.naturalWidth || img.width;
      let h = img.naturalHeight || img.height;
      if (w > maxWidth) {
        h = Math.round((h * maxWidth) / w);
        w = maxWidth;
      }
      const canvas = document.createElement("canvas");
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "#FFFFFF";
      ctx.fillRect(0, 0, w, h);
      ctx.drawImage(img, 0, 0, w, h);

      let blob = await new Promise((r) => canvas.toBlob(r, "image/jpeg", 0.82));
      for (const q of [0.72, 0.62, 0.5]) {
        if (!blob || blob.size <= maxTargetKb * 1024) break;
        blob = await new Promise((r) => canvas.toBlob(r, "image/jpeg", q));
      }
      if (!blob) {
        resolve(file);
        return;
      }
      const outName = file.name.replace(/\.[^.]+$/, "") + ".jpg";
      resolve(new File([blob], outName, { type: "image/jpeg" }));
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      resolve(file);
    };
    img.src = url;
  });
}

function toggleSandboxPicker(forceState) {
  const panel = document.getElementById("sandboxPickerPanel");
  const btn = document.getElementById("toggleSandboxPickerBtn");
  const chev = document.getElementById("sandboxPickerChevron");
  if (!panel || !btn) return;
  const open = typeof forceState === "boolean" ? forceState : panel.classList.contains("hidden");
  if (open) {
    panel.classList.remove("hidden");
    btn.setAttribute("aria-expanded", "true");
    if (chev) chev.classList.add("rotate-180");
  } else {
    panel.classList.add("hidden");
    btn.setAttribute("aria-expanded", "false");
    if (chev) chev.classList.remove("rotate-180");
  }
}

function selectSandboxFamily(fid) {
  const inp = document.getElementById("familyIdInput");
  if (inp) inp.value = fid;
  toggleSandboxPicker(false);
  loadDemoFamily(fid);
}

async function loadSandboxFamiliesPicker() {
  const container = document.getElementById("sandboxPickerGroups");
  const badge = document.getElementById("registryTransparencyBadge");
  if (!container) return;
  try {
    const res = await fetch("/api/family/samples");
    if (!res.ok) return;
    const data = await res.json();
    if (badge && data.registry_label) {
      badge.textContent = UI_STRINGS[state.targetLang].registryLabel;
    }
    const groups = data.groups || [];
    container.innerHTML = "";
    groups.forEach((grp) => {
      const isTrap = grp.group_number === 4;
      const sec = document.createElement("div");
      const title = document.createElement("div");
      title.className = isTrap
        ? "font-bold text-red-800 uppercase tracking-wide text-[11px] mb-2"
        : "font-bold text-[#1D0A69] uppercase tracking-wide text-[11px] mb-2";
      title.textContent = isTrap ? "Boundary Rejection Traps (Group 4)" : grp.group_label;
      sec.appendChild(title);

      const grid = document.createElement("div");
      grid.className = "grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2";
      (grp.households || []).forEach((hh) => {
        const card = document.createElement("button");
        card.type = "button";
        card.className = isTrap
          ? "text-left p-2.5 rounded-lg bg-white border border-red-200 hover:border-red-500 hover:bg-red-50 transition shadow-sm"
          : "text-left p-2.5 rounded-lg bg-white border border-slate-200 hover:border-[#1D0A69] hover:bg-indigo-50 transition shadow-sm";
        card.innerHTML = `
          <div class="flex items-center justify-between gap-1">
            <code class="font-mono font-bold text-[11px] ${isTrap ? "text-red-700" : "text-[#1D0A69]"}">${hh.family_id}</code>
            <span class="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 font-semibold">${hh.caste_category} • ${hh.residence_area}</span>
          </div>
          <div class="font-bold text-slate-900 mt-1 text-[11px]">${hh.household_head} • ${hh.district}</div>
          <div class="text-[10px] text-slate-600 mt-0.5">Income: Rs. ${Number(hh.annual_income_inr || 0).toLocaleString("en-IN")}/yr • ${hh.note || ""}</div>
        `;
        card.addEventListener("click", () => selectSandboxFamily(hh.family_id));
        grid.appendChild(card);
      });
      sec.appendChild(grid);
      container.appendChild(sec);
    });
  } catch (err) {
    console.warn("Could not load sandbox families:", err);
  }
}

function getSelectedSchemeConfig() {
  return (
    state.schemesList.find((s) => s.scheme_id === state.selectedSchemeId) ||
    state.schemesList[0] ||
    null
  );
}

async function loadSchemesDropdown() {
  const select = document.getElementById("directSchemeSelect");
  try {
    const res = await fetch("/api/schemes");
    if (res.ok) {
      const data = await res.json();
      state.schemesList = data.schemes || [];
      if (state.schemesList.length > 0) {
        if (select) {
          select.innerHTML = "";
          state.schemesList.forEach((s) => {
            const opt = document.createElement("option");
            opt.value = s.scheme_id;
            opt.textContent = UI_STRINGS[state.targetLang][s.scheme_id] || s.scheme_name;
            select.appendChild(opt);
          });
        }
        if (!state.selectedSchemeId) {
          state.selectedSchemeId = state.schemesList[0].scheme_id;
          state.selectedSchemeName = state.schemesList[0].scheme_name;
        }
        const selected = getSelectedSchemeConfig();
        state.selectedSchemeName = selected.scheme_name;
        if (select) select.value = selected.scheme_id;
        updateTargetSchemeBanner();
        renderSchemeDocumentMatrix();
        renderSchemesCarousel();
      }
    }
  } catch (err) {
    console.warn("Could not load schemes:", err);
  }

  if (select) {
    select.addEventListener("change", () => {
      const chosen = state.schemesList.find((s) => s.scheme_id === select.value);
      state.selectedSchemeId = select.value;
      state.selectedSchemeName = chosen ? chosen.scheme_name : select.options[select.selectedIndex].textContent;
      resetVerificationState(state.selectedSchemeName);
      updateTargetSchemeBanner();
      renderSchemeDocumentMatrix();
    });
  }
}

function updateTargetSchemeBanner() {
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  const el = document.getElementById("targetSchemeBanner");
  if (el) {
    el.textContent = `${strings.targetSchemePrefix} ${strings[state.selectedSchemeId] || state.selectedSchemeName}`;
  }
}

function setupFamilyInputListeners() {
  const input = document.getElementById("familyIdInput");
  const btn = document.getElementById("lookupFamilyBtn");
  const strings = () => UI_STRINGS[state.targetLang] || UI_STRINGS.en;

  btn.addEventListener("click", () => {
    const fid = input.value.trim();
    if (fid) {
      loadDemoFamily(fid);
    } else {
      showFamilyError(strings().familyEmptyMsg);
    }
  });

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      const fid = input.value.trim();
      if (fid) {
        loadDemoFamily(fid);
      } else {
        showFamilyError(strings().familyEmptyMsg);
      }
    }
  });

  const chatInput = document.getElementById("chatInput");
  if (chatInput) {
    chatInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        sendChatMessage();
      }
    });
  }
}

function showFamilyError(msg) {
  const errBox = document.getElementById("familyErrorContainer");
  const errMsg = document.getElementById("familyErrorMsg");
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  errMsg.textContent = msg || strings.familyNotFoundMsg;
  errBox.classList.remove("hidden");
  document.getElementById("householdDisplayArea").classList.add("hidden");
}

function hideFamilyError() {
  const errBox = document.getElementById("familyErrorContainer");
  if (errBox) errBox.classList.add("hidden");
}

function showAuditError(msg) {
  const box = document.getElementById("auditErrorContainer");
  const txt = document.getElementById("auditErrorMsg");
  if (box && txt) {
    txt.textContent = msg;
    box.classList.remove("hidden");
  }
}

function hideAuditError() {
  const box = document.getElementById("auditErrorContainer");
  if (box) box.classList.add("hidden");
}

// 1. Accessibility: Font resizer and technical drawer
function setupAccessibilityControls() {
  const root = document.documentElement;
  let currentBase = 15;
  try {
    const saved = Number(localStorage.getItem("esathi_font_size"));
    if (Number.isInteger(saved) && saved >= 12 && saved <= 19) currentBase = saved;
  } catch (_) {}
  root.style.fontSize = `${currentBase}px`;
  function setFontSize(size) {
    currentBase = Math.max(12, Math.min(19, size));
    root.style.fontSize = `${currentBase}px`;
    try { localStorage.setItem("esathi_font_size", String(currentBase)); } catch (_) {}
  }
  document.getElementById("fontDecBtn").addEventListener("click", () => setFontSize(currentBase - 1));
  document.getElementById("fontResetBtn").addEventListener("click", () => setFontSize(15));
  document.getElementById("fontIncBtn").addEventListener("click", () => setFontSize(currentBase + 1));

}

// Overlap the typing indicator with this text request only.
function minDelay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}
async function pacedCopilotMessage(fetchMessage) {
  const fetchPromise = fetchMessage().then(value => ({value}), error => ({error}));
  const [outcome] = await Promise.all([fetchPromise, minDelay(750)]);
  if (outcome.error) throw outcome.error;
  return outcome.value;
}

function openConsentGateway(params, inline = false) {
  const id = crypto.randomUUID();
  const url = "/consent-gateway.html#" + new URLSearchParams({...params, request_id:id});
  const popup = inline ? null : window.open(url, "esathiConsent", "popup,width=460,height=640,resizable=yes,scrollbars=yes");
  return {id, url, popup};
}

function base64Url(bytes) {
  return btoa(String.fromCharCode(...new Uint8Array(bytes))).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
}

function pkceVerifier() {
  return base64Url(crypto.getRandomValues(new Uint8Array(32)));
}

async function pkceChallenge(verifier) {
  return base64Url(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(verifier)));
}

// 2. Language Switcher & Full-UI Localization with RTL
// History belongs to this page visit. Reloading preserves it; opening the site anew starts fresh.
function rememberVisit() {
  if (!history.state?.esathiVisit) return;
  const memberIndex = state.familyData?.members?.findIndex(m => (m.name || m.full_name) === state.selectedMember);
  history.replaceState({ ...history.state, esathiVisit: {
    language: state.targetLang, step: state.currentStep, scheme: state.selectedSchemeId,
    direct: state.isDirectMode, family: state.familyId, memberIndex,
    category: document.getElementById("directCategorySelect").value,
    area: document.getElementById("directAreaSelect").value,
    audit: state.auditId,
  } }, "");
}

function setupLanguageSwitcher() {
  const select = document.getElementById("langSelect");
  const dialog = document.getElementById("languageWelcome");
  const visit = history.state?.esathiVisit;
  const choose = code => {
    history.replaceState({ ...history.state, esathiVisit: { ...history.state?.esathiVisit, language: code } }, "");
    switchLanguage(code);
  };
  select.addEventListener("change", () => choose(select.value));
  dialog.addEventListener("cancel", event => event.preventDefault());
  dialog.addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    choose(button.value);
    dialog.close();
    if (document.getElementById("welcomeVoice").checked && !state.voiceGuideEnabled) {
      // The existing language event announces the newly localized step.
      queueMicrotask(()=>document.getElementById("voiceGuideToggleBtn").click());
    }
    select.focus({ preventScroll: true });
  });
  // A language choice applies to the entire current visit, including history
  // entries created before the change. Keep their other saved fields intact.
  window.addEventListener("popstate", () => {
    const saved = history.state?.esathiVisit;
    if (saved && saved.language !== state.targetLang) {
      history.replaceState({...history.state, esathiVisit:{...saved, language:state.targetLang}}, "");
    }
  });
  window.addEventListener("pagehide", rememberVisit);
  if (visit && Object.hasOwn(UI_STRINGS, visit.language)) {
    switchLanguage(visit.language);
    return visit;
  }
  dialog.showModal();
  return null;
}

async function restoreVisit(visit) {
  state.selectedSchemeId = visit.scheme || "";
  state.isDirectMode = Boolean(visit.direct);
  state.familyId = visit.family || "";
  state.auditId = visit.audit || null;
  if (visit.category) document.getElementById("directCategorySelect").value = visit.category;
  if (visit.area) document.getElementById("directAreaSelect").value = visit.area;
  const strings = UI_STRINGS[state.targetLang];
  if (state.isDirectMode) {
    state.selectedMember = strings.directApplicantName;
    document.getElementById("modeBadge").textContent = strings.modeBadgeDirect;
    document.getElementById("applicantBannerName").textContent = strings.directApplicantName;
    document.getElementById("directModeSelectors").classList.remove("hidden");
  }
  if (visit.family && visit.family !== "DIRECT_MODE") {
    document.getElementById("familyIdInput").value = visit.family;
    try {
      const res = await fetch("/api/family/" + encodeURIComponent(visit.family));
      if (res.ok && state.familyId === visit.family) {
        const { data } = await res.json();
        state.familyData = data;
        renderFamilyDisplay(data);
        document.getElementById("householdDisplayArea").classList.remove("hidden");
        const member = data.members?.[visit.memberIndex];
        if (member) {
          state.selectedMember = member.name || member.full_name;
          document.getElementById("applicantBannerName").textContent = state.selectedMember;
          document.getElementById("modeBadge").textContent = UI_STRINGS[state.targetLang].modeBadgeHousehold;
        }
      }
    } catch (error) { console.warn("Household reload failed", error); }
  }
  if (state.isDirectMode || state.selectedMember) state.unlockedStep = 2;
  if (history.state?.view === "home") navigateTo("home", {push:false});
  else switchStep(visit.step >= 2 && state.unlockedStep >= 2 ? 2 : 1, {push:false});
  if (!visit.audit || state.auditId !== visit.audit) return;
  try {
    const res = await fetch("/api/audit/resume", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ audit_id: visit.audit }),
    });
    if (state.auditId !== visit.audit) return;
    if (!res.ok) {
      if (res.status === 400) {
        state.auditId = null;
        rememberVisit();
        showAuditError(UI_STRINGS[state.targetLang].expiredAudit);
      }
      return;
    }
    const saved = await res.json();
    if (state.auditId !== visit.audit) return;
    state.auditResult = saved.audit_result;
    state.schemeMeta = saved.scheme_meta;
    state.copyPasteFields = saved.copy_paste_fields;
    state.selectedSchemeName = saved.scheme_name;
    renderConsistencyMatrix(state.auditResult.consistency_matrix || []);
    renderAuditScoreCard(state.auditResult);
    document.getElementById("auditResultsSection").classList.remove("hidden");
    if (isAuditReady()) {
      state.unlockedStep = 3;
      updateStepTabsState();
      if (visit.step === 3) switchStep(3, {push:false});
    }
    if (saved.tracking_id) showFiledReceipt(saved);
    if (state.targetLang !== saved.language) translateExistingAudit(state.targetLang);
  } catch (error) { console.warn("Audit reload failed", error); }
}

async function switchLanguage(langCode) {
  state.targetLang = langCode;
  document.getElementById("langSelect").value = langCode;
  document.documentElement.lang = langCode;
  document.documentElement.dir = RTL_LANGS.includes(langCode) ? "rtl" : "ltr";
  try { localStorage.setItem("esathi_lang", langCode); } catch (_) {}
  highlightWelcomeLanguageBtn(langCode);
  const container = document.getElementById("citizenContentContainer");

  if (RTL_LANGS.includes(langCode)) {
    document.documentElement.setAttribute("dir", "rtl");
    document.documentElement.setAttribute("lang", langCode);
    container.setAttribute("dir", "rtl");
    document.body.setAttribute("lang", langCode);
  } else {
    document.documentElement.removeAttribute("dir");
    document.documentElement.setAttribute("lang", langCode);
    container.removeAttribute("dir");
    document.body.setAttribute("lang", langCode);
  }

  const strings = UI_STRINGS[langCode] || UI_STRINGS.en;

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (strings[key]) {
      if (el.tagName === "INPUT" || el.tagName === "TEXTAREA") {
        el.placeholder = strings[key];
      } else {
        el.textContent = strings[key];
      }
    }
  });

  for (const [id, text] of Object.entries(strings)) {
    const el = document.getElementById(id);
    if (el && !el.hasAttribute("data-i18n") && !el.querySelector("[data-i18n]")) {
      if (el.tagName === "INPUT" || el.tagName === "TEXTAREA") {
        el.placeholder = text;
      } else {
        el.textContent = text;
      }
    }
  }

  document.title = strings.portalHeading + " · " + CIVIC_COPY.previewTag[CIVIC_LANGUAGES.indexOf(state.targetLang)];
  document.dispatchEvent(new Event("civic-language"));
  for (const option of document.getElementById("directSchemeSelect").options) {
    const scheme = state.schemesList.find(item => item.scheme_id === option.value);
    if (scheme) option.textContent = strings[scheme.scheme_id] || scheme.scheme_name;
  }
  document.getElementById("voiceGuideLabel").textContent = strings[state.voiceGuideEnabled ? "voiceOn" : "voiceOff"];
  document.getElementById("registryTransparencyBadge").textContent = strings.registryLabel;
  // Re-render dynamic banners/tables in active language
  if (state.familyData) {
    renderFamilyDisplay(state.familyData);
  }
  const railTheme = document.querySelector("#desktopUtilityRail [data-theme-toggle]");
  railTheme.title = strings.darkModeLabel;
  railTheme.setAttribute("aria-label", strings.darkModeLabel);
  if (state.isDirectMode) {
    document.getElementById("modeBadge").textContent = strings.modeBadgeDirect;
    document.getElementById("applicantBannerName").textContent = strings.directApplicantName;
  } else if (state.selectedMember) {
    document.getElementById("modeBadge").textContent = strings.modeBadgeHousehold;
  }
  updateTargetSchemeBanner();
  renderSchemeDocumentMatrix();

  if (state.currentStep === 3 && state.auditResult?.overall_status === "APPLICATION_READY") {
    populateStep3Form();
  }

  if (document.body.dataset.workspace === "operator" && state.auditResult && state.auditResult.document_checks) {
    await translateExistingAudit(langCode);
  }
}

async function translateExistingAudit(langCode) {
  const generation = verificationGeneration;
  if (!state.auditResult || !state.auditResult.document_checks) return;
  try {
    const res = await fetch("/api/translate_audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        checks: state.auditResult.document_checks,
        target_lang: langCode,
      }),
    });
    if (res.ok) {
      const data = await res.json();
      if (generation !== verificationGeneration) return;
      if (state.targetLang !== langCode || !state.auditResult) return;
      state.auditResult.document_checks = data.checks;
      renderAuditScoreCard(state.auditResult);
    }
  } catch (err) {
    if (generation !== verificationGeneration) return;
    console.warn("Could not translate existing audit:", err);
  }
}

let guidePlayer;
function stopGuidedSpeech() {
  guidePlayer?.stop();
}

function speakGuidedPrompt(text, force = false) {
  if ((!state.voiceGuideEnabled && !force) || !text) return;
  const prompt = text.replace(/\s+/gu, " ").trim();
  if (!prompt) return;
  if (state.voiceGuideEnabled) state.lastVoicePrompt = prompt;
  document.getElementById("html5AudioPlayer")?.pause();
  guidePlayer?.play(spokenGuideText(prompt, state.targetLang), state.targetLang,
    Number(document.getElementById("voiceSpeed").value));
}

function announceCurrentStepVoice(stepNum = state.currentStep) {
  if (!state.voiceGuideEnabled) return;
  if (document.body.dataset.workspace === "citizen") {
    speakGuidedPrompt(state.citizenGuidePrompt?.());
    return;
  }
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  if (state.currentView === "home") {
    speakGuidedPrompt(strings.homeHeroSub);
  } else if (stepNum === 2) {
    speakGuidedPrompt([strings.step2Title, state.selectedSchemeName, strings.step2Desc, strings.btnRunAuditText].filter(Boolean).join(". "));
  } else if (stepNum === 3) {
    speakGuidedPrompt(isAuditReady() ? strings.step3UnlockedSub : strings.step3LockedDesc);
  } else {
    speakGuidedPrompt(strings.s1Subheading);
  }
}

function setupVoiceGuideControls() {
  const toggle = document.getElementById("voiceGuideToggleBtn");
  const label = document.getElementById("voiceGuideLabel");
  const replay = document.getElementById("voiceGuideReplayBtn");
  const stop = document.getElementById("voiceGuideStopBtn");
  const status = document.getElementById("voiceGuideStatus");
  const panel = document.getElementById("voicePanel");
  const progress = document.getElementById("voiceProgress");
  const speed = document.getElementById("voiceSpeed");
  let phaseName = "idle", position = "";
  const copy = key => CIVIC_COPY[key][CIVIC_LANGUAGES.indexOf(state.targetLang)];
  speed.onchange = () => {
    if (state.voiceGuideEnabled && state.lastVoicePrompt) speakGuidedPrompt(state.lastVoicePrompt);
    else if (phaseName!=="idle") stopGuidedSpeech();
  };
  function syncUi() {
    const on = state.voiceGuideEnabled;
    const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
    toggle.setAttribute("aria-pressed", String(on));
    label.textContent = strings[on ? "voiceOn" : "voiceOff"];
    toggle.title = label.textContent;
    replay.title = strings.replay;
    stop.title = strings.stopAudio;
    panel.hidden = !on && phaseName === "idle";
    panel.dataset.phase = phaseName;
    progress.textContent = phaseName === "speaking" ? copy("speakingNow")+position
      : phaseName === "loading" ? copy("loadingVoice") : phaseName==="unavailable" ? "" : copy("guideReady");
    replay.classList.toggle("hidden", !on);
    stop.classList.toggle("hidden", !on && !toggle.hasAttribute("data-speaking") && !toggle.hasAttribute("aria-busy") && status.hidden);
  }
  guidePlayer = createGuidePlayer(window.speechSynthesis, window.SpeechSynthesisUtterance, (phase, text) => {
    phaseName = phase;
    toggle.toggleAttribute("data-speaking", phase === "speaking");
    if (phase === "loading") toggle.setAttribute("aria-busy","true");
    else toggle.removeAttribute("aria-busy");
    status.hidden = phase !== "unavailable";
    status.textContent = status.hidden ? "" : CIVIC_COPY.voiceUnavailable[CIVIC_LANGUAGES.indexOf(state.targetLang)] + " " + text;
    syncUi();
  }, createServerVoice(), (_, index, count) => {
    position = count > 1 ? " · "+index+" / "+count : "";
  });
  toggle.addEventListener("click", () => {
    state.voiceGuideEnabled = !state.voiceGuideEnabled;
    syncUi();
    if (state.voiceGuideEnabled) announceCurrentStepVoice();
    else stopGuidedSpeech();
  });
  replay.addEventListener("click", () => {
    if (state.lastVoicePrompt) speakGuidedPrompt(state.lastVoicePrompt);
    else announceCurrentStepVoice();
  });
  stop.addEventListener("click", stopGuidedSpeech);
  document.addEventListener("civic-language", () => {
    state.lastVoicePrompt = "";
    stopGuidedSpeech();
    syncUi();
    // Wait for the citizen view to finish translating its visible labels.
    queueMicrotask(() => announceCurrentStepVoice());
  });
  window.addEventListener("pagehide", stopGuidedSpeech);
  syncUi();
}

// 3. 3-Step Navigation, Strict Gating & History API
function isAuditReady() {
  return Boolean(
    state.auditId && state.auditResult && state.auditResult.overall_status === "APPLICATION_READY"
  );
}

function updateStepTabsState() {
  const step2Locked = (state.unlockedStep || 1) < 2;
  const step3Locked = !isAuditReady();
  const lockMap = { 1: false, 2: step2Locked, 3: step3Locked };

  for (let i = 1; i <= 3; i++) {
    const tab = document.getElementById(`stepTab${i}`);
    if (!tab) continue;
    const locked = Boolean(lockMap[i]);
    tab.disabled = locked;
    tab.setAttribute("aria-disabled", String(locked));
    tab.classList.toggle("step-locked", locked);
  }
}

function navigateTo(view, { push = true, replace = false } = {}) {
  const homeEl = document.getElementById("homeView");
  const wizardEl = document.getElementById("wizardContainer");
  if (!homeEl || !wizardEl) return;

  if (view === "home") {
    state.currentView = "home";
    homeEl.classList.remove("hidden");
    wizardEl.classList.add("hidden");
    if (push && window.history && window.history.pushState) {
      window.history.pushState({ ...history.state, view: "home" }, "", "#home");
    } else if (replace && window.history && window.history.replaceState) {
      window.history.replaceState({ ...history.state, view: "home" }, "", "#home");
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
    if (document.body.dataset.workspace === "operator") announceCurrentStepVoice();
    return;
  }

  const stepMatch = /^step([123])$/.exec(String(view));
  const stepNum = stepMatch ? Number(stepMatch[1]) : 1;
  switchStep(stepNum, { push, replace });
}

function handlePopState(e) {
  // Citizen navigation is handled by civic.js, not the operator wizard.
  if (e?.state?.civicVisit?.mode === "citizen") return;
  const rawView = (e && e.state && e.state.view) || (window.location.hash ? window.location.hash.slice(1) : "home");
  if (rawView === "step2" && (state.unlockedStep || 1) < 2) {
    const fallback = state.currentView === "home" ? "home" : "step1";
    navigateTo(fallback, { push: false, replace: true });
    return;
  }
  if (rawView === "step3" && !isAuditReady()) {
    const fallback = (state.unlockedStep || 1) >= 2 ? "step2" : (state.currentView === "home" ? "home" : "step1");
    navigateTo(fallback, { push: false, replace: true });
    return;
  }
  navigateTo(rawView || "home", { push: false });
}

function switchStep(stepNum, { push = true, replace = false } = {}) {
  if (stepNum === 2 && (state.unlockedStep || 1) < 2) return false;
  if (stepNum === 3 && !isAuditReady()) return false;

  const homeEl = document.getElementById("homeView");
  const wizardEl = document.getElementById("wizardContainer");
  if (homeEl) homeEl.classList.add("hidden");
  if (wizardEl) wizardEl.classList.remove("hidden");

  state.currentStep = stepNum;
  state.currentView = `step${stepNum}`;

  for (let i = 1; i <= 3; i++) {
    const tab = document.getElementById(`stepTab${i}`);
    const sec = document.getElementById(`stepSection${i}`);
    if (i === stepNum) {
      tab.className = "step-item active flex items-center space-x-3 text-left p-2 rounded-lg transition";
      sec.classList.remove("hidden");
    } else if (i < stepNum) {
      tab.className = "step-item completed flex items-center space-x-3 text-left p-2 rounded-lg transition";
      sec.classList.add("hidden");
    } else {
      tab.className = "step-item inactive flex items-center space-x-3 text-left p-2 rounded-lg transition";
      sec.classList.add("hidden");
    }
  }
  updateStepTabsState();

  if (stepNum === 3) {
    const ready = isAuditReady();
    const lockedBanner = document.getElementById("step3LockedBanner");
    const unlockedArea = document.getElementById("step3UnlockedArea");
    if (ready) {
      lockedBanner.classList.add("hidden");
      unlockedArea.classList.remove("hidden");
      populateStep3Form();
    } else {
      lockedBanner.classList.remove("hidden");
      unlockedArea.classList.add("hidden");
    }
  }

  if (push && window.history && window.history.pushState) {
    window.history.pushState({ ...history.state, view: `step${stepNum}` }, "", `#step${stepNum}`);
  } else if (replace && window.history && window.history.replaceState) {
    window.history.replaceState({ ...history.state, view: `step${stepNum}` }, "", `#step${stepNum}`);
  }

  rememberVisit();
  if (document.body.dataset.workspace === "operator") announceCurrentStepVoice(stepNum);
  return true;
}

// 4. Step 1: UP Family ID Lookup & Member Table
function renderFamilyDisplay(d) {
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;

  document.getElementById("hHead").textContent = d.household_head;
  document.getElementById("hLocation").textContent = `${d.district} (${d.tehsil})`;
  document.getElementById("hCategory").textContent = `${d.caste_category} • ${d.residence_area}`;
  document.getElementById("hIncome").textContent = d.annual_income_inr != null
    ? `Rs. ${Number(d.annual_income_inr).toLocaleString("en-IN")}/yr`
    : strings.hIncomePending;
  const badgeEl = document.getElementById("registryTransparencyBadge");
  if (badgeEl && d.registry_label) {
    badgeEl.textContent = d.registry_label;
  }
  document.getElementById("hRation").textContent = d.ration_card_no;
  document.getElementById("proactiveCountBadge").textContent =
    `${d.total_proactive_schemes_found} ${strings.proactiveDiscoveredSuffix}`;

  const kpiBenefit = document.getElementById("kpiTotalBenefit");
  if (kpiBenefit) {
    kpiBenefit.textContent = d.total_benefit_unlocked_formatted || "₹0";
  }
  const kpiMatched = document.getElementById("kpiMatchedSchemes");
  if (kpiMatched) {
    kpiMatched.textContent = String(d.matched_schemes_count ?? d.total_proactive_schemes_found ?? 0);
  }
  const kpiMatchedSub = document.getElementById("kpiMatchedSub");
  if (kpiMatchedSub) {
    const eligMem = d.eligible_members_count ?? 0;
    const totMem = (d.members || []).length;
    kpiMatchedSub.textContent = `Across ${eligMem} of ${totMem} household members`;
  }
  const kpiBlocked = document.getElementById("kpiBlockedTraps");
  if (kpiBlocked) {
    kpiBlocked.textContent = String(d.blocked_schemes_count ?? 0);
  }

  const tbody = document.getElementById("membersTableBody");
  tbody.innerHTML = "";

  d.members.forEach((m) => {
    const tr = document.createElement("tr");
    tr.className = "hover:bg-slate-50 transition";

    const tdName = document.createElement("td");
    tdName.className = "p-3.5";
    tdName.innerHTML = `<div class="font-bold text-slate-900"></div><div class="text-xs text-slate-500"></div>`;
    tdName.children[0].textContent = m.name;
    tdName.children[1].textContent = CIVIC_COPY[m.relationship]?.[CIVIC_LANGUAGES.indexOf(state.targetLang)] || m.relationship;

    const tdAge = document.createElement("td");
    tdAge.className = "p-3.5";
    tdAge.textContent = `${m.age} ${strings.yrsLabel} • ${m.gender}`;

    const tdOcc = document.createElement("td");
    tdOcc.className = "p-3.5 text-xs text-slate-600";
    tdOcc.textContent = m.occupation;

    const tdSchemes = document.createElement("td");
    tdSchemes.className = "p-3.5";
    if (m.eligible_schemes && m.eligible_schemes.length > 0) {
      m.eligible_schemes.forEach((s) => {
        const badge = document.createElement("span");
        badge.className = "inline-block bg-emerald-50 text-emerald-800 border border-emerald-300 font-bold px-2 py-0.5 rounded text-[11px] mr-1.5 mb-1";
        badge.textContent = `✓ ${UI_STRINGS[state.targetLang][s.scheme_id] || s.scheme_name}`;
        tdSchemes.appendChild(badge);
      });
    } else {
      const noneSpan = document.createElement("div");
      noneSpan.className = "text-xs text-slate-400 font-medium";
      noneSpan.textContent = strings.noActiveSchemes;
      tdSchemes.appendChild(noneSpan);
    }

    if (m.rejected_explanations && m.rejected_explanations.length > 0) {
      const rejWrap = document.createElement("div");
      rejWrap.className = "mt-1 flex flex-wrap gap-1";
      m.rejected_explanations.forEach((msg) => {
        const chip = document.createElement("span");
        chip.className = "inline-block bg-slate-100 text-slate-600 border border-slate-200 px-1.5 py-0.5 rounded text-[10px]";
        chip.textContent = `✕ ${msg}`;
        rejWrap.appendChild(chip);
      });
      tdSchemes.appendChild(rejWrap);
    }

    const tdAction = document.createElement("td");
    tdAction.className = "p-3.5 text-center";
    if (m.eligible_schemes && m.eligible_schemes.length > 0) {
      const btnWrap = document.createElement("div");
      btnWrap.className = "flex flex-col gap-1.5 items-center";
      m.eligible_schemes.forEach((s) => {
        const actionBtn = document.createElement("button");
        actionBtn.className = "px-3 py-1 bg-[#1D0A69] text-white font-bold text-xs rounded hover:bg-[#2A1187] shadow-sm transition whitespace-nowrap";
        actionBtn.textContent = m.eligible_schemes.length > 1 ? `${strings.btnApplyCoPilot}: ${UI_STRINGS[state.targetLang][s.scheme_id] || s.scheme_name}` : strings.btnApplyCoPilot;
        actionBtn.addEventListener("click", () => applyForMember(m.name, s.scheme_id, s.scheme_name));
        btnWrap.appendChild(actionBtn);
      });
      tdAction.appendChild(btnWrap);
    } else {
      tdAction.innerHTML = `<span class="text-xs text-slate-400">—</span>`;
    }

    tr.appendChild(tdName);
    tr.appendChild(tdAge);
    tr.appendChild(tdOcc);
    tr.appendChild(tdSchemes);
    tr.appendChild(tdAction);
    tbody.appendChild(tr);
  });
}

async function loadDemoFamily(familyId) {
  if (!familyId) return;
  state.familyId = familyId;
  state.familyData = null;
  document.getElementById("familyIdInput").value = familyId;
  hideFamilyError();

  // Immediately clear prior household & verification state before async fetch
  const displayArea = document.getElementById("householdDisplayArea");
  if (displayArea) displayArea.classList.add("hidden");
  const tbody = document.getElementById("membersTableBody");
  if (tbody) tbody.innerHTML = "";
  const verifiedBanner = document.getElementById("familyVerifiedBanner");
  if (verifiedBanner) verifiedBanner.classList.add("hidden");
  state.unlockedStep = 1;
  resetVerificationState();
  const generation = verificationGeneration;

  const btn = document.getElementById("lookupFamilyBtn");
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  btn.disabled = true;
  btn.innerHTML = `<svg class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24" aria-hidden="true"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z"></path></svg><span>${strings.verifyingLabel || "Verifying Family ID..."}</span>`;

  try {
    const res = await fetch(`/api/family/${encodeURIComponent(familyId)}`);
    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || strings.familyNotFoundMsg);
    }
    const json = await res.json();
    if (generation !== verificationGeneration) return;
    state.familyData = json.data;
    state.familyId = json.data.family_id;
    renderFamilyDisplay(state.familyData);
    hideFamilyError();
    if (verifiedBanner) {
      const msgEl = document.getElementById("familyVerifiedMsg");
      const mCount = (state.familyData.members || []).length;
      if (msgEl) {
        msgEl.textContent = `Verified: ${state.familyData.household_head} • ${state.familyData.district} (${mCount} members loaded)`;
      }
      verifiedBanner.classList.remove("hidden");
    }
    if (displayArea) displayArea.classList.remove("hidden");
    const eligSchemes = (state.familyData.members || []).reduce((acc, m) => acc + (m.eligible_schemes || []).length, 0);
    if (document.body.dataset.workspace === "operator") {
      const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
      speakGuidedPrompt(CIVIC_COPY.verified[CIVIC_LANGUAGES.indexOf(state.targetLang)] + ". " + strings.eligible + " " + eligSchemes);
    }
  } catch (err) {
    if (generation !== verificationGeneration) return;
    if (verifiedBanner) verifiedBanner.classList.add("hidden");
    showFamilyError(err.message);
  } finally {
    const latestStrings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
    btn.disabled = false;
    btn.innerHTML = `<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-4.35-4.35M17 11a6 6 0 11-12 0 6 6 0 0112 0z"/></svg><span id="btnVerifyFamily" data-i18n="btnVerifyFamily">${latestStrings.btnVerifyFamily}</span>`;
  }
}

function startDirectMode() {
  state.isDirectMode = true;
  state.familyData = null;
  state.familyId = "DIRECT_MODE";
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  state.selectedMember = strings.directApplicantName;

  const schemeSelect = document.getElementById("directSchemeSelect");
  if (schemeSelect && schemeSelect.options.length > 0) {
    state.selectedSchemeId = schemeSelect.value;
    state.selectedSchemeName = getSelectedSchemeConfig()?.scheme_name || schemeSelect.options[schemeSelect.selectedIndex].textContent;
  }

  resetVerificationState(`${strings.directApplicantName} (${state.selectedSchemeName})`);
  document.getElementById("modeBadge").textContent = strings.modeBadgeDirect;
  document.getElementById("applicantBannerName").textContent = strings.directApplicantName;
  updateTargetSchemeBanner();
  document.getElementById("directModeSelectors").classList.remove("hidden");
  renderSchemeDocumentMatrix();

  state.unlockedStep = Math.max(state.unlockedStep || 1, 2);
  updateStepTabsState();
  switchStep(2);
}

function applyForMember(name, schemeId, schemeName) {
  state.isDirectMode = false;
  state.selectedMember = name;
  state.selectedSchemeId = schemeId || "";
  state.selectedSchemeName = schemeName;
  resetVerificationState(`${name} — ${schemeName}`);

  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  document.getElementById("modeBadge").textContent = strings.modeBadgeHousehold;
  document.getElementById("applicantBannerName").textContent = name;
  updateTargetSchemeBanner();
  document.getElementById("directModeSelectors").classList.add("hidden");
  renderSchemeDocumentMatrix();

  state.unlockedStep = Math.max(state.unlockedStep || 1, 2);
  updateStepTabsState();
  switchStep(2);
}

function verifyAnotherFamilyMember() {
  resetVerificationState();
  switchStep(1);
  const displayArea = document.getElementById("householdDisplayArea");
  if (displayArea && state.familyData) {
    displayArea.classList.remove("hidden");
    displayArea.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

function checkDifferentFamilyId() {
  state.familyData = null;
  state.familyId = "";
  state.selectedMember = null;
  state.unlockedStep = 1;
  const inp = document.getElementById("familyIdInput");
  if (inp) inp.value = "";
  const displayArea = document.getElementById("householdDisplayArea");
  if (displayArea) displayArea.classList.add("hidden");
  const verifiedBanner = document.getElementById("familyVerifiedBanner");
  if (verifiedBanner) verifiedBanner.classList.add("hidden");
  const tbody = document.getElementById("membersTableBody");
  if (tbody) tbody.innerHTML = "";
  hideFamilyError();
  resetVerificationState();
  switchStep(1);
  if (inp) setTimeout(() => inp.focus(), 60);
}

// 5. Step 2: Declarative Dynamic Document Matrix & Portal Header Bar
function renderPortalLinksInto(container, scheme) {
  if (!container || !scheme) return;
  container.innerHTML = "";
  const links = [];
  if (scheme.direct_apply_url) {
    links.push({ label: UI_STRINGS[state.targetLang].applyPortal, url: scheme.direct_apply_url, primary: true });
  }
  if (scheme.official_portal_url && scheme.official_portal_url !== scheme.direct_apply_url) {
    links.push({ label: UI_STRINGS[state.targetLang].officialSite, url: scheme.official_portal_url, primary: false });
  }
  if (scheme.secondary_portal_url) {
    links.push({ label: UI_STRINGS[state.targetLang].otherSite, url: scheme.secondary_portal_url, primary: false });
  }

  links.forEach((lk) => {
    const a = document.createElement("a");
    a.href = lk.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.className = lk.primary
      ? "px-2.5 py-1 rounded bg-[#1D0A69] text-white font-bold text-[11px] hover:bg-[#2A1187] transition inline-flex items-center space-x-1"
      : "px-2.5 py-1 rounded bg-white border border-slate-300 text-slate-800 font-semibold text-[11px] hover:bg-slate-100 transition inline-flex items-center space-x-1";
    a.innerHTML = `<span>${lk.label}</span><svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"/></svg>`;
    container.appendChild(a);
  });
}

const URDU_DOCUMENT_LABELS = {
  "Aadhaar & UP Address Proof (Age 21–40)": "آدھار اور یو پی پتے کا ثبوت (عمر ۲۱ تا ۴۰)",
  "Aadhaar / Age Proof (Age >= 60)": "آدھار / عمر کا ثبوت (۶۰ سال یا زیادہ)",
  "Aadhaar / Citizen Identity Proof": "آدھار / شہری شناخت کا ثبوت",
  "Aadhaar / Citizen Identity Proof (Age >= 18)": "آدھار / شہری شناخت کا ثبوت (۱۸ سال یا زیادہ)",
  "Aadhaar / Citizen Identity Proof (Female >= 18)": "آدھار / شہری شناخت کا ثبوت (خاتون، ۱۸ سال یا زیادہ)",
  "Aadhaar / UP Residence & Age Proof (>= 18)": "آدھار / یو پی رہائش اور عمر کا ثبوت (۱۸ سال یا زیادہ)",
  "Aadhaar Card & eKYC Proof": "آدھار کارڈ اور ای کے وائی سی ثبوت",
  "Aadhaar-Seeded Bank Passbook (DBT)": "آدھار سے منسلک بینک پاس بک (ڈی بی ٹی)",
  "Bank Passbook / Cancelled Cheque": "بینک پاس بک / منسوخ شدہ چیک",
  "Bank Passbook 1st Page": "بینک پاس بک کا پہلا صفحہ",
  "Bride Aadhaar & Age Proof (>= 18 yrs)": "دلہن کا آدھار اور عمر کا ثبوت (۱۸ سال یا زیادہ)",
  "Bride Bank Passbook (DBT)": "دلہن کی بینک پاس بک (ڈی بی ٹی)",
  "Caste / Disability Certificate (Optional)": "ذات / معذوری کا سرٹیفکیٹ (اختیاری)",
  "Caste Certificate (SC/ST/OBC; Optional for General)": "ذات کا سرٹیفکیٹ (ایس سی / ایس ٹی / او بی سی، عام زمرے کے لیے اختیاری)",
  "Claimant Bank Passbook (DBT)": "دعویدار کی بینک پاس بک (ڈی بی ٹی)",
  "Class 8+ Marksheet & Age Proof": "آٹھویں یا اس سے اوپر کی مارک شیٹ اور عمر کا ثبوت",
  "Current Fee Receipt & Admission Proof": "موجودہ فیس کی رسید اور داخلے کا ثبوت",
  "Current Fee Receipt & Bonafide Slip": "موجودہ فیس کی رسید اور زیر تعلیم ہونے کا ثبوت",
  "Death Cert / Divorce Decree (If Remarriage)": "وفات کا سرٹیفکیٹ / طلاق کا فیصلہ (دوبارہ شادی کے لیے)",
  "Death Certificate or Medical Disability Certificate": "وفات یا طبی معذوری کا سرٹیفکیٹ",
  "Enterprise Project Report (DPR)": "کاروباری منصوبے کی رپورٹ",
  "FIR / GD Entry & Post-Mortem Report": "ایف آئی آر / جی ڈی اندراج اور پوسٹ مارٹم رپورٹ",
  "Girl Child Birth Certificate": "بچی کی پیدائش کا سرٹیفکیٹ",
  "Groom Aadhaar & Age Proof (>= 21 yrs)": "دولہے کا آدھار اور عمر کا ثبوت (۲۱ سال یا زیادہ)",
  "Husband's Death Certificate": "شوہر کی وفات کا سرٹیفکیٹ",
  "Khatauni / Registered Lease / Bataidari Proof": "کھتونی / رجسٹرڈ پٹہ / بٹائی داری کا ثبوت",
  "Loan Project Report (Optional)": "قرض کے منصوبے کی رپورٹ (اختیاری)",
  "NPCI/Aadhaar-Seeded Bank Passbook": "این پی سی آئی / آدھار سے منسلک بینک پاس بک",
  "Notarized Non-Subsidy Affidavit (Optional for Pre-Audit)": "سبسڈی وصول نہ کرنے کا مصدقہ حلف نامہ (ابتدائی جانچ کے لیے اختیاری)",
  "PAN Card": "پین کارڈ",
  "Parent / Applicant Aadhaar & UP Residence Proof": "والدین / درخواست گزار کا آدھار اور یو پی رہائش کا ثبوت",
  "Parent / Girl Child Bank Passbook (DBT)": "والدین / بچی کی بینک پاس بک (ڈی بی ٹی)",
  "Passport Photo & Signature (JPG <= 20 KB)": "پاسپورٹ تصویر اور دستخط (JPG، زیادہ سے زیادہ ۲۰ KB)",
  "Passport Size Photograph (JPG <= 50 KB)": "پاسپورٹ سائز تصویر (JPG، زیادہ سے زیادہ ۵۰ KB)",
  "Passport Size Photograph (JPG <= 50 KB, Optional)": "پاسپورٹ سائز تصویر (JPG، زیادہ سے زیادہ ۵۰ KB، اختیاری)",
  "Previous Qualifying Marksheet": "پچھلے کامیاب امتحان کی مارک شیٹ",
  "Skill Training / ITI / Diploma / Degree Certificate": "ہنر کی تربیت / آئی ٹی آئی / ڈپلومہ / ڈگری کا سرٹیفکیٹ",
  "Traditional/Modern Trade Verification Certificate": "روایتی / جدید پیشے کی تصدیق کا سرٹیفکیٹ",
  "UDID / CMO Disability Certificate (>= 40%)": "یو ڈی آئی ڈی / سی ایم او معذوری سرٹیفکیٹ (۴۰ فیصد یا زیادہ)",
  "UP Bhulekh Khatauni / Landholding Record": "یو پی بھولیکھ کھتونی / زمین کی ملکیت کا ریکارڈ",
  "UP Form-5 Birth / Immunization Proof OR School Admission / Marksheet": "یو پی فارم ۵ پیدائش / ٹیکہ کاری کا ثبوت یا اسکول داخلہ / مارک شیٹ",
  "Victim / Claimant Aadhaar & Age Proof (18–70 yrs)": "متاثرہ فرد / دعویدار کا آدھار اور عمر کا ثبوت (۱۸ تا ۷۰ سال)",
  "e-District Income Certificate": "ای ڈسٹرکٹ آمدنی کا سرٹیفکیٹ",
  "e-District Income Certificate (<= Rs. 2,00,000)": "ای ڈسٹرکٹ آمدنی کا سرٹیفکیٹ (زیادہ سے زیادہ ₹۲٬۰۰٬۰۰۰)",
  "e-District Income Certificate (<= Rs. 2,50,000)": "ای ڈسٹرکٹ آمدنی کا سرٹیفکیٹ (زیادہ سے زیادہ ₹۲٬۵۰٬۰۰۰)",
  "e-District Income Certificate (<= Rs. 3,00,000)": "ای ڈسٹرکٹ آمدنی کا سرٹیفکیٹ (زیادہ سے زیادہ ₹۳٬۰۰٬۰۰۰)",
  "e-District Income Certificate (Rural <=46,080 / Urban <=56,460)": "ای ڈسٹرکٹ آمدنی کا سرٹیفکیٹ (دیہی حد ₹۴۶٬۰۸۰ / شہری حد ₹۵۶٬۴۶۰)",
  "e-District OBC Caste Certificate": "ای ڈسٹرکٹ او بی سی ذات کا سرٹیفکیٹ",
  "e-District SC/ST Caste Certificate": "ای ڈسٹرکٹ ایس سی / ایس ٹی ذات کا سرٹیفکیٹ"
};

function documentLabel(slot) {
  if (state.targetLang === "ur") return URDU_DOCUMENT_LABELS[slot.label_en] || slot.label_en || slot.slot_id;
  if (state.targetLang !== "en" && slot.label_hi) return slot.label_hi;
  return slot.label_en || slot.slot_id;
}

function renderSchemeDocumentMatrix() {
  const scheme = getSelectedSchemeConfig();
  const grid = document.getElementById("dynamicSlotsGrid");
  if (!grid || !scheme) return;

  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  const slots = [...(scheme.document_slots || [])].sort((a, b) => (a.order || 99) - (b.order || 99));

  const statusBadge = document.getElementById("schemeFormStatusBadge");
  if (statusBadge) statusBadge.textContent = scheme.form_status || "ONLINE_PORTAL_DIRECT";

  const countLabel = document.getElementById("schemeSlotsCountLabel");
  if (countLabel) {
    const reqCount = slots.filter((s) => s.required).length;
    countLabel.textContent = strings.slots.replace("{required}", reqCount).replace("{total}", slots.length);
  }

  renderPortalLinksInto(document.getElementById("schemePortalLinksRow"), scheme);

  grid.innerHTML = "";
  slots.forEach((slot) => {
    const slotId = slot.slot_id;
    const isReq = Boolean(slot.required);
    const fmtLabel = `${(slot.portal_format || "pdf").toUpperCase()} <= ${slot.max_kb || 100} KB`;
    const primaryLabel = documentLabel(slot);

    const dz = document.createElement("div");
    dz.id = `dropzoneSlot_${slotId}`;
    dz.className = "dropzone-container slot-card rounded-xl p-4 flex flex-col items-center justify-center text-center cursor-pointer min-h-[220px] relative";

    const inp = document.createElement("input");
    inp.type = "file";
    inp.id = `inputSlot_${slotId}`;
    inp.accept = "image/png,image/jpeg,image/webp";
    inp.setAttribute("capture", "environment");
    inp.className = "hidden";
    inp.addEventListener("change", (ev) => {
      if (ev.target.files.length > 0) {
        setSlotFile(slotId, ev.target.files[0]);
      }
    });

    const previewBox = document.createElement("div");
    previewBox.id = `previewSlotContainer_${slotId}`;
    previewBox.className = "hidden w-full h-full flex flex-col items-center justify-between";
    previewBox.innerHTML = `
      <img id="previewSlotImg_${slotId}" class="max-h-24 mx-auto rounded border border-slate-300 object-contain shadow-sm mb-1.5" alt="${primaryLabel}">
      <div class="w-full">
        <span id="previewSlotName_${slotId}" class="text-xs font-semibold text-slate-800 truncate block px-1"></span>
        <span id="previewSlotSize_${slotId}" class="text-[10px] text-emerald-700 font-bold bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200 inline-block mt-1"></span>
      </div>
      <button type="button" id="clearSlotBtn_${slotId}" class="mt-2 text-[11px] text-red-600 font-bold hover:underline">${strings.btnRemove || "Remove"}</button>
    `;

    const promptBox = document.createElement("div");
    promptBox.id = `promptSlotContainer_${slotId}`;
    promptBox.className = "flex flex-col items-center";
    promptBox.innerHTML = `
      <div class="flex items-center gap-1.5 mb-2">
        <span class="text-[10px] font-bold px-1.5 py-0.5 rounded bg-indigo-100 text-[#1D0A69]">#${slot.order || 1}</span>
        <span class="text-[10px] font-bold px-1.5 py-0.5 rounded ${isReq ? "bg-red-50 text-red-700 border border-red-200" : "bg-slate-100 text-slate-600 border border-slate-200"}">${isReq ? (strings.dropRequiredBadge || "Required") : (strings.dropOptionalBadge || "Optional")}</span>
        <span class="text-[10px] font-mono px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200">${fmtLabel}</span>
      </div>
      <span class="font-bold text-xs sm:text-sm text-slate-800">${primaryLabel}${isReq ? " *" : ""}</span>
      <span class="text-[11px] text-blue-700 font-semibold mt-2 underline">${strings.dropPromptClick || "Click or Drag & Drop"}</span>
    `;

    dz.appendChild(inp);
    dz.appendChild(previewBox);
    dz.appendChild(promptBox);

    dz.addEventListener("click", (e) => {
      if (e.target.tagName === "BUTTON") return;
      inp.click();
    });
    dz.addEventListener("dragover", (e) => {
      e.preventDefault();
      dz.classList.add("dragover");
    });
    dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
    dz.addEventListener("drop", (e) => {
      e.preventDefault();
      dz.classList.remove("dragover");
      if (e.dataTransfer.files.length > 0) {
        setSlotFile(slotId, e.dataTransfer.files[0]);
      }
    });

    grid.appendChild(dz);

    const clrBtn = document.getElementById(`clearSlotBtn_${slotId}`);
    if (clrBtn) {
      clrBtn.addEventListener("click", (ev) => clearSlotFile(ev, slotId));
    }
    if (state.slotFiles[slotId]) {
      setSlotFile(slotId, state.slotFiles[slotId]);
    }
  });
}

const JURY_SPECIMEN_PRESETS = {
  ramesh_blurry: {
    label: "Ramesh Kumar — Blurry Income Cert Fail (OBC Post-Matric)",
    familyId: "UP-FID-2026-881942",
    memberName: "Ramesh Kumar",
    schemeId: "up_post_matric_obc",
    schemeName: "UP Post-Matric Scholarship (OBC)",
    files: {
      id_card: "/specimens/ramesh_blurry/01_identity_card.jpg",
      income_cert: "/specimens/ramesh_blurry/02_income_cert_BLURRY.jpg",
      caste_cert: "/specimens/ramesh_blurry/03_caste_cert.jpg",
      prev_marksheet: "/specimens/ramesh_blurry/04_marksheet.jpg",
      fee_bonafide: "/specimens/ramesh_blurry/05_fee_receipt.jpg",
      bank_passbook: "/specimens/ramesh_blurry/06_bank_passbook.jpg",
    },
  },
  ramesh_valid: {
    label: "Ramesh Kumar — Valid OBC Post-Matric Scholarship",
    familyId: "UP-FID-2026-881942",
    memberName: "Ramesh Kumar",
    schemeId: "up_post_matric_obc",
    schemeName: "UP Post-Matric Scholarship (OBC)",
    files: {
      id_card: "/specimens/ramesh_valid/01_identity_card.jpg",
      income_cert: "/specimens/ramesh_valid/02_income_cert_VALID.jpg",
      caste_cert: "/specimens/ramesh_valid/03_caste_cert.jpg",
      prev_marksheet: "/specimens/ramesh_valid/04_marksheet.jpg",
      fee_bonafide: "/specimens/ramesh_valid/05_fee_receipt.jpg",
      bank_passbook: "/specimens/ramesh_valid/06_bank_passbook.jpg",
    },
  },
  sunita_widow: {
    label: "Sunita Devi — Valid Destitute Widow Pension",
    familyId: "UP-FID-2026-410285",
    memberName: "Sunita Devi",
    schemeId: "up_widow_pension",
    schemeName: "UP Nirashrit Mahila (Widow) Pension",
    files: {
      id_card: "/specimens/sunita_widow/01_identity_card.jpg",
      income_cert: "/specimens/sunita_widow/02_income_cert.jpg",
      death_cert: "/specimens/sunita_widow/04_death_cert_form6.jpg",
      bank_passbook: "/specimens/sunita_widow/06_bank_passbook.jpg",
    },
  },
};

async function loadJurySpecimen(presetKey, autoRun = true) {
  let generation = verificationGeneration;
  const preset = JURY_SPECIMEN_PRESETS[presetKey];
  if (!preset) return;
  const statusEl = document.getElementById("jurySandboxStatus");
  if (statusEl) statusEl.textContent = `Fetching real specimen scans for ${preset.label}...`;

  try {
    // Hydrate household state from real /api/family endpoint if possible
    const famRes = await fetch(`/api/family/${encodeURIComponent(preset.familyId)}`);
    if (famRes.ok) {
      const famJson = await famRes.json();
      if (generation !== verificationGeneration) return;
      state.familyId = preset.familyId;
      state.familyData = famJson.data;
      state.isDirectMode = false;
      const fidInp = document.getElementById("familyIdInput");
      if (fidInp) fidInp.value = preset.familyId;
      renderFamilyDisplay(state.familyData);
    } else {
      state.isDirectMode = true;
      state.familyId = "DIRECT_MODE";
    }
  } catch (_) {
    state.isDirectMode = true;
    state.familyId = "DIRECT_MODE";
  }

  if (generation !== verificationGeneration) return;
  state.selectedMember = preset.memberName;
  state.selectedSchemeId = preset.schemeId;
  state.selectedSchemeName = preset.schemeName;
  resetVerificationState(`${preset.memberName} — ${preset.schemeName}`);

  generation = verificationGeneration;
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  document.getElementById("modeBadge").textContent = state.isDirectMode ? strings.modeBadgeDirect : strings.modeBadgeHousehold;
  document.getElementById("applicantBannerName").textContent = preset.memberName;
  updateTargetSchemeBanner();
  document.getElementById("directModeSelectors").classList.toggle("hidden", !state.isDirectMode);
  renderSchemeDocumentMatrix();
  switchStep(2);

  try {
    const entries = Object.entries(preset.files);
    const loadedFiles = await Promise.all(
      entries.map(async ([slotId, url]) => {
        const resp = await fetch(url);
        if (!resp.ok) throw new Error(`Specimen fetch failed (${resp.status}) for ${url}`);
        const blob = await resp.blob();
        const filename = url.split("/").pop() || `${slotId}.jpg`;
        return [slotId, new File([blob], filename, { type: blob.type || "image/jpeg" })];
      })
    );
    if (generation !== verificationGeneration) return;
    loadedFiles.forEach(([slotId, fileObj]) => {
      setSlotFile(slotId, fileObj);
    });
    if (statusEl) {
      statusEl.textContent = `Loaded ${loadedFiles.length}/${entries.length} real specimen scans for ${preset.memberName}. ${autoRun ? "Running live audit..." : "Ready to audit."}`;
    }
    if (autoRun) {
      const completed = await runDocumentAudit();
      if (statusEl && generation === verificationGeneration) {
        statusEl.textContent = completed ? `Live audit completed for ${preset.label}.` : strings.auditRetry;
      }
    }
  } catch (err) {
    if (statusEl) statusEl.textContent = `Specimen load error: ${err.message}`;
    showAuditError(err.message);
  }
}

function setSlotFile(slotId, file) {
  hideAuditError();
  state.slotFiles[slotId] = file;
  const sizeKb = (file.size / 1024).toFixed(1) + " KB";

  const reader = new FileReader();
  reader.onload = (e) => {
    const imgEl = document.getElementById(`previewSlotImg_${slotId}`);
    const nameEl = document.getElementById(`previewSlotName_${slotId}`);
    const sizeEl = document.getElementById(`previewSlotSize_${slotId}`);
    const promptContainer = document.getElementById(`promptSlotContainer_${slotId}`);
    const previewContainer = document.getElementById(`previewSlotContainer_${slotId}`);

    if (imgEl) imgEl.src = e.target.result;
    if (nameEl) nameEl.textContent = file.name;
    if (sizeEl) sizeEl.textContent = sizeKb;

    if (promptContainer) promptContainer.classList.add("hidden");
    if (previewContainer) previewContainer.classList.remove("hidden");
  };
  reader.readAsDataURL(file);
}

function clearSlotFile(event, slotId) {
  if (event) event.stopPropagation();
  delete state.slotFiles[slotId];
  const inp = document.getElementById(`inputSlot_${slotId}`);
  if (inp) inp.value = "";
  const promptContainer = document.getElementById(`promptSlotContainer_${slotId}`);
  const previewContainer = document.getElementById(`previewSlotContainer_${slotId}`);
  if (promptContainer) promptContainer.classList.remove("hidden");
  if (previewContainer) previewContainer.classList.add("hidden");
}

// 6. Run Dynamic Document-First Pre-Submission Audit
async function runDocumentAudit() {
  const generation = verificationGeneration;
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  const scheme = getSelectedSchemeConfig();
  const reqSlots = (scheme?.document_slots || []).filter((s) => s.required);
  const missingLabels = reqSlots
    .filter((s) => !state.slotFiles[s.slot_id])
    .map(documentLabel);

  if (missingLabels.length > 0) {
    showAuditError(`${strings.missingDocsError || "Missing required documents:"} ${missingLabels.join(", ")}`);
    return;
  }
  hideAuditError();

  const btn = document.getElementById("runAuditBtn");
  document.getElementById("jurySandboxStatus").textContent = "";
  btn.disabled = true;
  btn.innerHTML = `<span>${strings.auditingLabel}</span>`;
  startAuditProgressStepper();

  try {
    const formData = new FormData();
    for (const [slotId, fileObj] of Object.entries(state.slotFiles)) {
      if (fileObj) {
        const compressed = await compressImageBeforeUpload(fileObj, 1600, 450);
        formData.append(`slot_${slotId}`, compressed);
      }
    }

    if (state.isDirectMode) {
      const cat = document.getElementById("directCategorySelect").value;
      const area = document.getElementById("directAreaSelect").value;
      const schemeId = document.getElementById("directSchemeSelect").value;
      state.selectedSchemeId = schemeId;
      formData.append("user_category", cat);
      formData.append("residence_area", area);
      formData.append("scheme_id", schemeId);
      formData.append("family_id", "DIRECT_MODE");
    } else {
      const cat = state.familyData ? state.familyData.caste_category : "OBC";
      const area = state.familyData ? state.familyData.residence_area : "Rural";
      formData.append("user_category", cat);
      formData.append("residence_area", area);
      if (state.selectedSchemeId) formData.append("scheme_id", state.selectedSchemeId);
      formData.append("family_id", state.familyId || "DIRECT_MODE");
    }

    formData.append("target_lang", state.targetLang);

    const json = await requestDocumentAudit(formData,undefined,event=>{
      if (generation!==verificationGeneration) return;
      displayAuditProgress(document.getElementById("manualProgress"),document.getElementById("manualProgressLabel"),event);
      _paintProgressStage(({preflight:1,queued:1,ocr:3,rules:4,finish:4})[event.stage], false, false);
    });
    if (generation !== verificationGeneration) return;
    state.auditId = json.audit_id;
    state.auditResult = json.audit_result;
    rememberVisit();
    state.copyPasteFields = json.copy_paste_fields || [];
    state.schemeMeta = json.scheme_meta || null;
    state.vernacularAdvisory = json.vernacular_advisory;
    state.pipelineTelemetry = json.pipeline_telemetry || null;
    state.unitEconomics = json.unit_economics || null;
    state.providers = json.providers || {};
    state.localOcr = json.local_ocr || {};
    if (json.scheme_name) {
      state.selectedSchemeName = json.scheme_name;
      updateTargetSchemeBanner();
    }

    const latestStrings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
    const m = json.preprocessor_metrics;
    if (m) {
      document.getElementById("badgeIdBlur").textContent = `${m.id_blur_score} (${m.id_is_blurry ? latestStrings.blurryTag : latestStrings.cleanTag})`;
      const angle = Number(m.income_deskew_angle || 0);
      document.getElementById("badgeDeskew").textContent = `${angle.toFixed(1)}° ${latestStrings.deskewCorrectedTag}`;

      const slotSizesSummary = Object.entries(m.slot_metrics || {})
        .map(([sid, sm]) => `${sid}: ${sm.processed_kb ?? sm.compressed_size_kb}/${sm.max_kb ?? 100}KB`)
        .join(" | ");
      document.getElementById("badgeSizeStatus").textContent =
        slotSizesSummary || `ID: ${m.id_size_kb} KB ${latestStrings.portalUnder100Tag}`;
      document.getElementById("badgeSizeStatus").className = m.portal_compression_ready
        ? "font-bold text-emerald-700"
        : "font-bold text-amber-700";

      renderPreflightProofGrid(m.slot_metrics || {});
    }

    renderConsistencyMatrix(state.auditResult?.consistency_matrix || []);
    renderAuditScoreCard(state.auditResult);

    if (state.auditResult.overall_status === "APPLICATION_READY") {
      state.unlockedStep = 3;
      updateStepTabsState();
      if (document.body.dataset.workspace === "operator") {
        const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
        speakGuidedPrompt(CIVIC_COPY.ready[CIVIC_LANGUAGES.indexOf(state.targetLang)] + ". " + strings.step3Desc);
      }
    } else {
      const topFail = (state.auditResult.document_checks || []).find((c) => !c.passed);
      if (document.body.dataset.workspace === "operator") {
        const reason = topFail?.fix_localized || topFail?.message_localized || topFail?.message_en || "";
        speakGuidedPrompt(CIVIC_COPY.reject[CIVIC_LANGUAGES.indexOf(state.targetLang)] + ". " + reason);
      }
    }

    // Floating Sathi rejection alert dot
    const errDot = document.getElementById("sathiErrorDot");
    if (errDot) {
      if (state.auditResult.overall_status !== "APPLICATION_READY") {
        errDot.classList.remove("hidden");
      } else {
        errDot.classList.add("hidden");
      }
    }

    if (json.vernacular_advisory) {
      const audioPlayer = document.getElementById("html5AudioPlayer");
      document.getElementById("audioAdvisoryText").textContent = json.vernacular_advisory.translated_text || "";
      if (json.vernacular_advisory.audio_data_url) {
        audioPlayer.src = json.vernacular_advisory.audio_data_url;
        audioPlayer.classList.remove("hidden");
      } else {
        audioPlayer.removeAttribute("src");
        audioPlayer.classList.add("hidden");
      }
      document.getElementById("vernacularAudioBox").classList.remove("hidden");
    }

    // Update Technical Audit Trace Drawer + Pipeline Millisecond Telemetry + Edge Privacy Proof
    if (state.pipelineTelemetry) {
      const pt = state.pipelineTelemetry;
      const elPre = document.getElementById("telPreflightMs");
      const elOcr = document.getElementById("telOcrMs");
      const elRules = document.getElementById("telRulesMs");
      const retention = document.getElementById("telRetention");
      if (elPre) elPre.textContent = `${pt.preflight_ms} ms`;
      if (elOcr) elOcr.textContent = `${pt.ocr_ms} ms`;
      if (elRules) elRules.textContent = `${pt.rules_ms} ms`;
      if (retention && Number.isFinite(pt.retention_seconds)) {
        retention.textContent = new Intl.NumberFormat(document.documentElement.lang, {style:"unit", unit:"minute"}).format(pt.retention_seconds / 60);
      }
    }
    renderEdgePrivacyProof(json.edge_redaction_stats);
    renderUnitEconomics(state.unitEconomics);
    document.getElementById("telemetryProvidersJson").textContent = JSON.stringify(
      { ...state.providers, pipeline_telemetry: state.pipelineTelemetry, unit_economics: state.unitEconomics, edge_redaction_stats: json.edge_redaction_stats ? { ...json.edge_redaction_stats, slots: undefined } : undefined },
      null,
      2
    );
    document.getElementById("telemetryLocalOcrJson").textContent = JSON.stringify(state.localOcr, null, 2);
    document.getElementById("telemetryIdJson").textContent = JSON.stringify(json.id_extraction || {}, null, 2);
    document.getElementById("telemetryIncomeJson").textContent = JSON.stringify(json.income_extraction || {}, null, 2);
    document.getElementById("telemetryHwJson").textContent = JSON.stringify(
      json.extracted_slots || json.handwritten_data || {},
      null,
      2
    );
    document.getElementById("telemetrySuppJson").textContent = JSON.stringify(
      json.supporting_doc_data || { status: "Covered in dynamic extracted_slots" },
      null,
      2
    );
    document.getElementById("telemetryChecksJson").textContent = JSON.stringify(
      state.auditResult.document_checks || [],
      null,
      2
    );

    finishAuditProgressStepper(true);
    document.getElementById("auditResultsSection").classList.remove("hidden");
    return true;
  } catch (err) {
    if (generation !== verificationGeneration) return;
    finishAuditProgressStepper(false);
    showAuditError(err.message);
    return false;
  } finally {
    const latestStrings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
    btn.disabled = false;
    btn.innerHTML = `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/></svg><span id="btnRunAuditText" data-i18n="btnRunAuditText">${latestStrings.btnRunAuditText}</span>`;
  }
}

function escapeAuditText(value) {
  return String(value ?? "").replace(/[&<>"']/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}

function auditImageUrl(value) {
  return /^data:image\/(?:png|jpeg|webp);base64,[A-Za-z0-9+/=]+$/.test(value) ? value : "";
}

function renderConsistencyMatrix(rows) {
  const card = document.getElementById("consistencyMatrixCard");
  if (!card) return;
  if (!Array.isArray(rows) || rows.length === 0) {
    card.innerHTML = "";
    card.classList.add("hidden");
    return;
  }

  const badgeClass = (st) => {
    if (st === "PASS") return "bg-emerald-100 text-emerald-800 border-emerald-300";
    if (st === "FAIL") return "bg-red-100 text-red-800 border-red-300";
    if (st === "WARN") return "bg-amber-100 text-amber-900 border-amber-300";
    return "bg-slate-100 text-slate-600 border-slate-300";
  };

  const rowsHtml = rows.map((r) => `
    <tr class="border-t border-slate-200 hover:bg-slate-50/70">
      <td class="py-2 px-3 font-bold text-slate-900 whitespace-nowrap">${escapeAuditText(r.criterion || "-")}</td>
      <td class="py-2 px-3 font-mono text-[11px] text-slate-700">${escapeAuditText(r.source_a || "-")}</td>
      <td class="py-2 px-3 font-mono text-[11px] text-slate-700">${escapeAuditText(r.source_b || "-")}</td>
      <td class="py-2 px-3">
        <span class="px-2 py-0.5 rounded border text-[10px] font-bold uppercase ${badgeClass(r.status)}">${escapeAuditText(r.status || "NA")}</span>
      </td>
      <td class="py-2 px-3 text-[11px] text-slate-600">${escapeAuditText(r.detail || "")}</td>
    </tr>
  `).join("");

  card.innerHTML = `
    <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
      <div>
        <h3 class="text-sm font-black text-[#1D0A69]">Cross-Document Statutory Consistency Matrix</h3>
        <p class="text-[11px] text-slate-500">100% deterministic verification across Aadhaar/ID, Income, 4×4 sharpness, portal KB cap, and DBT PFMS readiness.</p>
      </div>
      <span class="px-2 py-0.5 rounded bg-indigo-50 text-[#1D0A69] border border-indigo-200 text-[10px] font-bold uppercase">5-Point Parity Check</span>
    </div>
    <div class="overflow-x-auto rounded-lg border border-slate-200">
      <table class="w-full text-left border-collapse text-xs">
        <thead class="bg-slate-50 text-[10px] uppercase text-slate-500 font-bold">
          <tr>
            <th class="py-2 px-3">Criterion</th>
            <th class="py-2 px-3">Source A</th>
            <th class="py-2 px-3">Source B</th>
            <th class="py-2 px-3">Verdict</th>
            <th class="py-2 px-3">Verification Detail</th>
          </tr>
        </thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    </div>
  `;
  card.classList.remove("hidden");
}

function renderAuditScoreCard(audit) {
  const card = document.getElementById("scoreBannerCard");
  const isReady = audit.overall_status === "APPLICATION_READY";
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;

  if (isReady) {
    card.className = "rounded-xl p-6 shadow-md border-2 border-emerald-500 bg-emerald-50 text-emerald-950";
    card.innerHTML = `
      <div class="flex flex-col sm:flex-row items-center justify-between gap-4">
        <div>
          <span class="bg-emerald-700 text-white font-bold text-xs px-2.5 py-1 rounded">${strings.appReadyTitle}</span>
          <h3 class="text-xl font-black mt-2">${strings.readyToSubmitTitle}</h3>
          <p class="text-xs text-emerald-800 mt-1">${strings.readyDesc}</p>
        </div>
        <button onclick="switchStep(3)" class="px-6 py-3 bg-emerald-700 text-white font-bold text-sm rounded-xl hover:bg-emerald-800 shadow transition flex items-center space-x-2 flex-shrink-0">
          <span>${strings.btnProceedToFile}</span>
          <svg class="w-4 h-4 rtl-flip" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/></svg>
        </button>
      </div>
    `;
  } else {
    card.className = "rounded-xl p-6 shadow-md border-2 border-red-400 bg-red-50 text-red-950";
    const fails = (audit.document_checks || []).filter((c) => !c.passed);
    const renderRemediationCard = (rem) => {
      if (!rem) return "";
      const portalHtml = /^https:\/\//i.test(rem.portal_url || "")
        ? `<a href="${escapeAuditText(rem.portal_url)}" target="_blank" rel="noopener noreferrer" class="underline font-bold text-[#1D0A69]">${escapeAuditText(rem.portal_url)}</a>`
        : "";
      return `
        <div class="mt-2 bg-emerald-50 p-2.5 rounded border border-emerald-200 text-emerald-950 space-y-1">
          <div class="font-bold text-emerald-900">How to Fix This: ${escapeAuditText(rem.action_step || "")}</div>
          <div class="text-[11px] text-slate-700"><b>Where:</b> ${escapeAuditText(rem.where || "-")} ${portalHtml ? `(${portalHtml})` : ""}</div>
          <div class="text-[11px] text-slate-700 flex flex-wrap gap-x-4 gap-y-1">
            <span><b>Fee:</b> ${rem.fee_inr || "₹0"}</span>
            <span><b>Est. Time:</b> ${escapeAuditText(rem.est_days || "-")}</span>
            <span><b>Carry:</b> ${escapeAuditText(rem.what_to_carry || "-")}</span>
          </div>
        </div>
      `;
    };

    const failCards = fails.map((f) => {
      const msg = f.message_localized || f.message_en;
      const fix = f.fix_localized || f.fix_en;
      const lbl = f.label_localized || f.label || f.rule_id;
      const remHtml = f.remediation
        ? renderRemediationCard(f.remediation)
        : `<div class="mt-2 text-emerald-800 font-semibold bg-emerald-50 p-2 rounded border border-emerald-200"><b>${strings.lblHowToFix}</b> ${escapeAuditText(fix)}</div>`;
      const heatmapHtml = f.blur_heatmap_b64
        ? `
          <div class="mt-2 sm:mt-0 sm:w-52 flex-shrink-0 blur-heatmap-box bg-slate-50 p-2 rounded-lg border border-red-200 text-center">
            <img src="${auditImageUrl(f.blur_heatmap_b64)}" alt="4x4 regional blur and smudge heatmap" class="max-h-40 mx-auto rounded border border-red-400 object-contain">
            <div class="text-[10px] text-red-800 font-semibold mt-1 leading-tight">
              Red zones indicate unreadable blur or ink smudge detected before portal submission.
            </div>
          </div>
        `
        : "";
      return `
        <div class="bg-white p-3.5 rounded-lg border border-red-200 shadow-sm mt-3 text-xs">
          <div class="flex flex-col sm:flex-row sm:items-start gap-3">
            <div class="flex-1 min-w-0">
              <div class="flex items-center space-x-2 font-bold text-red-700">
                <span>${escapeAuditText(lbl)}: ${escapeAuditText(msg)}</span>
              </div>
              <div class="mt-1 text-slate-700">
                <b>${strings.lblExactObservation}</b> ${escapeAuditText(f.actual)} (${strings.lblThreshold} ${escapeAuditText(f.expected)})
              </div>
              ${remHtml}
            </div>
            ${heatmapHtml}
          </div>
        </div>
      `;
    }).join("");

    const targetEval = (audit.scheme_matches || []).find((m) => m.scheme_id === state.selectedSchemeId);
    const schemeRuleCards = (targetEval && !targetEval.currently_ready && (targetEval.failed_rules || []).length > 0)
      ? targetEval.failed_rules.map((r) => `
          <div class="bg-white p-3 rounded-lg border border-red-200 shadow-sm mt-2 text-xs text-red-800 font-semibold">
            Scheme Rule Failure (${escapeAuditText(targetEval.scheme_name)}): ${escapeAuditText(r)}
          </div>
        `).join("")
      : "";

    const extraSchemeRemCards = (fails.length === 0 && (audit.remediations || []).length > 0)
      ? audit.remediations.map((rem) => renderRemediationCard(rem)).join("")
      : "";

    const summaryNotice = (!failCards && !schemeRuleCards && audit.summary_message_en)
      ? `<div class="bg-white p-3.5 rounded-lg border border-red-200 shadow-sm mt-3 text-xs text-red-800 font-semibold">${escapeAuditText(audit.summary_message_en)}</div>`
      : "";

    card.innerHTML = `
      <div>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="bg-red-700 text-white font-bold text-xs px-2.5 py-1 rounded">${strings.rejectionRisksTitle}</span>
          <div class="flex flex-wrap items-center gap-2">
            <button type="button" id="copyHindiFixSlipBtn" onclick="copyHindiFixSlip()" class="px-2.5 py-1 rounded bg-[#1D0A69] text-white font-bold text-[11px] hover:bg-[#2A1187] transition shadow-sm">
              Copy Hindi Fix Slip (CSC)
            </button>
            <button type="button" id="printHindiFixSlipBtn" onclick="printHindiFixSlip()" class="px-2.5 py-1 rounded bg-white border border-slate-300 text-slate-800 font-bold text-[11px] hover:bg-slate-100 transition shadow-sm">
              Print Hindi Slip
            </button>
            <span id="hindiSlipCopiedBadge" class="hidden text-[11px] font-bold text-emerald-700">Copied!</span>
            <span class="font-bold text-base text-red-700">${strings.readinessScorePrefix} ${audit.readiness_score} / 100</span>
          </div>
        </div>
        <h3 class="text-lg font-black mt-2">${strings.actionRequiredTitle}</h3>
        <p class="text-xs text-red-800 mt-1">${strings.submittingNowWarning}</p>
        <div class="mt-4">${failCards}${schemeRuleCards}${extraSchemeRemCards}${summaryNotice}</div>
      </div>
    `;
  }
}

// Global Floating Sathi Toggle
function toggleSathiPopover(forceState) {
  const pop = document.getElementById("sathiPopover");
  const fab = document.getElementById("sathiFab");
  if (!pop || !fab) return;
  const open = typeof forceState === "boolean" ? forceState : pop.classList.contains("hidden");
  state.sathiOpen = open;
  if (open) {
    pop.classList.remove("hidden");
    fab.setAttribute("aria-expanded", "true");
    const inp = document.getElementById("chatInput");
    if (inp) setTimeout(() => inp.focus(), 50);
  } else {
    pop.classList.add("hidden");
    fab.setAttribute("aria-expanded", "false");
  }
}

function renderEdgePrivacyProof(edgeStats) {
  const sumEl = document.getElementById("edgeRedactionSummary");
  const gridEl = document.getElementById("aiInputProofGrid");
  if (!gridEl) return;
  if (!edgeStats || !(edgeStats.slots || []).length) {
    if (sumEl) sumEl.textContent = UI_STRINGS[state.targetLang].waiting;
    gridEl.innerHTML = "";
    return;
  }
  if (sumEl) {
    sumEl.textContent = `Boxes Masked: ${edgeStats.boxes_masked} • QR Masked: ${edgeStats.qr_masked ? "Yes" : "No"} • Edge Redaction: ${edgeStats.edge_redaction_ms} ms • Engine: ${edgeStats.engine}`;
  }
  gridEl.innerHTML = "";
  (edgeStats.slots || []).forEach((sl) => {
    const tile = document.createElement("div");
    tile.className = "ai-proof-tile bg-slate-950 p-1.5 rounded border border-slate-700 text-[10px]";
    const imgHtml = sl.ai_input_preview_b64
      ? `<img src="${auditImageUrl(sl.ai_input_preview_b64)}" alt="AI input ${escapeAuditText(sl.slot_id)}" class="w-full h-24 object-contain rounded bg-slate-900 mb-1">`
      : "";
    tile.innerHTML = `
      ${imgHtml}
      <div class="font-bold text-slate-200 truncate">${escapeAuditText(sl.slot_id)}</div>
      <div class="text-emerald-400">Boxes: ${escapeAuditText(sl.boxes_masked)} • QR: ${sl.qr_masked ? "Masked" : "N/A"}</div>
    `;
    gridEl.appendChild(tile);
  });
}

function renderPreflightProofGrid(slotMetrics) {
  const grid = document.getElementById("preflightProofGrid");
  if (!grid) return;
  const entries = Object.entries(slotMetrics || {});
  if (entries.length === 0) {
    grid.classList.add("hidden");
    grid.innerHTML = "";
    return;
  }
  grid.innerHTML = "";
  entries.forEach(([sid, sm]) => {
    const card = document.createElement("div");
    card.className = "bg-white p-2.5 rounded-lg border border-slate-200 flex items-center space-x-2.5 text-[11px]";
    const thumbHtml = sm.thumbnail_data_url
      ? `<img src="${auditImageUrl(sm.thumbnail_data_url)}" alt="${escapeAuditText(sid)} preflight" class="w-11 h-11 object-cover rounded border border-slate-300 flex-shrink-0">`
      : "";
    card.innerHTML = `
      ${thumbHtml}
      <div class="min-w-0 flex-1">
        <div class="font-bold text-slate-800 truncate">${escapeAuditText(sm.label || sid)}</div>
        <div class="text-slate-600">${escapeAuditText(sm.original_kb ?? sm.orig_size_kb)} KB (${escapeAuditText(sm.original_dims || "-")}) → <span class="font-bold text-emerald-700">${escapeAuditText(sm.processed_kb ?? sm.compressed_size_kb)} KB (${escapeAuditText(sm.processed_dims || "-")})</span></div>
        <div class="text-[10px] text-slate-500">Blur: ${sm.blur_score} • Deskew: ${sm.deskew_angle}°</div>
      </div>
    `;
    grid.appendChild(card);
  });
  grid.classList.remove("hidden");
}

const SATHI_THINKING_LABELS = {
  en: "Sathi is thinking...",
  hi: "साथी सोच रहा है...",
  ur: "ساتھی سوچ رہا ہے...",
  bho: "साथी सोचत बा...",
  awa: "साथी सोचत अहै...",
};

// 7. Sathi Floating Multi-Turn Assistant & Voice
async function sendChatMessage(presetQuery) {
  const generation = verificationGeneration;
  const input = document.getElementById("chatInput");
  const query = presetQuery || input.value.trim();
  if (!query) return;

  if (state.isRecording && state.recognition) { state.recognition.onresult=null; state.recognition.stop(); }
  const historySnapshot = [...state.messages];
  appendChatMessage("citizen", query);
  if (!presetQuery) input.value = "";

  const sendBtn = document.getElementById("sendChatBtn");
  const chipsContainer = document.getElementById("quickChipsContainer");
  const chipButtons = chipsContainer ? Array.from(chipsContainer.querySelectorAll("button")) : [];
  sendBtn.disabled = true;
  if (input) input.disabled = true;
  chipButtons.forEach((b) => { b.disabled = true; });
  sendBtn.textContent = "...";

  const chatMessages = document.getElementById("chatMessages");
  const existingThinking = document.getElementById("sathiThinkingBubble");
  if (existingThinking) existingThinking.remove();

  const thinkingText = SATHI_THINKING_LABELS[state.targetLang] || SATHI_THINKING_LABELS.en;
  const thinkingRow = document.createElement("div");
  thinkingRow.id = "sathiThinkingBubble";
  thinkingRow.setAttribute("role", "status");
  thinkingRow.setAttribute("aria-live", "polite");
  thinkingRow.className = "flex items-start space-x-2.5";
  thinkingRow.innerHTML = `
    <div class="w-7 h-7 rounded-full bg-indigo-900 text-white flex items-center justify-center font-bold text-[11px] flex-shrink-0">साथी</div>
    <div class="bg-slate-100 border border-slate-200 rounded-2xl rounded-tl-none p-2.5 text-xs text-slate-700 shadow-sm flex items-center space-x-2">
      <span class="flex items-center space-x-1" aria-hidden="true">
        <span class="sathi-thinking-dot"></span>
        <span class="sathi-thinking-dot"></span>
        <span class="sathi-thinking-dot"></span>
      </span>
      <span class="font-medium">${thinkingText}</span>
    </div>
  `;
  if (chatMessages) {
    chatMessages.appendChild(thinkingRow);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: query,
        conversation_history: historySnapshot.slice(-6),
        audit_id: state.auditId,
        audit_result: state.auditResult,
        household_data: state.familyData,
        scheme_id: state.selectedSchemeId,
        selected_scheme: getSelectedSchemeConfig(),
        target_lang: state.targetLang,
      }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const json = await res.json();
    if (generation !== verificationGeneration) return;
    if (json.chat_provider || json.tts_provider) {
      state.providers = {
        ...state.providers,
        chat_provider: json.chat_provider,
        tts_provider: json.tts_provider,
      };
      document.getElementById("telemetryProvidersJson").textContent = JSON.stringify(state.providers, null, 2);
    }
    const tb = document.getElementById("sathiThinkingBubble");
    if (tb) tb.remove();
    appendChatMessage("sathi", json.reply, json.audio_data_url);
  } catch (err) {
    if (generation !== verificationGeneration) return;
    const tb = document.getElementById("sathiThinkingBubble");
    if (tb) tb.remove();
    appendChatMessage("sathi", `${strings.chatErrorPrefix} ${err.message}`);
  } finally {
    const tb = document.getElementById("sathiThinkingBubble");
    if (tb) tb.remove();
    const latestStrings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
    sendBtn.disabled = false;
    if (input) input.disabled = false;
    chipButtons.forEach((b) => { b.disabled = false; });
    sendBtn.textContent = latestStrings.sendChatBtn;
  }
}

function appendChatMessage(role, text, audioUrl) {
  state.messages.push({ role, content: text });
  const container = document.getElementById("chatMessages");
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;

  const msgDiv = document.createElement("div");
  if (role === "citizen") {
    msgDiv.className = "flex items-start justify-end space-x-2";
    const bubble = document.createElement("div");
    bubble.className = "bg-[#1D0A69] text-white rounded-2xl rounded-tr-none p-3 text-xs sm:text-sm max-w-lg shadow-sm";
    bubble.textContent = text;
    msgDiv.appendChild(bubble);
  } else {
    msgDiv.className = "flex items-start space-x-2.5";
    const avatar = document.createElement("div");
    avatar.className = "w-7 h-7 rounded-full bg-indigo-900 text-white flex items-center justify-center font-bold text-[11px] flex-shrink-0";
    avatar.textContent = "साथी";

    const bubble = document.createElement("div");
    bubble.className = "bg-slate-100 border border-slate-200 rounded-2xl rounded-tl-none p-3 text-xs sm:text-sm text-slate-800 max-w-lg shadow-sm";
    const p = document.createElement("p");
    p.textContent = text;
    bubble.appendChild(p);

    if (audioUrl) {
      const btn = document.createElement("button");
      btn.className = "mt-2 px-2.5 py-1 bg-white border border-indigo-200 text-indigo-900 font-bold text-xs rounded hover:bg-indigo-50 shadow-sm inline-flex items-center space-x-1";
      btn.textContent = strings.listenLabel;
      btn.addEventListener("click", () => playInlineAudio(audioUrl));
      bubble.appendChild(btn);
    }

    msgDiv.appendChild(avatar);
    msgDiv.appendChild(bubble);
  }

  container.appendChild(msgDiv);
  container.scrollTop = container.scrollHeight;
}

function playInlineAudio(audioUrl) {
  stopGuidedSpeech();
  const p = document.getElementById("html5AudioPlayer");
  p.src = audioUrl;
  p.play();
}

function sendQuickChipKey(queryKey) {
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  const query = strings[queryKey] || UI_STRINGS.en[queryKey];
  if (query) sendChatMessage(query);
}

function toggleSpeechRecognition() {
  const micBtn = document.getElementById("micBtn");
  const listenBadge = document.getElementById("sathiListeningBadge");
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

  if (!SpeechRecognition) {
    if (micBtn) micBtn.classList.add("hidden");
    return;
  }

  if (state.isRecording && state.recognition) {
    try { state.recognition.stop(); } catch (_) {}
    state.isRecording = false;
    if (micBtn) micBtn.classList.remove("mic-recording");
    if (listenBadge) listenBadge.classList.add("hidden");
    return;
  }

  stopGuidedSpeech();
  const recognition = new SpeechRecognition();
  state.recognition = recognition;
  const input=document.getElementById("chatInput");
  const cleanup=()=>{ state.isRecording=false; state.recognition=null; micBtn.classList.remove("mic-recording"); };
  configureDictation(recognition,input,listenBadge,micBtn,cleanup,()=>{
    appendChatMessage("sathi",CIVIC_COPY.micError[CIVIC_LANGUAGES.indexOf(state.targetLang)]);
  });
  try { state.isRecording=true; recognition.start(); }
  catch (_) { cleanup(); listenBadge.hidden=true; }
}

async function uploadVoiceClip(e) {
  const generation = verificationGeneration;
  if (e.target.files.length === 0) return;
  const file = e.target.files[0];
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;

  const fd = new FormData();
  fd.append("audio", file);
  fd.append("target_lang", state.targetLang);

  try {
    const res = await fetch("/api/transcribe", { method: "POST", body: fd });
    const json = await res.json();
    if (generation !== verificationGeneration) return;
    if (json.success && json.transcription) {
      document.getElementById("chatInput").value = json.transcription;
      sendChatMessage(json.transcription);
    } else {
      appendChatMessage("sathi", strings.voiceTranscribeError);
    }
  } catch (err) {
    if (generation !== verificationGeneration) return;
    appendChatMessage("sathi", `${strings.chatErrorPrefix} ${err.message}`);
  }
}

// 8. Step 3: Portal-Ready Filing Kit, Copy-Paste Assist & Simulated e-District Receipt
async function copyFieldText(text, btnEl, valueEl) {
  if (!text) return;
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents(valueEl);
    selection.removeAllRanges();
    selection.addRange(range);
    btnEl.textContent = UI_STRINGS[state.targetLang].manualCopy;
    return;
  }
  if (btnEl) {
    btnEl.textContent = UI_STRINGS[state.targetLang].copied;
    btnEl.classList.add("bg-emerald-700", "text-white");
    setTimeout(() => {
      btnEl.textContent = UI_STRINGS[state.targetLang].copy;
      btnEl.classList.remove("bg-emerald-700", "text-white");
    }, 1200);
  }
}

function populateStep3Form() {
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  const summary = state.auditResult?.extracted_summary || {};
  const citizenName = summary.id_name || state.selectedMember || strings.directApplicantName;
  const cat = summary.user_category || (state.familyData ? state.familyData.caste_category : document.getElementById("directCategorySelect")?.value || "-");
  const district = state.familyData?.district || document.getElementById("telemetryIdJson")?.textContent && (() => {
    try {
      return JSON.parse(document.getElementById("telemetryIdJson").textContent).district;
    } catch { return ""; }
  })() || "";

  document.getElementById("formFullName").textContent = citizenName;
  document.getElementById("formSchemeName").textContent = strings[state.selectedSchemeId] || state.selectedSchemeName;
  document.getElementById("formIncome").textContent = summary.annual_income_inr != null
    ? `Rs. ${Number(summary.annual_income_inr).toLocaleString("en-IN")} ${strings.perYearSuffix}`
    : strings.incomeUnspecified;
  document.getElementById("formCategory").textContent = `${cat} • Uttar Pradesh`;
  document.getElementById("formFamilyId").textContent = state.familyId || "DIRECT_MODE";
  document.getElementById("formCsc").textContent = district ? `${strings.cscPrefix} ${district}` : strings.cscPrefix;

  if (state.auditId) {
    const zipHref = `/api/export/portal-pack/${encodeURIComponent(state.auditId)}`;
    const pdfHref = `/api/pdf/application?audit_id=${encodeURIComponent(state.auditId)}`;
    const kitZip = document.getElementById("kitDownloadPortalZip");
    const kitPdf = document.getElementById("kitDownloadAppPdf");
    [kitZip, kitPdf].forEach((el) => {
      if (el) {
        el.classList.remove("pointer-events-none", "opacity-50");
        el.removeAttribute("aria-disabled");
      }
    });
    if (kitZip) kitZip.href = zipHref;
    if (kitPdf) kitPdf.href = pdfHref;
  }

  const portalScheme = state.schemeMeta || getSelectedSchemeConfig();
  const filingLink = document.getElementById("manualFilingLink");
  filingLink.hidden = !state.auditId || !portalScheme?.scheme_id || state.auditResult?.overall_status !== "APPLICATION_READY";
  if (filingLink.hidden) filingLink.removeAttribute("href");
  else filingLink.href = filingFormUrl(portalScheme.scheme_id, state.auditId);
  renderPortalLinksInto(document.getElementById("step3PortalLinks"), portalScheme);

  const cpWrap = document.getElementById("copyPasteSectionsContainer");
  if (cpWrap) {
    cpWrap.innerHTML = "";
    const sections = state.copyPasteFields || [];
    if (sections.length === 0) {
      cpWrap.innerHTML = `<div class="text-xs text-slate-500">Run an audit with a selected scheme to populate exact portal-order fields.</div>`;
    } else {
      sections.forEach((sec) => {
        const block = document.createElement("div");
        block.className = "border border-slate-200 rounded-lg overflow-hidden";
        const hdr = document.createElement("div");
        hdr.className = "bg-slate-100 px-3.5 py-2 font-bold text-xs text-slate-800 border-b border-slate-200";
        hdr.textContent = sec.section;
        block.appendChild(hdr);

        const body = document.createElement("div");
        body.className = "divide-y divide-slate-100";
        (sec.fields || []).forEach((f) => {
          const row = document.createElement("div");
          row.className = "flex items-center justify-between gap-3 px-3.5 py-2 text-xs bg-white";
          const left = document.createElement("div");
          const label=document.createElement("span"), value=document.createElement("span");
          label.className="text-slate-500 font-semibold"; label.textContent=f.label+": ";
          value.className="font-mono font-bold text-slate-900 ml-1"; value.textContent=f.value || "—";
          left.append(label,value);
          const copyBtn = document.createElement("button");
          copyBtn.type = "button";
          copyBtn.className = "px-2.5 py-1 rounded border border-slate-300 bg-slate-50 hover:bg-slate-200 text-slate-700 font-semibold text-[11px] flex-shrink-0 transition";
          copyBtn.textContent = strings.copy;
          copyBtn.disabled = !f.value;
          copyBtn.addEventListener("click", () => copyFieldText(f.value, copyBtn, value));
          row.appendChild(left);
          row.appendChild(copyBtn);
          body.appendChild(row);
        });
        block.appendChild(body);
        cpWrap.appendChild(block);
      });
    }
  }
}

function showFiledReceipt(json) {
  document.getElementById("receiptTrackingNo").textContent = json.tracking_id;
  document.getElementById("receiptSpokenConfirm").textContent = json.confirmation_text || "";

  const appHref = `/api/pdf/application?audit_id=${encodeURIComponent(state.auditId)}&tracking_id=${encodeURIComponent(json.tracking_id)}`;
  const recHref = `/api/pdf/receipt?audit_id=${encodeURIComponent(state.auditId)}&tracking_id=${encodeURIComponent(json.tracking_id)}`;
  const zipHref = `/api/export/portal-pack/${encodeURIComponent(state.auditId)}`;
  const btnApp = document.getElementById("btnDownloadAppPdf");
  const btnRec = document.getElementById("btnDownloadReceiptPdf");
  const btnZip = document.getElementById("btnDownloadPortalZip");
  [btnApp, btnRec, btnZip].forEach((el) => {
    if (el) {
      el.classList.remove("pointer-events-none", "opacity-50");
      el.removeAttribute("aria-disabled");
    }
  });
  if (btnApp) btnApp.href = appHref;
  if (btnRec) btnRec.href = recHref;
  if (btnZip) btnZip.href = zipHref;

  document.getElementById("receiptResultCard").classList.remove("hidden");
}

async function fileApplicationOnEdistrict() {
  const generation = verificationGeneration;
  const strings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
  if (!state.auditId) {
    showAuditError(strings.missingDocsError);
    return;
  }

  const btn = document.getElementById("fileAppBtn");
  btn.disabled = true;
  btn.innerHTML = `<span>${strings.filingLabel}</span>`;

  try {
    const res = await fetch("/api/file", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        audit_id: state.auditId,
        scheme_name: state.selectedSchemeName,
        target_lang: state.targetLang,
      }),
    });
    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || "Application submission failed");
    }
    const json = await res.json();
    if (generation !== verificationGeneration) return;

    showFiledReceipt(json);

    if (json.audio_data_url) {
      playInlineAudio(json.audio_data_url);
    }
  } catch (err) {
    if (generation !== verificationGeneration) return;
    alert(`${err.message}`);
  } finally {
    const latestStrings = UI_STRINGS[state.targetLang] || UI_STRINGS.en;
    btn.disabled = false;
    btn.innerHTML = `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg><span id="btnFileAppText" data-i18n="btnFileAppText">${latestStrings.btnFileAppText}</span>`;
  }
}

// 9. Technical Drawer Slide-over
let drawerOpener = null;
function toggleDrawer(open) {
  const drawer = document.getElementById("techDrawer");
  if (open) {
    if (!drawer.contains(document.activeElement)) {
      drawerOpener = document.activeElement?.closest("button, a[href], [role='button']") || null;
    }
    drawerOpener?.setAttribute("aria-expanded", "true");
    drawer.inert = false;
    drawer.classList.remove("closed");
    drawer.classList.add("open");
    drawer.querySelector("button").focus();
  } else {
    const restoreFocus = drawer.contains(document.activeElement);
    drawerOpener?.setAttribute("aria-expanded", "false");
    drawer.inert = true;
    drawer.classList.remove("open");
    drawer.classList.add("closed");
    if (restoreFocus) drawerOpener?.focus();
    drawerOpener = null;
  }
}

// 10. 4-Stage Progress Stepper, Unit Economics, CSC Hindi Slip & What-If Simulator
let _auditStageTimer = null;

function _paintProgressStage(activeIdx, allDone = false, failed = false) {
  for (let i = 1; i <= 4; i++) {
    const el = document.getElementById(`progStage${i}`);
    if (!el) continue;
    if (allDone || i < activeIdx) {
      el.className = "px-2.5 py-2 rounded-lg border border-emerald-300 bg-emerald-50 text-emerald-800";
    } else if (i === activeIdx) {
      el.className = failed
        ? "px-2.5 py-2 rounded-lg border border-red-300 bg-red-50 text-red-800"
        : "px-2.5 py-2 rounded-lg border border-indigo-400 bg-indigo-50 text-[#1D0A69] animate-pulse";
    } else {
      el.className = "px-2.5 py-2 rounded-lg border border-slate-200 bg-slate-50 text-slate-400";
    }
  }
}

function startAuditProgressStepper() {
  if (_auditStageTimer) clearInterval(_auditStageTimer);
  const stepper = document.getElementById("auditProgressStepper");
  if (stepper) stepper.classList.remove("hidden");
  displayAuditProgress(document.getElementById("manualProgress"),document.getElementById("manualProgressLabel"),{stage:"queued"});
  _paintProgressStage(1, false, false);
}

function finishAuditProgressStepper(success) {
  if (_auditStageTimer) {
    clearInterval(_auditStageTimer);
    _auditStageTimer = null;
  }
  _paintProgressStage(4, Boolean(success), !success);
  const bar=document.getElementById("manualProgress");
  bar.max=1; bar.value=success ? 1 : 0;
  document.getElementById("manualProgressLabel").textContent="";
}

function renderUnitEconomics(ue) {
  const costEl = document.getElementById("unitEconCostInr");
  const c10kEl = document.getElementById("unitEcon10kInr");
  const tokEl = document.getElementById("unitEconTokens");
  const daysEl = document.getElementById("unitEconDaysSaved");
  const jsonEl = document.getElementById("telemetryUnitEconJson");
  if (!ue) return;
  const estTag = ue.tokens_estimated ? " (est)" : "";
  if (costEl) costEl.textContent = `₹${Number(ue.estimated_api_cost_inr || 0).toFixed(4)}`;
  if (c10kEl) c10kEl.textContent = `₹${Number(ue.cost_per_10k_citizens_inr || 0).toLocaleString("en-IN")}`;
  if (tokEl) tokEl.textContent = `${ue.total_tokens || 0}${estTag}`;
  if (daysEl) daysEl.textContent = `${ue.avg_tehsil_resubmission_days_saved || 21} days`;
  if (jsonEl) jsonEl.textContent = JSON.stringify(ue, null, 2);
}

function buildHindiFixSlipText(audit = state.auditResult || {}, member = state.selectedMember, schemeName = state.selectedSchemeName) {
  const summary = audit.extracted_summary || {};
  const applicant = summary.id_name || member || "नागरिक";
  const scheme = schemeName || "यूपी सरकारी योजना";
  const fails = (audit.document_checks || []).filter((c) => !c.passed);

  const lines = [
    "==========================================",
    "ई-साथी यूपी (e-Sathi UP) — CSC ऑपरेटर सुधार पर्ची",
    "==========================================",
    `आवेदक का नाम: ${applicant}`,
    `लक्षित योजना: ${scheme}`,
    `रेडीनेस स्कोर: ${audit.readiness_score ?? 0} / 100 (${audit.overall_status || "RISK"})`,
    "",
    "अस्वीकृति के कारण एवं सुधार के उपाय:",
  ];

  if (fails.length === 0) {
    lines.push("• योजना पात्रता नियम जांच पूर्ण नहीं हुई — कृपया पात्रता शर्तें देखें।");
  } else {
    fails.forEach((f, idx) => {
      const rem = f.remediation || {};
      const remedies = {
        BLURRY_IMAGE: "धुंधले हिस्से की साफ़ फोटो लें। रोशनी और फोकस जाँचकर पूरा पन्ना दोबारा अपलोड करें।",
        NAME_MISMATCH: "पहचान पत्र और संबंधित प्रमाणपत्र में नाम मिलाएँ। जारीकर्ता से वर्तनी ठीक कराएँ।",
        CERT_EXPIRED: "तहसील या जन सेवा केंद्र से नया आय प्रमाणपत्र प्राप्त कर अपलोड करें।",
        DOB_MISSING: "जन्मतिथि स्पष्ट दिखाने वाला पहचान पत्र अपलोड करें।",
        INCOME_MISSING: "वार्षिक आय स्पष्ट दिखाने वाला प्रमाणपत्र अपलोड करें।",
        STATE_MISMATCH: "निवास और प्रमाणपत्र जारी करने वाला राज्य जाँचें।",
        BANK_DETAILS_MISSING: "पासबुक के पहले पन्ने पर नाम, खाता विवरण और IFSC स्पष्ट दिखाएँ।",
        KHATAUNI_FIELDS_MISSING: "खातेदार का नाम और खाता या गाटा संख्या सहित खतौनी अपलोड करें।",
      };
      const msg = /[ऀ-ॿ]/u.test(f.message_localized || "") ? f.message_localized : (f.actual || f.label);
      const fix = /[ऀ-ॿ]/u.test(f.fix_localized || "") ? f.fix_localized : remedies[f.rule_id] || rem.action_step || f.fix_en || "";
      lines.push(`${idx + 1}. [${f.label || f.rule_id}] ${msg}`);
      if (fix) lines.push(`   सुधार: ${fix}`);
      if (rem.where) lines.push(`   कहाँ जाएं: ${rem.where} ${rem.portal_url ? `(${rem.portal_url})` : ""}`);
      if (rem.fee_inr || rem.what_to_carry) {
        lines.push(`   शुल्क: ${rem.fee_inr || "₹0"} | साथ ले जाएं: ${rem.what_to_carry || "मूल पहचान पत्र"}`);
      }
    });
  }
  lines.push("");
  lines.push("सुधार के बाद साफ़ दस्तावेज़ दोबारा अपलोड करें और जाँच का परिणाम देखें।");
  return lines.join("\n");
}

async function copyHindiFixSlip(text = buildHindiFixSlipText()) {
  try {
    await navigator.clipboard.writeText(text);
  } catch (_) {
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
  }
  const badge = document.getElementById("hindiSlipCopiedBadge");
  if (badge) {
    badge.classList.remove("hidden");
    setTimeout(() => badge.classList.add("hidden"), 2500);
  }
}

function printHindiFixSlip(text = buildHindiFixSlipText()) {
  const slipText = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const win = window.open("", "_blank", "width=620,height=720");
  if (!win) {
    copyHindiFixSlip(text);
    return;
  }
  win.document.write(`<!DOCTYPE html><html><head><meta charset="utf-8"><title>e-Sathi CSC Hindi Fix Slip</title><style>body{font-family:sans-serif;padding:24px;white-space:pre-wrap;line-height:1.5;font-size:14px;}</style></head><body>${slipText}</body></html>`);
  win.document.close();
  win.focus();
  win.print();
}

let _simDebounceTimer = null;
let simulatorVersion = 0;

function setupPolicySimulatorControls() {
  const inputs = [
    "simAgeSlider", "simIncomeSlider", "simCertAgeSlider", "simDisabilitySlider",
    "simCategorySelect", "simAreaSelect", "simGenderSelect", "simMaritalSelect",
    "simStudentCheck", "simKhatauniCheck", "simAccidentDays", "simToolkitMonths", "simTradeInput"
  ];
  inputs.forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("input", () => {
      simulatorVersion++;
      syncSimSliderLabels();
      if (_simDebounceTimer) clearTimeout(_simDebounceTimer);
      _simDebounceTimer = setTimeout(() => runPolicySimulator(), 80);
    });
    el.addEventListener("change", () => {
      syncSimSliderLabels();
      runPolicySimulator();
    });
  });
}

function syncSimSliderLabels() {
  const a = document.getElementById("simAgeSlider")?.value;
  const i = document.getElementById("simIncomeSlider")?.value;
  const c = document.getElementById("simCertAgeSlider")?.value;
  const d = document.getElementById("simDisabilitySlider")?.value;
  if (a != null) document.getElementById("simAgeVal").textContent = a;
  if (i != null) document.getElementById("simIncomeVal").textContent = Number(i).toLocaleString("en-IN");
  if (c != null) document.getElementById("simCertAgeVal").textContent = Number(c).toFixed(1);
  if (d != null) document.getElementById("simDisabilityVal").textContent = `${d}%`;
}

let simulatorOpener;

function handleSimulatorKey(event) {
  if (event.key === "Escape") {
    event.preventDefault();
    closePolicySimulatorModal();
    return;
  }
  if (event.key !== "Tab") return;
  const controls = event.currentTarget.querySelectorAll("button:enabled, input:enabled, select:enabled, summary, a[href]");
  const first = controls[0], last = controls[controls.length - 1];
  if ((event.shiftKey && document.activeElement === first) || (!event.shiftKey && document.activeElement === last)) {
    event.preventDefault();
    (event.shiftKey ? last : first).focus();
  }
}

function openPolicySimulatorModal() {
  const modal = document.getElementById("policySimulatorModal");
  if (!modal) return;
  simulatorOpener = document.activeElement;
  modal.classList.remove("hidden");
  modal.addEventListener("keydown", handleSimulatorKey);
  document.getElementById("closeSimulatorBtn").focus();
  syncSimSliderLabels();
  runPolicySimulator();
}

function closePolicySimulatorModal() {
  const modal = document.getElementById("policySimulatorModal");
  modal?.classList.add("hidden");
  modal?.removeEventListener("keydown", handleSimulatorKey);
  simulatorOpener?.focus();
}

function applySimPreset(key) {
  const setVal = (id, v) => { const el = document.getElementById(id); if (el) el.value = v; };
  const setChk = (id, v) => { const el = document.getElementById(id); if (el) el.checked = v; };
  if (key === "rural_oap_pass" || key === "rural_oap_fail") {
    setVal("simAgeSlider", 65);
    setVal("simIncomeSlider", key === "rural_oap_pass" ? 46080 : 46081);
    setVal("simAreaSelect", "Rural");
    setVal("simCertAgeSlider", 1.0);
    setVal("simDisabilitySlider", 0);
    setChk("simStudentCheck", false);
    setChk("simKhatauniCheck", false);
    setVal("simAccidentDays", "");
  } else if (key === "krishak_75" || key === "krishak_76") {
    setVal("simAgeSlider", 45);
    setVal("simIncomeSlider", 60000);
    setChk("simKhatauniCheck", true);
    setVal("simAccidentDays", key === "krishak_75" ? 75 : 76);
  } else if (key === "vssy_23mo") {
    setVal("simAgeSlider", 34);
    setVal("simTradeInput", "Tailor");
    setVal("simToolkitMonths", 23);
  }
  syncSimSliderLabels();
  runPolicySimulator();
}

async function runPolicySimulator() {
  clearTimeout(_simDebounceTimer);
  const version = ++simulatorVersion;
  const payload = {
    age: Number(document.getElementById("simAgeSlider")?.value || 20),
    annual_income_inr: Number(document.getElementById("simIncomeSlider")?.value || 42000),
    income_cert_age_years: Number(document.getElementById("simCertAgeSlider")?.value || 1.0),
    disability_pct: Number(document.getElementById("simDisabilitySlider")?.value || 0),
    caste_category: document.getElementById("simCategorySelect")?.value || "OBC",
    residence_area: document.getElementById("simAreaSelect")?.value || "Rural",
    gender: document.getElementById("simGenderSelect")?.value || "Male",
    marital_status: document.getElementById("simMaritalSelect")?.value || "Single",
    is_student: Boolean(document.getElementById("simStudentCheck")?.checked),
    has_land_record: Boolean(document.getElementById("simKhatauniCheck")?.checked),
    accident_days_ago: document.getElementById("simAccidentDays")?.value ? Number(document.getElementById("simAccidentDays").value) : null,
    months_since_last_toolkit: document.getElementById("simToolkitMonths")?.value ? Number(document.getElementById("simToolkitMonths").value) : null,
    trade: document.getElementById("simTradeInput")?.value || "",
  };

  try {
    const res = await fetch("/api/simulate-eligibility", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) return;
    const data = await res.json();
    if (version !== simulatorVersion) return;
    document.getElementById("simEligibleCount").textContent = data.eligible_count ?? 0;
    document.getElementById("simBenefitTotal").textContent = data.total_annual_benefit_formatted || "₹0";
    document.getElementById("simEvalMs").textContent = data.eval_ms ?? "0.5";
    const certBadge = document.getElementById("simCertStatusBadge");
    if (certBadge) {
      if (data.income_cert_valid) {
        certBadge.textContent = UI_STRINGS[state.targetLang].certValid;
        certBadge.className = "px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold text-[11px]";
      } else {
        certBadge.textContent = UI_STRINGS[state.targetLang].certExpired;
        certBadge.className = "px-2 py-0.5 rounded bg-red-100 text-red-800 font-bold text-[11px]";
      }
    }
    const grid = document.getElementById("simSchemesGrid");
    if (grid) {
      grid.innerHTML = (data.schemes || []).map((s) => `
        <div class="p-2.5 rounded-lg border ${s.eligible ? "bg-emerald-50 border-emerald-300 text-emerald-950" : "bg-slate-50 border-slate-200 text-slate-700"}">
          <div class="flex items-center justify-between gap-1 mb-1">
            <span class="font-bold text-[11px] truncate">${UI_STRINGS[state.targetLang][s.scheme_id] || s.scheme_name}</span>
            <span class="px-1.5 py-0.5 rounded text-[9px] font-bold uppercase flex-shrink-0 ${s.eligible ? "bg-emerald-700 text-white" : "bg-slate-300 text-slate-800"}">${s.eligible ? "ELIGIBLE" : "BLOCKED"}</span>
          </div>
          <div class="text-[10px] leading-snug">${s.reason || ""}</div>
        </div>
      `).join("");
    }
  } catch (_) {}
}

// =========================================================================
// First-Visit Welcome Modal & Citizen Onboarding Controls
// =========================================================================
function openWelcomeModal() {
  const modal = document.getElementById("welcomeModal");
  if (!modal) return;
  modal.classList.remove("hidden");
  highlightWelcomeLanguageBtn(state.targetLang || "en");
}

function closeWelcomeModal() {
  const modal = document.getElementById("welcomeModal");
  if (!modal) return;
  modal.classList.add("hidden");
  try { localStorage.setItem("esathi_onboarded", "1"); } catch (_) {}
}

function highlightWelcomeLanguageBtn(langCode) {
  document.querySelectorAll(".welcome-lang-btn").forEach((btn) => {
    const isSelected = btn.getAttribute("data-welcome-lang") === langCode;
    btn.classList.toggle("selected", isSelected);
    btn.setAttribute("aria-pressed", String(isSelected));
  });
}

function selectWelcomeLanguage(langCode) {
  const select = document.getElementById("langSelect");
  if (select) select.value = langCode;
  switchLanguage(langCode);
}

function chooseWelcomePath(pathMode) {
  closeWelcomeModal();
  if (pathMode === "direct") {
    startDirectMode();
  } else {
    navigateTo("step1");
    const famInput = document.getElementById("familyIdInput");
    if (famInput) {
      famInput.scrollIntoView({ behavior: "smooth", block: "center" });
      famInput.focus();
    }
  }
}

// =========================================================================
// Home Page Hero Schemes Carousel & Navigation Helpers
// =========================================================================
function startFromHome(mode) {
  if (mode === "direct") {
    startDirectMode();
  } else {
    const value = document.getElementById("heroSearchInput")?.value.trim().toUpperCase() || "";
    document.dispatchEvent(new CustomEvent("family-guidance", {detail: /^UP-FID-\d{4}-\d{6}$/.test(value) ? value : ""}));
  }
}

function startDirectSchemeFromCarousel(schemeId) {
  const select = document.getElementById("directSchemeSelect");
  if (select && schemeId) {
    select.value = schemeId;
  }
  const chosen = (state.schemesList || []).find((s) => s.scheme_id === schemeId);
  if (chosen) {
    state.selectedSchemeId = chosen.scheme_id;
    state.selectedSchemeName = chosen.scheme_name;
  }
  startDirectMode();
}

function setupSchemesCarousel() {
  const shell = document.getElementById("schemesCarousel");
  if (shell) {
    shell.addEventListener("mouseenter", () => { state.carouselPaused = true; });
    shell.addEventListener("mouseleave", () => { state.carouselPaused = false; });
  }
  if (state.carouselTimer) clearInterval(state.carouselTimer);
  state.carouselTimer = setInterval(() => {
    if (!state.carouselPaused && state.currentView === "home") {
      moveSchemesCarousel(1);
    }
  }, 5000);
  let lastDesktop = window.innerWidth >= 768;
  window.addEventListener("resize", () => {
    const isDesktop = window.innerWidth >= 768;
    if (isDesktop !== lastDesktop) {
      lastDesktop = isDesktop;
      renderSchemesCarousel();
    }
  });
}

function getCarouselPageCount() {
  const perSlide = window.innerWidth >= 768 ? 3 : 1;
  const total = (state.schemesList || []).length;
  return Math.max(1, Math.ceil(total / perSlide));
}

function getSchemeCategoryTheme(scheme) {
  const id = (scheme?.scheme_id || "").toLowerCase();
  const domain = (scheme?.domain || "").toLowerCase();
  const rawAmt = scheme?.annual_benefit_inr;
  const freq = scheme?.benefit_frequency || "annual";

  let shortBenefit = "Direct DBT";
  if (rawAmt) {
    const num = Number(rawAmt);
    if (num >= 100000) {
      shortBenefit = `₹${(num / 100000).toFixed(num % 100000 === 0 ? 0 : 1)} Lakh`;
    } else if (freq === "annual") {
      shortBenefit = `₹${num.toLocaleString("en-IN")}/yr`;
    } else if (freq === "milestone_total") {
      shortBenefit = `₹${num.toLocaleString("en-IN")} Total`;
    } else {
      shortBenefit = `₹${num.toLocaleString("en-IN")}`;
    }
  }

  let shortDept = "UP Welfare Dept";
  if (domain) {
    shortDept = scheme.domain;
  } else if (scheme?.department) {
    shortDept = scheme.department.replace(/,\s*Uttar Pradesh/i, "").trim();
  }

  if (id.includes("post_matric") || domain.includes("education")) {
    return {
      gradient: "from-[#0E1248] via-[#1E2585] to-[#2B339E]",
      shortBenefit,
      shortDept,
      svgArt: `<svg class="w-24 h-24 text-amber-300/90" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M12 14l9-5-9-5-9 5 9 5zm0 0v6m-4-3l4 2 4-2M5 12v5c0 1.5 3.1 3 7 3s7-1.5 7-3v-5"/></svg>`,
    };
  }
  if (id.includes("pension") || domain.includes("pension") || domain.includes("disability")) {
    return {
      gradient: "from-[#0F4C5C] via-[#136F63] to-[#047857]",
      shortBenefit,
      shortDept,
      svgArt: `<svg class="w-24 h-24 text-emerald-200/90" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/></svg>`,
    };
  }
  if (id.includes("kanya") || id.includes("vivah") || domain.includes("girl") || domain.includes("marriage")) {
    return {
      gradient: "from-[#831843] via-[#BE185D] to-[#D92332]",
      shortBenefit,
      shortDept,
      svgArt: `<svg class="w-24 h-24 text-pink-200/90" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z"/></svg>`,
    };
  }
  if (id.includes("kisan") || id.includes("krishak") || domain.includes("agri") || domain.includes("farmer")) {
    return {
      gradient: "from-[#78350F] via-[#B45309] to-[#D97706]",
      shortBenefit,
      shortDept,
      svgArt: `<svg class="w-24 h-24 text-amber-200/90" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M3 21h18M5 21V7l8-4v18m6 0V11l-6-3M9 9h1m-1 4h1m-1 4h1"/></svg>`,
    };
  }
  return {
    gradient: "from-[#1E3A8A] via-[#0369A1] to-[#0284C7]",
    shortBenefit,
    shortDept,
    svgArt: `<svg class="w-24 h-24 text-sky-200/90" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/></svg>`,
  };
}

const schemePhotos=["up_post_matric_obc","up_post_matric_sc_st","up_kanya_sumangala","up_old_age_pension","up_widow_pension","up_divyang_pension","up_samuhik_vivah","up_pm_kisan_agristack","up_krishak_durghatna","up_cm_yuva","up_vishwakarma_2"];
function schemePhotoPosition(schemeId) {
  const tile = schemePhotos.indexOf(schemeId);
  return tile < 0 ? "" : `${tile % 3 * 50}% ${Math.floor(tile / 3) * 100 / 3}%`;
}
function renderSchemesCarousel() {
  const track = document.getElementById("schemesCarouselTrack");
  const dotsEl = document.getElementById("schemesCarouselDots");
  if (!track || !dotsEl || !Array.isArray(state.schemesList) || state.schemesList.length === 0) return;

  const perSlide = window.innerWidth >= 768 ? 3 : 1;
  const slides = [];
  for (let i = 0; i < state.schemesList.length; i += perSlide) {
    const chunk = state.schemesList.slice(i, i + perSlide);
    const cardsHtml = chunk.map((s) => {
      const theme = getSchemeCategoryTheme(s);
      const photo = schemePhotoPosition(s.scheme_id);
      const summary = s.description || s.benefit_summary || "Pre-audit documents and eligibility rules before portal submission.";
      return `
        <div onclick="openSchemeDetailModal('${s.scheme_id}')" role="button" tabindex="0" class="scheme-carousel-card cursor-pointer overflow-hidden shadow-sm flex flex-col justify-between">
          <div class="relative h-[135px] bg-gradient-to-br ${theme.gradient} p-4 text-white flex flex-col justify-between overflow-hidden">
            ${photo ? `<div aria-hidden="true" class="scheme-photo" style="background-position:${photo}"></div>` : ""}
            <div class="relative z-10 flex items-center justify-between gap-2">
              <span class="px-3 py-1 rounded-full bg-amber-400 text-slate-950 text-xs font-black shadow-sm whitespace-nowrap">${theme.shortBenefit}</span>
            </div>
            <div class="relative z-10 text-[12px] font-bold uppercase tracking-wider text-white/90 truncate">${theme.shortDept}</div>
          </div>
          <div class="p-5 flex-1 flex flex-col justify-between space-y-3">
            <div>
              <h4 class="text-[18px] font-bold text-slate-900 leading-snug line-clamp-2">${s.scheme_name}</h4>
              <p class="text-[14.5px] text-slate-600 mt-1.5 line-clamp-2 leading-relaxed">${summary}</p>
            </div>
            <button type="button" onclick="event.stopPropagation(); openSchemeDetailModal('${s.scheme_id}')" class="self-start text-sm font-extrabold text-[#D92332] hover:underline flex items-center space-x-1.5 pt-1">
              <span>Read More</span>
              <span class="rtl-flip">→</span>
            </button>
          </div>
        </div>
      `;
    }).join("");

    slides.push(`
      <div class="w-full flex-shrink-0 grid grid-cols-1 md:grid-cols-3 gap-4">
        ${cardsHtml}
      </div>
    `);
  }

  track.innerHTML = slides.join("");
  const pageCount = slides.length;
  if (state.carouselIdx >= pageCount) state.carouselIdx = 0;

  dotsEl.innerHTML = slides.map((_, idx) => `
    <button type="button" onclick="goToSchemesSlide(${idx})" class="carousel-dot ${idx === state.carouselIdx ? "active" : ""}" aria-label="Go to scheme slide ${idx + 1}"></button>
  `).join("");

  updateSchemesCarouselPosition();
}

function updateSchemesCarouselPosition() {
  const track = document.getElementById("schemesCarouselTrack");
  const dotsEl = document.getElementById("schemesCarouselDots");
  const count = getCarouselPageCount();
  state.carouselIdx = ((state.carouselIdx % count) + count) % count;

  if (track) {
    const isRtl = document.documentElement.getAttribute("dir") === "rtl";
    const offset = isRtl ? state.carouselIdx * 100 : -(state.carouselIdx * 100);
    track.style.transform = `translateX(${offset}%)`;
  }
  if (dotsEl) {
    dotsEl.querySelectorAll(".carousel-dot").forEach((dot, idx) => {
      dot.classList.toggle("active", idx === state.carouselIdx);
    });
  }
}

function moveSchemesCarousel(delta) {
  const count = getCarouselPageCount();
  if (!count) return;
  state.carouselIdx = (state.carouselIdx + delta + count) % count;
  updateSchemesCarouselPosition();
}

function goToSchemesSlide(idx) {
  state.carouselIdx = idx;
  updateSchemesCarouselPosition();
}

// =========================================================================
// Smart Hero Search, Trending Chips & Platform Showcase
// =========================================================================
function handleHeroSearch(e) {
  if (e) e.preventDefault();
  const q = (document.getElementById("heroSearchInput")?.value || "").trim();
  const cat = document.getElementById("heroCategorySelect")?.value || "all";
  routeSmartSearch(q, cat, "heroSearchStatus");
}

function handleBandSearch(e) {
  if (e) e.preventDefault();
  const q = (document.getElementById("bandSchemeSearchInput")?.value || "").trim();
  routeSmartSearch(q, "all", "bandSearchStatus");
}

function routeSmartSearch(query, category, statusId = "heroSearchStatus") {
  const q = (query || "").trim();
  const lower = q.toLowerCase();
  const status = document.getElementById(statusId);
  status.textContent = "";

  if (/^UP-FID-\d{4}-\d{6}$/i.test(q)) {
    document.dispatchEvent(new CustomEvent("family-guidance",{detail:q.toUpperCase()}));
    return;
  }
  if (/^up-?fid\b/i.test(q) || /^\d{6,}$/.test(q)) {
    navigateTo("step1");
    const inp = document.getElementById("familyIdInput");
    if (inp) {
      inp.value = q;
      loadDemoFamily(q);
    }
    return;
  }

  const categoryDefaults = {
    scholarships: "up_post_matric_obc",
    pensions: "up_widow_pension",
    women: "up_kanya_sumangala",
    farmers: "up_pm_kisan_agristack",
    youth: "up_cm_yuva",
  };

  if (q) {
    const match = (state.schemesList || []).find(s => {
      const labels = [s.scheme_name, s.scheme_name_hi, s.scheme_id, s.department,
        UI_STRINGS[state.targetLang]?.[s.scheme_id]].join(" ").toLowerCase();
      return lower.split(/\s+/).every(term => labels.includes(term));
    });
    if (match) {
      startDirectSchemeFromCarousel(match.scheme_id);
      return;
    }
    status.textContent = UI_STRINGS[state.targetLang].noSchemeFound;
    return;
  }

  if (category && categoryDefaults[category]) {
    startDirectSchemeFromCarousel(categoryDefaults[category]);
    return;
  }

  startFromHome("family");
}

function launchHeroChip(type, value) {
  if (type === "family") {
    document.dispatchEvent(new CustomEvent("family-guidance",{detail:value}));
  } else {
    startDirectSchemeFromCarousel(value);
  }
}

const PLATFORM_SHOWCASE_SLIDES = [
  {
    tag: "DPDP Edge Security",
    title: "Pre-OCR Edge PII Redaction",
    desc: "12-digit Aadhaar and sensitive numeric IDs are masked in local memory before Vision OCR ever receives an image.",
    visual: `<svg class="w-full max-w-[260px] h-24" viewBox="0 0 260 96" fill="none" aria-hidden="true"><rect x="8" y="8" width="244" height="80" rx="10" fill="#0F172A" stroke="#38BDF8" stroke-width="1.5"/><circle cx="42" cy="48" r="18" fill="#1E293B" stroke="#94A3B8" stroke-width="1.5"/><rect x="74" y="24" width="90" height="8" rx="4" fill="#CBD5E1"/><rect x="74" y="40" width="64" height="7" rx="3.5" fill="#64748B"/><rect x="74" y="58" width="146" height="16" rx="4" fill="#020617" stroke="#F59E0B" stroke-width="1.5"/><text x="84" y="70" fill="#FBBF24" font-size="10" font-family="monospace" font-weight="bold">XXXX XXXX 4821 [MASKED]</text></svg>`,
  },
  {
    tag: "OpenCV 4×4 Gate",
    title: "4×4 Regional Blur & Smudge Guard",
    desc: "Crops outer margins and scores interior tiles so partial document smears are caught immediately with exact fix advice.",
    visual: `<svg class="w-full max-w-[260px] h-24" viewBox="0 0 260 96" fill="none" aria-hidden="true"><rect x="30" y="8" width="200" height="80" rx="8" fill="#0F172A" stroke="#475569" stroke-width="1.5"/><g stroke="#334155" stroke-width="1"><rect x="50" y="16" width="38" height="16" fill="#065F46"/><rect x="90" y="16" width="38" height="16" fill="#065F46"/><rect x="130" y="16" width="38" height="16" fill="#991B1B"/><rect x="170" y="16" width="38" height="16" fill="#065F46"/><rect x="50" y="34" width="38" height="16" fill="#065F46"/><rect x="90" y="34" width="38" height="16" fill="#991B1B"/><rect x="130" y="34" width="38" height="16" fill="#991B1B"/><rect x="170" y="34" width="38" height="16" fill="#065F46"/><rect x="50" y="52" width="38" height="16" fill="#065F46"/><rect x="90" y="52" width="38" height="16" fill="#065F46"/><rect x="130" y="52" width="38" height="16" fill="#065F46"/><rect x="170" y="52" width="38" height="16" fill="#065F46"/></g><text x="130" y="81" text-anchor="middle" fill="#FCA5A5" font-size="9" font-family="monospace" font-weight="bold">SMEAR DETECTED: 3/12 TILES BLURRY</text></svg>`,
  },
  {
    tag: "HarfBuzz ReportLab",
    title: "Official HarfBuzz PDF Overwrite",
    desc: "Generates Devanagari & Urdu-safe pre-filled government PDFs plus KB-capped portal-ready ZIP packs in memory.",
    visual: `<svg class="w-full max-w-[260px] h-24" viewBox="0 0 260 96" fill="none" aria-hidden="true"><rect x="44" y="8" width="76" height="80" rx="6" fill="#FFFFFF"/><rect x="52" y="16" width="60" height="8" rx="2" fill="#1D0A69"/><rect x="52" y="30" width="48" height="5" rx="2" fill="#94A3B8"/><rect x="52" y="40" width="56" height="5" rx="2" fill="#CBD5E1"/><rect x="52" y="54" width="32" height="14" rx="3" fill="#DCFCE7"/><path d="M136 48H166M160 42L168 48L160 54" stroke="#38BDF8" stroke-width="2.5" stroke-linecap="round"/><rect x="180" y="18" width="44" height="60" rx="8" fill="#D92332"/><text x="202" y="46" text-anchor="middle" fill="#FFFFFF" font-size="11" font-weight="bold">ZIP</text><text x="202" y="60" text-anchor="middle" fill="#FEF08A" font-size="8" font-weight="bold">&le;100KB</text></svg>`,
  },
  {
    tag: "Vernacular Voice AI",
    title: "Hindi & Regional Voice-In Sathi",
    desc: "Speaks rejection fixes and scheme guidance in Hindi, Urdu, Bhojpuri, Awadhi, and English with zero dead ends.",
    visual: `<svg class="w-full max-w-[260px] h-24" viewBox="0 0 260 96" fill="none" aria-hidden="true"><circle cx="48" cy="48" r="24" fill="#10B981" fill-opacity="0.2" stroke="#34D399" stroke-width="2"/><path d="M48 36V52M40 44A8 8 0 0056 44M48 56V62" stroke="#34D399" stroke-width="2.2" stroke-linecap="round"/><g stroke="#38BDF8" stroke-width="3" stroke-linecap="round"><line x1="94" y1="42" x2="94" y2="54"/><line x1="106" y1="30" x2="106" y2="66"/><line x1="118" y1="22" x2="118" y2="74"/><line x1="130" y1="34" x2="130" y2="62"/><line x1="142" y1="26" x2="142" y2="70"/><line x1="154" y1="38" x2="154" y2="58"/><line x1="166" y1="44" x2="166" y2="52"/></g><rect x="182" y="30" width="68" height="36" rx="8" fill="#1E293B" stroke="#34D399" stroke-width="1.5"/><text x="216" y="46" text-anchor="middle" fill="#F1F5F9" font-size="9" font-weight="bold">हिन्दी • اردو</text><text x="216" y="58" text-anchor="middle" fill="#34D399" font-size="8">5 Languages</text></svg>`,
  },
];
let showcaseIdx = 0;

function renderPlatformShowcase() {
  const tagEl = document.getElementById("showcaseTag");
  const visualEl = document.getElementById("showcaseVisual");
  const titleEl = document.getElementById("showcaseTitle");
  const descEl = document.getElementById("showcaseDesc");
  const dotsEl = document.getElementById("showcaseDots");
  if (!tagEl || !titleEl || !descEl || !dotsEl) return;

  const slide = PLATFORM_SHOWCASE_SLIDES[showcaseIdx] || PLATFORM_SHOWCASE_SLIDES[0];
  tagEl.textContent = slide.tag;
  if (visualEl) visualEl.innerHTML = slide.visual || "";
  titleEl.textContent = slide.title;
  descEl.textContent = slide.desc;
  dotsEl.innerHTML = PLATFORM_SHOWCASE_SLIDES.map((_, idx) => `
    <button type="button" onclick="goToPlatformShowcase(${idx})" class="carousel-dot ${idx === showcaseIdx ? "active" : ""}" aria-label="Showcase slide ${idx + 1}"></button>
  `).join("");
}

function movePlatformShowcase(delta) {
  const total = PLATFORM_SHOWCASE_SLIDES.length;
  showcaseIdx = (showcaseIdx + delta + total) % total;
  renderPlatformShowcase();
}

function goToPlatformShowcase(idx) {
  showcaseIdx = idx;
  renderPlatformShowcase();
}

// =========================================================================
// Big Scheme Detail Tile Modal ("Read More" -> Full Showcase)
// =========================================================================
function openSchemeDetailModal(schemeId) {
  const modal = document.getElementById("schemeDetailModal");
  if (!modal) return;
  const scheme = (state.schemesList || []).find((s) => s.scheme_id === schemeId) || state.schemesList?.[0];
  if (!scheme) {
    startDirectSchemeFromCarousel(schemeId);
    return;
  }

  const theme = getSchemeCategoryTheme(scheme);
  const banner = document.getElementById("schemeDetailBanner");
  if (banner) {
    banner.className = `relative min-h-[225px] bg-gradient-to-br ${theme.gradient} text-white p-6 sm:p-8 flex flex-col justify-between overflow-hidden`;
  }
  const artEl = document.getElementById("schemeDetailBannerArt");
  if (artEl) {
    const position = schemePhotoPosition(scheme.scheme_id);
    artEl.hidden = !position;
    artEl.style.backgroundPosition = position;
  }

  const deptEl = document.getElementById("schemeDetailDept");
  if (deptEl) deptEl.textContent = scheme.department || theme.shortDept;
  const badgeEl = document.getElementById("schemeDetailBenefitBadge");
  if (badgeEl) badgeEl.textContent = theme.shortBenefit;

  const titleEl = document.getElementById("schemeDetailTitle");
  if (titleEl) titleEl.textContent = scheme.scheme_name || "UP Welfare Scheme";
  const hiEl = document.getElementById("schemeDetailTitleHi");
  if (hiEl) hiEl.textContent = scheme.scheme_name_hi || "";

  const sumEl = document.getElementById("schemeDetailSummary");
  if (sumEl) sumEl.textContent = scheme.benefit_summary || scheme.description || "Verified UP welfare scheme.";

  const tlEl = document.getElementById("schemeDetailTimeline");
  if (tlEl) {
    tlEl.textContent = scheme.disbursement_timeline || "DBT / benefit credited directly to Aadhaar-seeded bank account after verification.";
  }

  const linksEl = document.getElementById("schemeDetailPortalLinks");
  if (linksEl) {
    const links = [];
    if (scheme.official_portal_url) {
      links.push(`<a href="${scheme.official_portal_url}" target="_blank" rel="noopener noreferrer" class="text-[#1D0A69] underline hover:text-[#D92332]">Official Portal ↗</a>`);
    }
    if (scheme.status_tracking_url && /^https?:\/\//i.test(scheme.status_tracking_url)) {
      links.push(`<a href="${scheme.status_tracking_url}" target="_blank" rel="noopener noreferrer" class="text-emerald-700 underline hover:text-[#D92332]">Track Application Status ↗</a>`);
    } else if (scheme.status_tracking_url) {
      links.push(`<span class="text-slate-600">Status Tracking: ${scheme.status_tracking_url}</span>`);
    }
    linksEl.innerHTML = links.join("");
  }

  // Eligibility Rules at a Glance
  const rulesGrid = document.getElementById("schemeDetailRulesGrid");
  if (rulesGrid) {
    const rules = [];
    rules.push({ k: "Residency", v: scheme.required_state || "Uttar Pradesh" });
    if (Array.isArray(scheme.allowed_categories) && scheme.allowed_categories.length > 0) {
      rules.push({ k: "Categories", v: scheme.allowed_categories.join(", ") });
    }
    if (scheme.max_annual_income_inr) {
      rules.push({ k: "Max Annual Income", v: `₹${Number(scheme.max_annual_income_inr).toLocaleString("en-IN")}` });
    } else if (scheme.eligibility_rules?.max_annual_income_rural_inr) {
      rules.push({
        k: "Income Cap (Rural / Urban)",
        v: `₹${Number(scheme.eligibility_rules.max_annual_income_rural_inr).toLocaleString("en-IN")} / ₹${Number(scheme.eligibility_rules.max_annual_income_urban_inr || 56460).toLocaleString("en-IN")}`,
      });
    }
    if (scheme.min_age != null || scheme.max_age != null) {
      const ageTxt = scheme.max_age != null ? `${scheme.min_age || 0} – ${scheme.max_age} yrs` : `${scheme.min_age}+ yrs`;
      rules.push({ k: "Age Requirement", v: ageTxt });
    }
    if (scheme.target_gender) {
      rules.push({ k: "Target Gender", v: scheme.target_gender });
    }
    if (scheme.income_cert_max_age_days) {
      const yrs = (Number(scheme.income_cert_max_age_days) / 365).toFixed(0);
      rules.push({ k: "Certificate Validity", v: `<= ${yrs} Years from issue` });
    }
    rulesGrid.innerHTML = rules.map((r) => `
      <div class="bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 flex items-center justify-between gap-2">
        <span class="text-xs font-bold uppercase text-slate-500">${r.k}</span>
        <span class="font-extrabold text-slate-900 text-end">${r.v}</span>
      </div>
    `).join("");
  }

  // Required Documents Checklist
  const docsGrid = document.getElementById("schemeDetailDocsGrid");
  if (docsGrid) {
    const slots = scheme.document_slots || [];
    docsGrid.innerHTML = slots.map((sl) => `
      <div class="bg-white border border-slate-200 rounded-xl px-4 py-3 flex items-start justify-between gap-2 shadow-sm">
        <div>
          <div class="font-bold text-slate-900">${sl.label_en || sl.slot_id}</div>
          ${sl.label_hi ? `<div class="text-xs text-slate-500 mt-0.5">${sl.label_hi}</div>` : ""}
        </div>
        <div class="flex flex-col items-end gap-1 flex-shrink-0">
          <span class="px-2 py-0.5 rounded-full text-[10px] font-extrabold uppercase ${sl.required ? "bg-rose-100 text-rose-800" : "bg-slate-100 text-slate-700"}">${sl.required ? "Required" : "Optional"}</span>
          <span class="text-[10px] font-mono text-slate-500">${(sl.portal_format || "PDF").toUpperCase()} &le; ${sl.max_kb || 200} KB</span>
        </div>
      </div>
    `).join("");
  }

  const checkBtn = document.getElementById("schemeDetailCheckEligBtn");
  if (checkBtn) {
    checkBtn.onclick = () => {
      closeSchemeDetailModal();
      startDirectSchemeFromCarousel(scheme.scheme_id);
    };
  }
  const famBtn = document.getElementById("schemeDetailFamilyBtn");
  if (famBtn) {
    famBtn.onclick = () => {
      closeSchemeDetailModal();
      startFromHome("family");
    };
  }
  const sathiBtn = document.getElementById("schemeDetailAskSathiBtn");
  if (sathiBtn) {
    sathiBtn.onclick = () => {
      closeSchemeDetailModal();
      if (typeof toggleSathiPopover === "function") toggleSathiPopover(true);
      const chatInp = document.getElementById("chatInput");
      if (chatInp) {
        chatInp.value = `Explain eligibility and required documents for ${scheme.scheme_name}`;
        chatInp.focus();
      }
    };
  }

  modal.classList.remove("hidden");
}

function closeSchemeDetailModal() {
  const modal = document.getElementById("schemeDetailModal");
  if (modal) modal.classList.add("hidden");
}
