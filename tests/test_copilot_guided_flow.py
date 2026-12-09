import json
import os
from datetime import date
from io import BytesIO
from unittest.mock import Mock
from zipfile import ZipFile

from fastapi.testclient import TestClient
import fitz
import pytest

import server
from src import audit_store, guided_copilot as guided, pdf_generator
from src.rule_engine import load_schemes_config

PREVIEW = "/api/copilot/digilocker-preview"
PACK = "/api/copilot/fast-track-pack"
PENSION = "up_old_age_pension"
DIGITAL = ["id_card", "income_cert", "bank_passbook"]


def citizen(house="410285", member=1):
    return {"family_id": f"UP-FID-2026-{house}", "member_id": f"UP-M-{house}-{member}", "consent_granted": True}


@pytest.fixture
def client(monkeypatch):
    class DemoDate(date):
        @classmethod
        def today(cls):
            return cls(2026, 12, 8)

    monkeypatch.setattr(guided, "date", DemoDate)
    return TestClient(server.app, base_url="https://testserver")


def preview(client, who, scopes):
    response = client.post(PREVIEW, json=dict(who, consented_docs=scopes))
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize("flag", [False, None, 1, "true", "false", "absent"])
def test_requires_explicit_boolean_consent(client, flag):
    who = citizen()
    if flag == "absent":
        del who["consent_granted"]
    else:
        who["consent_granted"] = flag
    assert client.post(PREVIEW, json=dict(who, consented_docs=DIGITAL)).status_code == 400
    assert client.post(PACK, json=dict(who, scheme_id=PENSION)).status_code == 400


def test_lucknow_scholarship_slots_and_blocked_senior(client):
    who = citizen("881942", 2)
    data = preview(client, who, ["identity_ekyc", "edistrict_income_cert", "caste_cert", "bank_passbook"])
    layer = data["family_id_layer"]
    assert "not legal proof of income or caste" in layer["proof_limitation"]
    assert layer["address"]["residence_area"] == "Urban"
    assert len(layer["roster"]) == 4
    assert layer["roster"][1]["masked_id_status"] == "[Aadhaar Redacted]"
    assert layer["family_passbook"]["benefit_history"][0]["member_id"] == who["member_id"]
    assert "annual_income_inr" not in layer and "caste_category" not in layer
    assert data["digilocker_layer"]["unavailable_docs"] == ["bank_passbook"]
    assert not data["track_a_fast_track"]
    scholarship = next(r for r in data["track_b_needs_upload"] if r["scheme_id"] == "up_post_matric_obc")
    assert set(scholarship["missing_slots"]) == {"prev_marksheet", "fee_bonafide", "bank_passbook"}
    shanti = citizen("881942", 4)
    data = preview(client, shanti, DIGITAL)
    blocked = next(r for r in data["blocked_statutory"] if r["scheme_id"] == PENSION)
    assert "185,000 > Rs. 56,460 Urban cap" in blocked["reason"]
    assert client.post(PACK, json=dict(shanti, scheme_id=PENSION)).status_code == 409


def test_jaunpur_statutory_reasons_and_absent_income(client):
    data = preview(client, citizen("307925", 3), DIGITAL)
    assert data["track_a_fast_track"] == data["track_b_needs_upload"] == []
    assert "35% < 40%" in next(r["reason"] for r in data["blocked_statutory"] if r["scheme_id"] == "up_divyang_pension")
    data = preview(client, citizen("307925", 4), ["id_card", "income_cert", "caste_cert"])
    assert data["digilocker_layer"]["unavailable_docs"] == ["income_cert"]
    assert "income_cert" in data["track_b_needs_upload"][0]["missing_slots"]
    assert any("17 < 18" in r["reason"] for r in data["blocked_statutory"])


def test_expired_certificate_requests_renewal(client):
    data = preview(client, citizen(member=2), DIGITAL)
    widow = next(r for r in data["track_b_needs_upload"] if r["scheme_id"] == "up_widow_pension")
    assert set(widow["missing_slots"]) == {"income_cert", "death_cert", "bank_passbook"}
    assert next(s["action"] for s in widow["missing_details"] if s["slot_id"] == "income_cert") == "renew_and_upload"


def test_grant_belongs_to_caller_member_scope_and_lifetime(client, monkeypatch):
    who = citizen()
    body = dict(who, scheme_id=PENSION)
    preview(client, who, DIGITAL)
    assert TestClient(server.app).post(PACK, json=body).status_code == 403
    assert client.post(PACK, json=dict(citizen(member=2), scheme_id=PENSION)).status_code == 403
    assert client.post(PREVIEW, json=dict(who, member_id="UP-M-881942-2", consented_docs=DIGITAL)).status_code == 404
    narrow = preview(client, who, ["id_card", "income_cert"])
    assert narrow["track_b_needs_upload"][0]["missing_slots"] == ["bank_passbook"]
    assert "bank_passbook" not in narrow["digilocker_layer"]["records"]
    assert client.post(PACK, json=body).status_code == 409
    assert client.post(PREVIEW, json=dict(who, consent_granted=False)).status_code == 400
    assert client.post(PACK, json=body).status_code == 403
    preview(client, who, DIGITAL)
    future = guided.monotonic() + guided.GRANT_TTL + 1
    monkeypatch.setattr(guided, "monotonic", lambda: future)
    assert client.post(PACK, json=body).status_code == 403


def test_ready_pack_runs_real_audit_and_exports_signed_receipt(client, monkeypatch):
    who = citizen()
    data = preview(client, who, DIGITAL)
    assert [r["scheme_id"] for r in data["track_a_fast_track"]] == [PENSION]
    engine = Mock(wraps=guided.audit_citizen_application)
    monkeypatch.setattr(guided, "audit_citizen_application", engine)
    response = client.post(PACK, json=dict(who, scheme_id=PENSION))
    assert response.status_code == 200, response.text
    result = response.json()
    assert engine.call_count == 1
    assert set(engine.call_args.kwargs["uploaded_slot_ids"]) == set(DIGITAL)
    assert result["overall_status"] == "APPLICATION_READY" and result["readiness_score"] == 100
    assert len(result["consistency_matrix"]) == 5
    assert result["pipeline_telemetry"]["ocr_calls"] == result["pipeline_telemetry"]["llm_calls"] == 0
    assert result["unit_economics"]["modeled_estimate"] is True
    links = result["links"]
    qr = Mock(wraps=pdf_generator._generate_qr_code_bytes)
    monkeypatch.setattr(pdf_generator, "_generate_qr_code_bytes", qr)
    for key in ("application", "receipt"):
        pdf = client.get(links[key])
        assert pdf.status_code == 200
        with fitz.open(stream=pdf.content, filetype="pdf") as doc:
            assert "Harihar Ram" in " ".join(p.get_text() for p in doc)
    assert qr.call_args.args == (links["verify"],)
    scheme = next(s for s in load_schemes_config() if s["scheme_id"] == PENSION)
    response = client.get(links["portal_pack"])
    assert response.status_code == 200
    with ZipFile(BytesIO(response.content)) as archive:
        for slot in (s for s in scheme["document_slots"] if s["required"]):
            raw = archive.read(slot["export_filename"])
            assert len(raw) <= slot["max_kb"] * 1024
            with fitz.open(stream=raw, filetype="pdf") as doc:
                assert "Simulated issuer data" in doc[0].get_text()
    with audit_store._database(write=True) as (execute, _):
        execute("DELETE FROM esathi_audit_results")
    assert "Pre-Submission Audit Verified" in client.get(links["verify"]).text
    assert "Verification Signature Invalid" in client.get(links["verify"].replace("score=100", "score=10")).text


def test_issuer_disagreement_prevents_session_creation(client, monkeypatch):
    who = citizen()
    preview(client, who, DIGITAL)
    cert = guided.FIXTURES["issuer_records"][who["member_id"]]["income_cert"]
    monkeypatch.setitem(cert, "applicant_name", "Different Applicant")
    save = Mock(wraps=audit_store.save)
    monkeypatch.setattr(audit_store, "save", save)
    result = client.post(PACK, json=dict(who, scheme_id=PENSION))
    assert result.status_code == 409
    assert result.json()["detail"]["missing_slots"] == ["income_cert"]
    save.assert_not_called()


def test_all_fast_track_reviews_remain_available_until_expiry(client, monkeypatch):
    who = citizen()
    preview(client, who, DIGITAL)
    ids = [client.post(PACK, json=dict(who, scheme_id=PENSION)).json()["audit_id"] for _ in range(5)]
    for aid in ids:
        result = client.post("/api/audit/resume", json={"audit_id": aid}).json()
        assert result["audit_result"]["overall_status"] == "APPLICATION_READY"
        assert result["pipeline_telemetry"]["retention_seconds"] == 600
    monkeypatch.setattr(audit_store, "now", lambda: result["expires_at"] + 1)
    assert client.get("/api/pdf/application", params={"audit_id": ids[-1]}).status_code == 400


@pytest.mark.parametrize(("query", "action"), [
    ("apply for my son", "select_member"), ("मेरे बेटे के लिए आवेदन", "select_member"),
    ("दस्तावेज़ अपलोड करें", "open_uploader"), ("show fast track", "show_fast_track"), ("hello", "none"),
])
def test_chat_navigation_and_six_message_window(client, monkeypatch, query, action):
    model = Mock(return_value=("Navigation reply", "Mock Groq"))
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    monkeypatch.setattr(server.vernacular, "synthesize_speech", lambda *args: (None, "Unavailable", None))
    who = citizen()
    result = client.post("/api/chat", json={
        "query": query, "conversation_history": [{"role": "user", "content": f"turn {i}"} for i in range(8)],
        "copilot_context": {"family_id": who["family_id"], "active_member": who["member_id"],
                            "digilocker_connected": True, "track_a_ids": [PENSION], "track_b_ids": []},
    })
    assert result.status_code == 200
    assert result.json()["suggested_action"] == action
    prompt = model.call_args.args[0]
    assert "turn 0" not in prompt and "turn 1" not in prompt and all(f"turn {i}" in prompt for i in range(2, 8))
    assert who["family_id"] not in prompt and who["member_id"] not in prompt and len(prompt) < 1600


def test_gemini_fallback_uses_only_text_client(monkeypatch):
    from src import vernacular_client as vc
    monkeypatch.setenv("CHAT_PROVIDER_ORDER", "groq,gemini")
    monkeypatch.setenv("GROQ_CHAT_API_KEYS", "demo-groq")
    monkeypatch.setenv("GEMINI_CHAT_API_KEYS", "demo-vision,demo-chat")
    monkeypatch.setenv("GEMINI_CHAT_MODEL", "test-text")
    client = vc.VernacularClient(groq_api_key="", gemini_api_key="demo-vision")
    client._gemini_client = Mock()
    ok = Mock(status_code=200)
    ok.json.return_value = {"choices": [{"message": {"content": "Fallback reply"}}]}
    post = Mock(side_effect=[vc.requests.Timeout(), ok])
    monkeypatch.setattr(vc.requests, "post", post)
    assert client._call_llm_text("help") == ("Fallback reply", "Gemini (test-text)")
    assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer demo-chat"
    client._gemini_client.models.generate_content.assert_not_called()


def test_civic_shell_keeps_operator_view_and_exposes_guided_controls(client):
    page = client.get("/").text
    assert 'data-workspace="operator"' in page
    assert '<main tabindex="-1" id="citizenContentContainer"' in page
    for element in ("civicWorkspace", "civicSkip", "citizenMode", "operatorMode", "railToggle",
                    "civicThread", "civicComposer", "civicMic", "civicTraceDialog", "stepSection3"):
        assert page.count(f'id="{element}"') == 1
    js = client.get("/static/civic.js").text
    for path in ("/api/copilot/message", "/api/copilot/fast-track-pack", "/api/audit", "/api/copilot/pack-links/"):
        assert path in js
    assert '"radio"' not in js
    assert "resetVerificationState()" in js and "controller.abort()" in js
    assert client.get("/static/civic.css").status_code == 200
    assert client.get("/static/civic-i18n.js").status_code == 200


def test_track_b_mixes_only_granted_records_with_physical_uploads(client, monkeypatch):
    from pathlib import Path
    from src.extractor import BankOrPhotoData
    who = citizen()
    body = dict(family_id=who["family_id"], guided_member_id=who["member_id"], scheme_id=PENSION, target_lang="en")
    image = (Path(__file__).resolve().parents[1] / "frontend/specimens/ramesh_valid/06_bank_passbook.jpg").read_bytes()
    files = {"slot_bank_passbook": ("bank.jpg", image, "image/jpeg")}
    assert client.post("/api/audit", data=body, files=files).status_code == 403
    initial = preview(client, who, ["id_card", "income_cert"])
    assert initial["track_b_needs_upload"][0]["missing_slots"] == ["bank_passbook"]
    params = {"family_id": who["family_id"], "member_id": who["member_id"]}
    assert client.get("/api/copilot/consent-preview", params=params).json() == initial
    assert TestClient(server.app).get("/api/copilot/consent-preview", params=params).status_code == 403
    monkeypatch.setattr(server.extractor, "is_available", lambda: True)
    monkeypatch.setattr(server.extractor, "extract_slot", lambda *args: BankOrPhotoData(
        account_holder_name="Harihar Ram", bank_ifsc="BARB0VARANA", account_last4="0285"))
    monkeypatch.setattr(server.vernacular, "process_vernacular_advisory", lambda *a, **kw: {})
    monkeypatch.setattr(server.vernacular, "translate_checks_batch", lambda checks, **kw: (checks, "test"))
    res = client.post("/api/audit", data=body, files=files)
    assert res.status_code == 200, res.text
    audit = res.json()
    assert audit["audit_result"]["overall_status"] == "APPLICATION_READY"
    assert set(audit["preprocessor_metrics"]["slot_metrics"]) == {"bank_passbook"}
    links = client.get("/api/copilot/pack-links/" + audit["audit_id"]).json()
    assert links["qr"].startswith("data:image/png;base64,")
    assert "Pre-Submission Audit Verified" in client.get(links["verify"]).text
    with ZipFile(BytesIO(client.get(links["portal_pack"]).content)) as archive:
        assert len([name for name in archive.namelist() if name.endswith(".pdf")]) == 4


def test_guided_policy_chat_grounds_the_rural_and_urban_caps(client, monkeypatch):
    monkeypatch.setattr(server.vernacular, "_call_llm_text", lambda *args: (None, "Unavailable"))
    monkeypatch.setattr(server.vernacular, "synthesize_speech", lambda *args: (None, "Unavailable", None))
    reply = client.post("/api/chat", json={"query": "What is the income cap for old age pension?",
                         "target_lang": "en", "copilot_context": {}}).json()
    assert reply["suggested_action"] == "none"
    assert "46080" in reply["reply"] and "56460" in reply["reply"]


def test_local_ocr_reads_multiline_bilingual_certificate_and_labelled_ifsc():
    from src.extractor import _parse_local_ocr_regex
    income = _parse_local_ocr_regex(
        "ApplicantName/आवेदक\nMiraLal\nIssueDate/दिनांक\n03/02/2026\nAnnualFamilyIncome: INR 35000\nUttarPradesh", "income_cert")
    assert (income.applicant_name, income.issue_date_iso, income.annual_income_inr) == ("Mira Lal", "2026-02-03", 35000)
    bank = _parse_local_ocr_regex("AccountHolderName/नाम\nMira Lal\nFSCCode/कोड\nBARBOVARANA", "bank_or_photo")
    assert (bank.account_holder_name, bank.bank_ifsc, bank.account_last4) == ("Mira Lal", "BARB0VARANA", None)
    assert _parse_local_ocr_regex("Unlabelled text BARBOVARANA", "bank_or_photo").bank_ifsc is None


def test_local_ocr_reads_attestation_and_inline_bilingual_table_cells():
    from src.extractor import _parse_local_ocr_regex

    income = _parse_local_ocr_regex(
        "प्रमाणित किया जाता है कि Meera Lal (अभिभावक: Arun Lal)\n"
        "Issue Date / जारी दिनांक | 03/02/2026 |\nAnnual Family Income: INR 35000",
        "income_cert",
    )
    assert (income.applicant_name, income.issue_date_iso) == ("Meera Lal", "2026-02-03")
    split_row = _parse_local_ocr_regex("IssueDate / Jaari Dinaank\n2026-02-03", "income_cert")
    assert split_row.issue_date_iso == "2026-02-03"
    bank = _parse_local_ocr_regex(
        "Account Holder Name / खाताधारक| Meera Lal +:\nIFSC: SBIN0001234", "bank_or_photo",
    )
    assert (bank.account_holder_name, bank.bank_ifsc) == ("Meera Lal", "SBIN0001234")
    incomplete = _parse_local_ocr_regex("Guardian: Arun Lal\nDOB: 03/02/2026", "income_cert")
    assert not incomplete.applicant_name and incomplete.issue_date_iso is None


def sandbox_code(client, who, purpose, scopes, challenge=None):
    payload = {"family_id": who["family_id"], "purpose": purpose}
    if purpose == "digilocker":
        payload["member_id"] = who["member_id"]
    if challenge:
        payload["code_challenge"] = challenge
    init = client.post("/api/auth/sandbox-init", json=payload)
    init.raise_for_status()
    state = init.json()
    approval = {k: state[k] for k in ("state", "challenge_nonce")}
    approval.update(otp=state["sandbox_otp_hint"], consented_docs=scopes)
    code = client.post("/api/auth/sandbox-init", json=approval)
    code.raise_for_status()
    return {"state": state["state"], **code.json(), "family_id": who["family_id"], "consented_docs": scopes}


def test_saved_chat_resumes_in_another_session(client, tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from src import chat_history

    monkeypatch.setenv("DATABASE_URL", os.getenv("CHAT_TEST_POSTGRES_URL", ""))
    monkeypatch.setenv("CHAT_SQLITE_PATH", str(tmp_path / "chat.sqlite3"))
    monkeypatch.setenv("RENDER", "false")
    monkeypatch.setenv("ESATHI_ENV", "test")
    who = citizen("881942")
    path = "/api/copilot/history"
    def verify(browser):
        body = sandbox_code(browser, who, "family_otp", ["family_roster"])
        browser.post("/api/auth/sandbox-exchange", json=body).raise_for_status()
    def history(browser, action, **kwargs):
        return browser.post(path, json={**who, "action": action, **kwargs})

    assert history(client, "save").status_code == 403
    verify(client)
    assert not history(client, "load").json()["saved"]
    pair = {"question": "What documents do I need?", "answer": "Here is the list."}
    saved = history(client, "save", exchanges=[pair]).json()
    assert saved["exchanges"] == [pair]
    code = saved["code"]
    body = {**who, "message": "Thanks", "turn_id": "one-click"}
    for _ in range(2):
        assert client.post("/api/copilot/message", json=body).json()["history_saved"]
    client.post("/api/auth/sandbox-signout").raise_for_status()
    fresh = TestClient(server.app)
    assert history(fresh, "resume", code=code).status_code == 403
    verify(fresh)
    assert not history(fresh, "load").json()["saved"]
    assert history(fresh, "resume", code="wrong").status_code == 404
    assert history(fresh, "resume", code=code, member_id=citizen("881942", 2)["member_id"]).status_code == 404
    restored = history(fresh, "resume", code=code).json()["exchanges"]
    assert [e["question"] for e in restored] == [pair["question"], "Thanks"]
    assert restored[-1]["lang"] == "en"
    assert restored[-1]["translations"]["bho"] != restored[-1]["answer"]
    observed = []
    original = server.turn_reply
    def record_context(req, *args):
        observed.extend(turn.content for turn in req.history)
        return original(req, *args)
    monkeypatch.setattr(server, "turn_reply", record_context)
    fresh.post("/api/copilot/message", json={**body, "message": "Hello", "turn_id": "two"}).raise_for_status()
    assert pair["answer"] in observed
    key = chat_history.chat_key(who["family_id"], who["member_id"], code)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda i: chat_history.append_exchange(key, str(i), "reply", str(i), code=code), range(60)))
    stored = history(fresh, "load").json()["exchanges"]
    assert len(stored) == len({e["id"] for e in stored}) == 50
    history(fresh, "delete").raise_for_status()
    assert history(fresh, "resume", code=code).status_code == 404


def test_clickable_chat_library(client, tmp_path, monkeypatch):
    from src import chat_history

    monkeypatch.setenv("DATABASE_URL", os.getenv("CHAT_TEST_POSTGRES_URL", ""))
    monkeypatch.setenv("CHAT_SQLITE_PATH", str(tmp_path / "library.sqlite3"))
    monkeypatch.setenv("RENDER", "false")
    monkeypatch.setenv("ESATHI_ENV", "test")
    who = citizen("881942")
    def verify(browser):
        body = sandbox_code(browser, who, "family_otp", ["family_roster"])
        browser.post("/api/auth/sandbox-exchange", json=body).raise_for_status()
    def history(action, browser=client, **fields):
        return browser.post("/api/copilot/history", json={**who, "action": action, **fields})
    verify(client)
    legacy_code = "legacy-example"
    key = chat_history.chat_key(who["family_id"], who["member_id"], legacy_code)
    with chat_history.database(write=True) as (execute, _):
        execute("INSERT INTO esathi_chats(chat_key,exchanges) VALUES (?,?)", (key, '[{"question":"Old question","answer":"Old reply"}]'))
    client.cookies.set(chat_history.cookie_name(who["family_id"], who["member_id"]), legacy_code, domain="testserver.local", path="/api")
    first = history("load").json()
    assert first["chats"] == [{"id": key, "title": "Old question"}]
    second = history("new").json()
    assert second["chat_id"] != key and len(second["chats"]) == 2 and second["exchanges"] == []
    for code, question in ((second["code"], "Hello"), (first["code"], "Thanks")):
        assert client.post("/api/copilot/message", json={**who, "history_code":code, "message":question}).json()["history_saved"]
    opened = history("open", chat_id=key).json()
    assert [e["question"] for e in opened["exchanges"]] == ["Old question", "Thanks"]
    assert [c["title"] for c in opened["chats"]] == ["Old question", "Getting started"]
    assert history("open", chat_id=key, member_id=citizen("881942", 2)["member_id"]).status_code == 404
    stranger = TestClient(server.app)
    verify(stranger)
    assert history("load", stranger).json()["chats"] == []
    assert history("open", stranger, chat_id=key).status_code == 404
    assert history("resume", stranger, code=legacy_code).json()["chats"] == [first["chats"][0]]
    assert history("delete", chat_id=key).json()["chats"] == [{"id": second["chat_id"], "title": "Getting started"}]
    assert history("load", stranger).json()["chats"] == []
    history("delete", chat_id=second["chat_id"]).raise_for_status()


def test_summary_title_follows_work_across_turns():
    from src.chat_titles import summarize_chat
    entries = [{"question": "Hi", "answer": "What can I help you with?"}]
    assert summarize_chat(entries) == "Getting started"
    entries.append({"question":"Which documents do I need for Vishwakarma?", "answer":"Here is the checklist."})
    first = summarize_chat(entries)
    assert "Vishwakarma" in first and "Documents" in first
    entries.append({"question":"Can I use a cancelled cheque?", "answer":"Yes, that is bank proof."})
    second = summarize_chat(entries)
    assert "Vishwakarma" in second and "bank proof" in second.lower() and second != first
    entries.append({"question":"Thanks!", "answer":"You're welcome."})
    assert summarize_chat(entries) == second
    assert "पात्रता" in summarize_chat([{"question":"मेरी पात्रता क्या है?", "answer":"", "lang":"hi"}])
    assert summarize_chat([]) == ""


def test_stateless_exchange_binds_code_browser_family_scopes_and_verifier(client):
    from src.sandbox_auth import digest
    who = citizen()
    body = sandbox_code(client, who, "family_otp", ["family_roster"], digest("a"*43))
    path = "/api/auth/sandbox-exchange"
    request = dict(body, code_verifier="a"*43)
    for edit in ({"auth_code": body["auth_code"]+"x"}, {"state": "bad"}, {"code_verifier": "b"*43},
                 {"family_id":"UP-FID-2026-881942"}, {"consented_docs":[]}, {"consented_docs":["income_cert"]}):
        assert client.post(path, json=request | edit).status_code == 400
    assert TestClient(server.app).post(path, json=request).status_code == 400
    grant = client.post(path, json=request)
    assert grant.status_code == 200 and grant.json()["authorized"] is True
    assert grant.json()["verified_scopes"] == ["family_roster"]
    assert client.post(path, json=request).status_code == 400


def test_standalone_gateway_served_and_no_backend_sleep(client):
    import ast
    from pathlib import Path
    page = client.get("/consent-gateway.html")
    assert page.status_code == 200 and "OAuth 2.0 + PKCE" in page.text and "482910" in page.text
    assert client.get("/static/consent-gateway.js").status_code == 200
    for name in ("server.py", "src/sandbox_auth.py", "src/copilot_turns.py"):
        tree = ast.parse((Path(server.ROOT)/name).read_text(encoding="utf-8"))
        assert not any(isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "sleep" for n in ast.walk(tree))


def test_signing_configuration_and_service_unavailable(client, monkeypatch):
    import secrets
    names = ("VERIFY_HMAC_SECRET", "ESATHI_VERIFY_SECRET", "VERIFY_SIGNING_SECRET")
    for key in names:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("RENDER", "true")
    who = citizen()
    payload = {"family_id": who["family_id"], "purpose": "family_otp"}
    missing = {"detail": "Signing secret not configured on server (set VERIFY_HMAC_SECRET)"}
    assert client.get("/health").json()["verify_secret_configured"] is False
    init = client.post("/api/auth/sandbox-init", json=payload)
    assert (init.status_code, init.json()) == (503, missing)
    for name in reversed(names):
        value = secrets.token_hex(32)
        monkeypatch.setenv(name, value)
        health = client.get("/health")
        assert health.json()["verify_secret_configured"] is True and value not in health.text
        assert client.post("/api/auth/sandbox-init", json=payload).status_code == 200
        proof = sandbox_code(client, who, "family_otp", ["family_roster"])
        monkeypatch.delenv(name)
        exchange = client.post("/api/auth/sandbox-exchange", json=proof)
        assert (exchange.status_code, exchange.json()) == (503, missing)


def test_gate_uses_signed_member_scopes_and_manual_upload_path(client):
    who = citizen()
    payload = {**who, "consented_docs": DIGITAL, "verified_session": True}
    assert client.post(PREVIEW, json=payload).status_code == 403
    code = sandbox_code(client, who, "family_otp", ["family_roster"])
    client.post("/api/auth/sandbox-exchange", json=code).raise_for_status()
    manual = client.post(PREVIEW, json=payload).json()
    assert not manual["digilocker_layer"]["records"] and not manual["track_a_fast_track"]
    turn = client.post("/api/copilot/message", json={
        "family_id": who["family_id"], "member_id": who["member_id"], "manual_mode": True, "message": "1"
    }).json()
    assert turn["action"] == "upload" and turn["preview"]["track_b_needs_upload"]
    code = sandbox_code(client, who, "digilocker", DIGITAL)
    client.post("/api/auth/sandbox-exchange", json=code).raise_for_status()
    assert client.post(PREVIEW, json=payload).json()["track_a_fast_track"]
    assert client.post("/api/auth/sandbox-signout").status_code == 200
    assert client.post(PREVIEW, json=payload).status_code == 403


def test_chat_can_continue_from_questions_to_upload_or_pack(client, monkeypatch):
    who = citizen()
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    def ask(text):
        response = client.post("/api/copilot/message", json={**who, "manual_mode": True, "message": text})
        response.raise_for_status()
        return response.json()
    with monkeypatch.context() as patch:
        patch.setattr(server.vernacular, "_call_llm_text", lambda prompt: (None, "Unavailable"))
        assert ask("What documents do I need for old age pension?")["action"] == "answer"
    monkeypatch.setattr(server.vernacular, "_call_llm_text", lambda *a: pytest.fail("Scheme navigation must use verified rules"))
    upload = ask("I want to upload my documents")
    assert (upload["action"], upload["scheme_id"], upload["member_id"]) == ("upload", PENSION, who["member_id"])
    assert upload["preview"]["track_b_needs_upload"][0]["missing_slots"]
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "digilocker", DIGITAL)).raise_for_status()
    ready = ask("What's next?")
    assert (ready["action"], ready["scheme_id"]) == ("pack", PENSION)
    assert ready["preview"]["track_a_fast_track"][0]["missing_slots"] == []


def test_two_screen_verification_shell(client):
    page = client.get("/").text
    gate = page.split('id="verificationGate"', 1)[1].split('id="verifiedWorkspace"', 1)[0]
    for element in ("gateFamilyId", "gateIdentity", "gateSend", "gateOtp", "gateVerify",
                    "gateConnect", "gateSkip", "gateContinue"):
        assert f'id="{element}"' in gate
    assert 'id="gateIdentity" readonly' in gate and "Continue to e-Sathi Copilot" in gate
    assert 'id="verifiedWorkspace" hidden' in page and 'id="memberDirectory"' in page
    chat = page.split('class="civic-chat"', 1)[1].split("</main>", 1)[0]
    assert 'type="radio"' not in chat and "Demo citizen profiles" not in chat
    assert all(f'id="{old}"' not in page for old in ("scrollToTopBtn", "navHomeBtn", "openWelcomeBtn", "civicStages"))


@pytest.mark.parametrize("house,question,expected", [
    ("410285", "What schemes can my son get?", "don’t see a son"),
    ("447621", "apply for my son", "don’t see a son"),  # A grandson is a different relationship.
    ("771532", "could you help my son apply", "Which family member"),
    ("881942", "What schemes can my son get?", "Ramesh Kumar"),
])
def test_conversational_family_lookup(client, monkeypatch, house, question, expected):
    who = citizen(house)
    monkeypatch.setattr(server.vernacular, "_call_llm_text", lambda *a, **kw: pytest.fail("Personal facts must stay local"))
    body = dict(family_id=who["family_id"], member_id=who["member_id"], message=question)
    locked = client.post("/api/copilot/message", json=body).json()
    assert locked["action"] == "family_otp" and "family" not in locked
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    data = client.post("/api/copilot/message", json=body).json()
    assert expected in data["reply"]
    if house == "881942":
        assert data["action"] == "tracks" and any("Scholarship" in row for row in data["bullets"])
    else:
        assert data["action"] == "answer" and data["member_id"] == who["member_id"]
        if house == "771532":
            assert len(data["bullets"]) == 2
        else:
            assert "right Family ID" in data["reply"] and "preview" not in data
            via_chat = client.post("/api/chat", json={"query": question, "target_lang": "en",
                "copilot_context": {"family_id": who["family_id"], "active_member": who["member_id"]}})
            assert expected in via_chat.json()["reply"]


def test_verified_chat_switches_provider_then_uses_catalogue(client, monkeypatch):
    from src.chat_providers import ChatProviders

    who = citizen("881942")
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    monkeypatch.setenv("CHAT_PROVIDER_ORDER", "groq,mistral")
    monkeypatch.setenv("GROQ_CHAT_API_KEYS", "demo-groq")
    monkeypatch.setenv("MISTRAL_CHAT_API_KEYS", "demo-mistral")
    monkeypatch.setenv("MISTRAL_CHAT_MODEL", "demo-model")
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    monkeypatch.setattr(server.vernacular, "chat_providers", ChatProviders())
    available = Mock(status_code=200)
    available.json.return_value = {"choices": [{"message": {"content": "The scheme offers training."}}]}
    post = Mock(side_effect=[Mock(status_code=429, headers={"Retry-After": "60"}), available,
                             Mock(status_code=503, headers={})])
    monkeypatch.setattr("src.chat_providers.requests.post", post)
    body = dict(who, message="How much can I claim from the current policies?")
    live = client.post("/api/copilot/message", json=body)
    assert live.is_success and live.json()["chat_provider"] == "e-Sathi" and "demo-model" not in live.text
    assert live.json()["reply"] == "The scheme offers training."
    offline = client.post("/api/copilot/message", json=body)
    assert offline.is_success and offline.json()["chat_provider"] == "Local catalog fallback"
    assert "Vishwakarma" in offline.json()["reply"] and post.call_count == 3


def test_open_ended_chat_and_catalog_without_punctuation(client, monkeypatch):
    who = citizen("881942", 2)
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    calls = []
    def model(prompt):
        calls.append(prompt)
        return "If the photo is hard to read, try taking it in daylight.", "text"
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    def ask(q):
        return client.post("/api/copilot/message", json=dict(family_id=who["family_id"], member_id=who["member_id"], message=q)).json()
    assert "daylight" in ask("I only have a photograph and the printing looks faint")["reply"]
    assert who["family_id"] not in calls[0] and "Ramesh Kumar" not in calls[0]
    docs = ask("what documents do I need for the OBC scholarship")
    assert docs["action"] == "answer" and "Income" in docs["reply"] and len(calls) == 2
    assert "Ramesh Kumar" not in calls[-1]
    assert "Income" in ask("Which documents does my son need for his scholarship?")["reply"]


@pytest.mark.parametrize("online", [True, False])
def test_vishwakarma_document_conversation(client, monkeypatch, online):
    who = citizen("881942")
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    model = Mock(side_effect=[("Let’s get your papers together.", "Groq (test)"),
                              ("Let’s get your papers together.", "Groq (test)"),
                              ("Yes, a cancelled cheque is listed as an alternative to the passbook.", "Groq (test)"),
                              ("The catalogue does not name the issuer.", "Groq (test)")]) if online else Mock(return_value=(None, "Unavailable"))
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    history = [{"role": "assistant", "content": "Welcome, Ram Prasad. UP-FID-2026-881942"}]
    def ask(question):
        response = client.post("/api/copilot/message", json={**who, "message": question, "history": history[-6:]})
        response.raise_for_status()
        result = response.json()
        assert result["action"] == "answer"
        history.extend([{"role": "user", "content": question}, {"role": "assistant", "content": result["reply"][:240]}])
        return result

    question = "what are the documents needed in Vishwakarma Shram Samman Yojana 2.0"
    first = ask(question)
    scheme = next(s for s in load_schemes_config() if s["scheme_id"] == "up_vishwakarma_2")
    assert first["bullets"] == [s["label_en"] for s in scheme["document_slots"] if s["required"]]
    assert first["chat_provider"] == ("e-Sathi" if online else "Local catalog fallback")
    if online:
        assert first["translation_signature"]
        assert first["translated_bullets"]["en"] == first["bullets"]
        assert len(first["translated_bullets"]["bho"]) == len(first["bullets"])
        assert first["translated_bullets"]["bho"] != first["bullets"]
    else:
        assert first["translations"]["en"]["bullets"] == first["bullets"]
        assert len(first["translations"]["bho"]["bullets"]) == len(first["bullets"])
    again = ask(question)
    assert again["bullets"] == first["bullets"] and again["opening"] != first["opening"]
    cheque = ask("Can I use a cancelled cheque instead of a passbook? My account is 1234 5678 9012.")
    assert "cancelled cheque" in cheque["reply"].casefold() and not cheque["bullets"]
    assert "trade" not in cheque["reply"].casefold()
    assert "1234" not in model.call_args.args[0]
    issuer = ask("Who issues the trade verification document?")
    assert (scheme["official_portal_url"] in issuer["reply"] if not online else "issuer" in issuer["reply"])
    assert "passbook" not in issuer["reply"].casefold()
    assert model.call_count == 4
    prompt = model.call_args.args[0]
    evidence = json.loads(prompt[prompt.index('{"catalog_facts"'):])
    assert evidence["focused_documents"] == ["Traditional/Modern Trade Verification Certificate"]
    assert any(not slot["required"] for slot in evidence["catalog_facts"][0]["documents"])
    assert who["family_id"] not in prompt and "Ram Prasad" not in prompt
    if not online:
        second = ask("What does the second document prove?")
        assert "which trade you practise" in second["reply"] and not second["bullets"]


def test_document_followup_uses_conversation_scheme_over_uploader(client, monkeypatch):
    who = citizen("881942")
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    model = Mock(return_value=(None, "Unavailable"))
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    base = {**who, "scheme_id": "up_vishwakarma_2"}
    question = "What documents do I need for Old Age Pension?"
    first = client.post("/api/copilot/message", json={**base, "message": question}).json()
    assert first["topic_scheme_id"] == PENSION
    followup = "Can I use a cancelled cheque instead of a passbook?"
    for context in [{"topic_scheme_id": first["topic_scheme_id"]},
                    {"history": [{"role": "user", "content": question}]}]:
        reply = client.post("/api/copilot/message", json={**base, **context, "message": followup}).json()
        assert reply["topic_scheme_id"] == PENSION
        assert "NPCI/Aadhaar-Seeded Bank Passbook" in reply["reply"]
        prompt = model.call_args.args[0]
        evidence = json.loads(prompt[prompt.index('{"catalog_facts"'):])
        assert evidence["focused_documents"] == ["NPCI/Aadhaar-Seeded Bank Passbook"]


@pytest.mark.parametrize("model_online", [True, False])
def test_benefit_followup_uses_public_context_and_reports_its_source(client, monkeypatch, model_online):
    who = citizen("881942")
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    model = Mock(side_effect=[("This scheme offers training and a toolkit.", "Groq (test)"),
                              ("Yes, we were discussing scheme benefits.", "Groq (test)")]) if model_online else Mock(return_value=(None, "Unavailable"))
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    def ask(question, history):
        response = client.post("/api/copilot/message", json={**who, "message": question, "history": history})
        response.raise_for_status()
        return response.json()

    question = "How much can I claim from the current policies?"
    first = ask(question, [])
    history = [{"role": "assistant", "content": "Welcome, Ram Prasad. UP-FID-2026-881942"},
               {"role": "user", "content": question}, {"role": "assistant", "content": first["reply"][:240]}]
    followup = ask("we are talking about benefits from schemes right", history)
    assert first["reply"] != followup["reply"]
    assert followup["reply"].startswith("Yes")
    assert followup["chat_provider"] == ("e-Sathi" if model_online else "Local catalog fallback")
    prompt = model.call_args.args[0]
    assert '"benefits"' in prompt and '"toolkit"' in prompt and "Vishwakarma" in prompt
    assert who["family_id"] not in prompt and "Ram Prasad" not in prompt
    if not model_online:
        assert "individual award" in first["reply"]
        assert not ask("So I am guaranteed these benefits, right?", history)["reply"].startswith("Yes")


@pytest.mark.parametrize("lang", ["en","hi","ur","bho","awa"])
def test_text_first_authorized_flow(client, lang):
    who = citizen()
    fid, mid = who["family_id"], who["member_id"]
    def turn(message="", **context):
        response = client.post("/api/copilot/message", json={"message":message, "target_lang":lang, **context})
        response.raise_for_status()
        data = response.json()
        assert data["opening"] and data["prompt"] and 1 <= len(data["bullets"]) <= 4
        return data
    assert turn(fid)["action"] == "family_otp"
    assert "family" not in turn("Verify",family_id=fid)
    for purpose,scopes in (("family_otp",["family_roster"]),("digilocker",DIGITAL)):
        code = sandbox_code(client, who, purpose, scopes)
        grant = client.post("/api/auth/sandbox-exchange", json=code).json()
        info = turn(family_id=fid, member_id=mid if purpose=="digilocker" else "",
                    purpose=purpose, event="authorized", consent_token=grant["consent_token"])
        if purpose == "family_otp":
            assert info["action"] == "members" and len(info["family"]["members"]) == 4
            assert turn("Harihar",family_id=fid)["action"] == "digilocker"
        else:
            assert info["action"] == "tracks"
            assert info["preview"]["track_a_fast_track"][0]["scheme_id"] == PENSION
    assert turn("1",family_id=fid,member_id=mid)["action"] == "pack"
    assert client.post(PACK,json=dict(who,scheme_id=PENSION)).status_code == 200


@pytest.mark.parametrize("question", ["hello", "thanks", "Harihar Ram", "my granddaughter", "next",
                                      "what documents do I need for old age pension?", "old age pension income cap"])
def test_saved_civic_reply_switches_language_without_replaying(client, monkeypatch, question):
    who = citizen()
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    # The new checklist flow asks for an introduction once, with a local fallback.
    model = Mock(return_value=(None, "Unavailable"))
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    body = dict(who, message=question, manual_mode=True)
    data = client.post("/api/copilot/message", json=dict(body, target_lang="bho")).json()
    assert model.call_count == (1 if "documents" in question else 0)
    assert set(data["translations"]) == set(server.LANGS)
    for language, view in data["translations"].items():
        other = client.post("/api/copilot/message", json=dict(body, target_lang=language)).json()
        assert view == {key: other[key] for key in ("opening", "bullets", "prompt", "reply")}
        assert data["member_id"] == other["member_id"] and data["action"] == other["action"]
    assert data["translations"]["en"]["reply"] != data["translations"]["bho"]["reply"]


def test_catalog_language_coverage_and_one_lookup(client, monkeypatch):
    from src.catalog_translations import catalog_text
    for scheme in load_schemes_config():
        for field in ("benefit_summary", "disbursement_timeline"):
            for code in ("hi", "bho", "awa", "ur"):
                assert catalog_text(scheme[field], code) != scheme[field]
    who = citizen()
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    model = Mock(return_value=(None, "Unavailable"))
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    data = client.post("/api/copilot/message", json=dict(who, message="How much can I claim from old age pension?")).json()
    assert model.call_count == 1
    assert all("₹1,000" in view["reply"] for view in data["translations"].values())


def test_only_model_reply_is_translated_not_history_or_household(client, monkeypatch):
    who = citizen()
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    model = Mock(side_effect=[("Please check your receipt.", "Groq (test)"), ("आपन रसीद देखीं।", "Groq (test)")])
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    data = client.post("/api/copilot/message", json=dict(who, message="Can you explain payment timing?")).json()
    payload = {"text": data["opening"], "signature": data["translation_signature"], "target_lang": "bho"}
    url = "/api/copilot/translate-reply"
    assert client.post(url, json=dict(payload, text="different text")).status_code == 400
    assert client.post(url, json=payload).json()["text"] == "आपन रसीद देखीं।"
    prompt = model.call_args.args[0]
    assert "receipt" in prompt and "Bhojpuri" in prompt
    assert who["family_id"] not in prompt and "Harihar Ram" not in prompt and "payment timing" not in prompt
    assert model.call_count == 2


def test_clean_prose_on_original_and_translation(client, monkeypatch):
    from src.vernacular_client import clean_prose
    assert clean_prose('"**Check**\\n- Bank\\n- Age"') == "Check\n• Bank\n• Age"
    assert clean_prose('## Proof\n**₹46,080** / ₹56,460') == "Proof\n₹46,080 / ₹56,460"
    assert clean_prose("[Portal](https://example.org)") == "Portal (https://example.org)"
    monkeypatch.setattr(server.vernacular, "_call_llm_text", Mock(return_value=('"**नमस्ते**\\nजानकारी"', 'test')))
    assert server.vernacular.translate_reply("Hello", "hi") == "नमस्ते\nजानकारी"


def test_one_canonical_checklist_when_model_repeats_it(client, monkeypatch):
    who = citizen()
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    model = Mock(return_value=("**Checklist**\n- Bank passbook\n- Optional photograph\n- Aadhaar", "test"))
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    data = client.post("/api/copilot/message", json=dict(who, message="What documents do I need for old age pension?")).json()
    assert len(data["bullets"]) == 3 and "Optional photograph" not in data["reply"]
    assert data["reply"].lower().count("passbook") == 1 and len(data["translations"]) == 5
    assert all(len(v["bullets"]) == 3 for v in data["translations"].values())


@pytest.mark.parametrize("draft", [False, True])
def test_resume_model_translation_and_reject_untrusted_text(client, monkeypatch, tmp_path, draft):
    monkeypatch.setenv("CHAT_SQLITE_PATH", str(tmp_path / "private.sqlite3"))
    who = citizen()
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    path = "/api/copilot/history"
    if not draft:
        client.post(path, json=dict(who, action="new")).raise_for_status()
    question = "What documents do I need for old age pension?"
    model = Mock(return_value=("Here are the documents.", "Groq (test)"))
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    reply = client.post("/api/copilot/message", json=dict(who, message=question, turn_id="same")).json()
    entry = dict(question=question, answer=reply["reply"], lang="en", model_opening=reply["opening"],
                 translation_signature=reply["translation_signature"], translated_bullets=reply["translated_bullets"])
    if draft:
        client.post(path, json=dict(who, action="save", exchanges=[entry])).raise_for_status()
    else:
        client.post("/api/copilot/message", json=dict(who, message=question, turn_id="same")).raise_for_status()
    restored = client.post(path, json=dict(who, action="load")).json()["exchanges"]
    assert len(restored) == 1
    saved = restored[0]
    assert saved["translated_bullets"]["ur"] == reply["translated_bullets"]["ur"]
    assert len(saved["translated_bullets"]["bho"]) == 3
    model.return_value = ('"ई कागज तइयार रखीं।"', "test")
    payload = dict(text=saved["model_opening"], signature=saved["translation_signature"], target_lang="bho")
    assert client.post("/api/copilot/translate-reply", json=payload).json()["text"] == "ई कागज तइयार रखीं।"
    assert question not in model.call_args.args[0] and who["family_id"] not in model.call_args.args[0]
    bad = dict(entry, answer="arbitrary", model_opening="arbitrary")
    assert client.post(path, json=dict(who, action="save", chat_id="", exchanges=[bad])).status_code == 400


@pytest.mark.parametrize("lang, text", [
    ("en", "Choose a member."), ("hi", "अपनी भाषा चुनें।"), ("ur", "اپنی زبان منتخب کریں۔"),
    ("bho", "आपन सवाल पूछीं।"), ("awa", "आप का जानब चाहत हैं?")
])
def test_private_guide_audio(client, lang, text):
    import wave
    r = client.post("/api/copilot/guide-audio", json={"text":text, "lang":lang})
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    with wave.open(BytesIO(r.content)) as audio:
        assert audio.getnframes() > audio.getframerate() / 4
        assert len(set(audio.readframes(audio.getnframes()))) > 10


def test_guide_validation(client):
    url = "/api/copilot/guide-audio"
    assert client.post(url, json=dict(text="x"*201, lang="hi")).status_code == 422
    assert client.post(url, json=dict(text="x", lang="zz")).status_code == 422
    assert client.post(url, json=dict(text="hello", lang="en"), headers={"Sec-Fetch-Site":"cross-site"}).status_code == 403


@pytest.mark.parametrize("lang,question", [
    ("en", "How often is the old age pension paid?"),
    ("hi", "वृद्धावस्था पेंशन कब मिलेगी?"),
    ("bho", "पेंशन कब मिली?"),
    ("awa", "पेंशन कब मिलि?"),
    ("ur", "بزرگوں کی پنشن کب ملے گی؟"),
])
def test_pension_rate_and_payment_interval_are_not_regenerated(client, monkeypatch, lang, question):
    who = citizen()
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    model = Mock(return_value=("Paid every four months.", "test"))
    monkeypatch.setattr(server.vernacular, "_call_llm_text", model)
    body = dict(who, message=question, target_lang=lang, scheme_id=PENSION, topic_scheme_id=PENSION)
    data = client.post("/api/copilot/message", json=body).json()
    model.assert_not_called()
    for code, interval in {"en": "quarterly", "bho": "तीन महीना", "awa": "तीन महीना",
                           "hi": "तीन महीने", "ur": "تین ماہ"}.items():
        text = data["translations"][code]["reply"]
        assert interval in text and "1,000" in text and "four months" not in text
    assert data["reply"] == data["translations"][lang]["reply"]
    assert "₹1,000 per month" in data["translations"]["en"]["reply"] and "every three months" in data["translations"]["en"]["reply"]


def test_saved_chat_is_sealed_and_bound_to_recovery_code(client, tmp_path, monkeypatch):
    from src import chat_history
    from fastapi import HTTPException
    monkeypatch.setenv("CHAT_SQLITE_PATH", str(tmp_path / "sealed.sqlite3"))
    who = citizen()
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    entry = {"question": "My private question", "answer": "My private answer"}
    saved = client.post("/api/copilot/history", json=dict(who, action="save", exchanges=[entry])).json()
    key, code = saved["chat_id"], saved["code"]
    with chat_history.database() as (execute, _):
        raw, title = execute("SELECT exchanges,summary_title FROM esathi_chats WHERE chat_key=?", (key,)).fetchone()
    assert all(value.startswith("enc1:") and "private" not in value and code not in value for value in (raw, title))
    assert chat_history.read_chat(key, code) == [entry]
    with pytest.raises(HTTPException):
        chat_history.read_chat(key, "wrong")
    client.post("/api/auth/sandbox-signout").raise_for_status()
    assert client.post("/api/copilot/history", json=dict(who, action="load")).status_code == 403


def test_guard_numeric_translations_and_offsite_links(client, monkeypatch):
    from src.vernacular_client import _safe_translation
    assert _safe_translation("₹1,000 monthly", "ہر مہینے ۱،۰۰۰ روپے", "ur")
    assert not _safe_translation("₹1,000 monthly", "हर महीने ₹१०,०००", "hi")
    assert not _safe_translation("Check the form", "यहाँ देखें https://invalid.example", "hi")
    assert not _safe_translation("Check the form", "Check the form", "bho")
    who = citizen()
    client.post("/api/auth/sandbox-exchange", json=sandbox_code(client, who, "family_otp", ["family_roster"])).raise_for_status()
    generated = Mock(return_value=("You are approved for ₹98,765. Visit https://invalid.example", "test"))
    monkeypatch.setattr(server.vernacular, "_call_llm_text", generated)
    reply = client.post("/api/copilot/message", json=dict(who, scheme_id=PENSION,
        message="Explain the old age pension. OTP 123456")).json()
    assert "123456" not in generated.call_args.args[0]
    assert "98,765" not in reply["reply"] and "invalid.example" not in reply["reply"]
    assert len(reply["translations"]) == 5


def test_concurrent_guide_shares_only_inflight_speech(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from src import guide_audio
    started, waiting, release = Event(), Event(), Event()
    original = guide_audio.Future.result
    def observe(self, *args, **kwargs):
        if kwargs.get("timeout") == 8:
            waiting.set()
        return original(self, *args, **kwargs)
    def synth(text, lang):
        started.set()
        assert release.wait(4)
        return b"audio"
    work = Mock(side_effect=synth)
    monkeypatch.setattr(guide_audio, "_render", work)
    monkeypatch.setattr(guide_audio.Future, "result", observe)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(guide_audio.render_chunk, "help", "en")
        assert started.wait(4)
        second = pool.submit(guide_audio.render_chunk, "help", "en")
        assert waiting.wait(4)
        release.set()
        assert first.result() == second.result() == b"audio"
    assert work.call_count == 1 and not guide_audio._pending
    guide_audio.render_chunk("help", "en")
    assert work.call_count == 2
