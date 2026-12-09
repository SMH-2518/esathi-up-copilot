"""Run against an isolated localhost instance with a disposable chat database.

Usage: python scripts/verify_ui_regressions.py http://127.0.0.1:8032
Requires Playwright and local Chrome on the test machine.
"""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright


def homepage_checks(browser, base_url):
    for width in (390, 1280):
        page = browser.new_page(viewport={"width": width, "height": 850})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base_url)
        page.locator('#languageWelcome button[value="en"]').click()
        expect(page.locator("#homeView")).to_be_visible()
        expect(page.locator(".workspace-nav")).to_be_hidden()
        expect(page.locator('.up-masthead [data-i18n="hackathonBadge"], #openSimulatorBtn, #openDrawerBtn')).to_have_count(0)
        expect(page.locator("#langSelect")).to_be_visible()
        expect(page.locator("#portalHeading")).to_be_visible()
        expect(page.locator(".portal-header #portalHeading")).to_be_visible()
        expect(page.locator(".portal-header #langSelect")).to_be_visible()
        expect(page.locator("[data-theme-toggle],#homeStartDirectBtn,#bandSchemeSearchInput")).to_have_count(0)
        page.evaluate("localStorage.setItem('esathi_theme','light')")
        page.reload()
        expect(page.locator("body")).to_have_class(re.compile(r"\bdark-mode\b"))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for selector in ("#schemesCarouselDots", "#showcaseDots"):
            dot = page.locator(selector + " button").nth(1)
            dot.click()
            active = page.locator(selector + " button.active")
            expect(active).to_have_attribute("aria-current", "true")
            assert active.evaluate("d => parseFloat(getComputedStyle(d,'::before').height)") <= 8
        for action in ("#schemeDetailCheckEligBtn", "#schemeDetailFamilyBtn", "#schemeDetailAskSathiBtn"):
            page.locator(".home-cat-card").nth(1).click()
            expect(page.locator("#schemeDetailModal a")).to_have_count(0)
            page.locator(action).click()
            expect(page.locator("#gateFamilyId")).to_be_visible()
            expect(page.locator("#gateScheme")).to_contain_text("Widow")
            expect(page.locator("#citizenMode")).to_have_attribute("aria-pressed","true")
            page.go_back()
            expect(page.locator("#homeView")).to_be_visible()
        expect(page.locator(".workspace-nav")).to_be_hidden()
        page.locator("#homeStartFamilyBtn").click()
        expect(page.locator("#gateFamilyId")).to_be_visible()
        assert not errors, errors
        page.close()


def enter(page, base_url, member, *, household="881942", digital=False):
    page.goto(base_url)
    page.locator('#languageWelcome button[value="en"]').click()
    expect(page.locator("#homeView")).to_be_visible()
    assert page.locator("#heroSearchInput").evaluate("(input) => getComputedStyle(input.form).display") == "flex"
    if member == 2:
        page.locator("#homeStartFamilyBtn").click()
        page.locator("#gateFamilyId").fill(f"UP-FID-2026-{household}")
        page.locator("#gateSend").click()
    else:
        page.locator("#heroSearchInput").fill(f"UP-FID-2026-{household}")
        page.locator("#heroSearchInput").press("Enter")
    hint = page.locator("#gateHint")
    expect(hint).to_contain_text(re.compile(r"\d{6}"))
    page.locator("#gateOtp").fill(re.search(r"\d{6}", hint.inner_text()).group())
    page.locator("#gateVerify").click()
    page.locator("#gateMember").select_option(f"UP-M-{household}-{member}")
    if digital:
        with page.expect_popup() as popup:
            page.locator("#gateConnect").click()
        gateway = popup.value
        gateway.locator("#otp").fill(re.search(r"\d{6}", gateway.locator("#hint").inner_text()).group())
        for slot in ("id_card", "income_cert", "bank_passbook"):
            gateway.locator(f'input[value="{slot}"]').check()
        gateway.locator("#approve").click()
        expect(page.locator("#gateConnected")).to_be_visible()
    else:
        page.locator("#gateSkip").click()
    page.locator("#gateContinue").click()
    expect(page.locator("#verifiedWorkspace")).to_be_visible()


def ask(page, question):
    page.locator("#civicQuery").fill(question)
    with page.expect_response(lambda r: r.url.endswith("/api/copilot/message")) as event:
        page.locator("#civicComposer button[type=submit]").click()
    expect(page.locator("#civicThread")).not_to_have_attribute("aria-busy", "true")
    return event.value.json()


def streamed_audit(response):
    events = [json.loads(line) for line in response.text().splitlines()]
    assert not any("error" in e for e in events), events[-1].get("error")
    assert {"queued", "preflight", "ocr", "rules", "finish"} <= {e.get("stage") for e in events}
    counts = [e["done"] for e in events if "done" in e]
    assert counts == sorted(counts) and counts[-1] > counts[0]
    return events[-1]["result"]["audit_result"]


def citizen_checks(browser, base_url):
    page = browser.new_page()
    enter(page, base_url, 3)
    select = page.locator("#civicNextScheme")
    select.select_option("up_post_matric_obc")
    page.locator("#civicNextAction").click()
    expect(page.locator('input[name="slot_caste_cert"]')).to_be_visible()
    select.select_option("up_kanya_sumangala")
    expect(page.locator("#civicThread form")).to_be_visible()
    expect(page.locator('input[name="slot_caste_cert"]')).to_have_count(0)
    expect(page.locator("#civicThread .bot-card").last).to_contain_text("Kanya Sumangala")
    select.select_option("")
    expect(page.locator("#civicThread form")).to_have_count(0)
    ask(page, "Hello")
    page.locator("#operatorMode").click()
    page.locator("#citizenMode").click()
    expect(page.locator("#verifiedWorkspace")).to_be_visible()
    expect(page.locator(".user-turn")).to_have_text("Hello")
    page.locator("#langSelect").select_option("hi")
    expect(page.locator("#civicThread .bot-card").first).to_contain_text("आप क्या जानना चाहेंगे")
    expect(page.locator("#civicThread .bot-card").first).to_contain_text("कागज़ आवश्यक")
    expect(page.locator(".user-turn")).to_have_text("Hello")
    page.locator("#fontIncBtn").click()
    page.reload()
    expect(page.locator("html")).to_have_css("font-size", "16px")
    expect(page.locator("#verifiedWorkspace")).to_be_visible()
    page.close()


def history_checks(browser, base_url):
    source = browser.new_page()
    enter(source, base_url, 1)
    ask(source, "Thanks")
    source.locator("#historySave").click()
    code = source.locator("#historyKey")
    expect(code).to_be_visible()
    recovery = code.input_value()
    source.close()
    page = browser.new_page()
    enter(page, base_url, 1)
    reply = ask(page, "What documents do I need for Old Age Pension?")
    assert reply["topic_scheme_id"] == "up_old_age_pension"
    followup = ask(page, "Can I use a cancelled cheque instead of a passbook?")
    assert followup["topic_scheme_id"] == "up_old_age_pension"
    page.locator("#chatContinue").click()
    page.locator("#historyCode").fill(recovery)
    resume = page.locator("#historyResume button")
    page.once("dialog", lambda dialog: dialog.dismiss())
    resume.click()
    expect(page.locator(".user-turn")).to_have_count(2)
    page.once("dialog", lambda dialog: dialog.accept())
    resume.click()
    expect(page.locator(".user-turn")).to_have_text(["Thanks"])
    expect(page.locator("#chatTitles button")).to_have_count(2)
    page.locator("#chatTitles button:not([aria-current])").click()
    expect(page.locator(".user-turn")).to_have_count(2)
    page.close()


def next_action_checks(browser, base_url):
    page = browser.new_page(viewport={"width": 390, "height": 844})
    enter(page, base_url, 1, household="410285", digital=True)
    card = page.locator("#civicNextSteps")
    expect(card).to_contain_text("The required records are available")
    records = card.locator("#nextReadyRecords")
    records.locator("summary").click()
    expect(records.locator("li")).to_have_count(3)
    records.locator("summary").click()
    assert card.bounding_box()["y"] + card.bounding_box()["height"] <= page.locator(".civic-chat").bounding_box()["y"]
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.locator("#civicNextAction").click()
    link = page.locator("#nextPackDownload")
    expect(link).to_be_visible()
    with page.expect_download() as download:
        link.click()
    with ZipFile(download.value.path()) as pack:
        assert pack.testzip() is None and pack.namelist()
    page.close()


def document_correction_checks(browser, base_url):
    page = browser.new_page(viewport={"width": 390, "height": 844})
    enter(page, base_url, 2)
    card = page.locator("#civicNextSteps")
    expect(card).to_contain_text("Next step for Ramesh Kumar")
    expect(card).to_contain_text("6 documents still needed")
    page.locator("#civicNextAction").click()
    expect(page.locator('input[name="slot_id_card"]')).to_be_focused()
    specimen = Path(__file__).resolve().parents[1] / "frontend" / "specimens" / "ramesh_valid"
    inputs = page.locator('#documentInputs input[type="file"]')
    for field, image in zip(inputs.all()[:5], sorted(specimen.glob("*.jpg"))[:5], strict=True):
        field.set_input_files(image)
    expect(card).to_contain_text("One document still needed")
    expect(page.locator("#civicNextAction")).to_contain_text("Passbook")
    page.locator("#civicThread details").filter(has=page.get_by_role("button", name="Load Blurry Fail Specimen", exact=True, include_hidden=True)).locator("summary").click()
    with page.expect_response(lambda r: r.url.endswith("/api/audit"), timeout=360000) as first:
        page.get_by_role("button", name="Load Blurry Fail Specimen", exact=True).click()
    audit = streamed_audit(first.value)
    assert any(c["rule_id"] == "BLURRY_IMAGE" and c["affected_slots"] == ["income_cert"] for c in audit["document_checks"])
    issue = page.locator('.document-issue[data-slot="income_cert"]')
    expect(issue).to_contain_text("brighter light")
    expect(page.locator("#documentInputs .selected-file")).to_have_count(6)
    recheck = page.get_by_role("button", name="Recheck documents", exact=True)
    expect(recheck).to_be_disabled()
    with page.expect_file_chooser() as picker:
        issue.get_by_role("button", name=re.compile("Retake photo")).click()
    picker.value.set_files(specimen / "02_income_cert_VALID.jpg")
    expect(issue).to_contain_text("02_income_cert_VALID.jpg")
    expect(recheck).to_be_enabled()
    with page.expect_response(lambda r: r.url.endswith("/api/audit"), timeout=360000) as second:
        recheck.click()
    result = streamed_audit(second.value)
    assert result["overall_status"] == "APPLICATION_READY", result["document_checks"]
    expect(page.locator("#nextPackDownload")).to_be_visible()
    page.close()


def release_checks(browser, base_url, output=None):
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.add_init_script("""window.SpeechRecognition=class {
      constructor(){ window.testMic=this; }
      start(){ this.onstart(); }
      stop(){ this.onend(); }
      abort(){ this.onend(); }
    }""")
    enter(page, base_url, 2)
    expect(page.locator(".scheme-carousel-card .scheme-photo")).to_have_count(11)
    assert page.request.get(base_url+"/static/scheme-atlas.webp").headers["content-type"] == "image/webp"
    page.locator("#civicMic").click()
    expect(page.locator("#citizenListening")).to_be_visible()
    page.evaluate("testMic.onresult({results:[[{transcript:'my'}]]})")
    expect(page.locator("#citizenListening output")).to_have_text("my")
    page.evaluate("testMic.onresult({results:[[{transcript:'my family'}],[{transcript:'needs help'}]]})")
    expect(page.locator("#civicQuery")).to_have_value("my family needs help")
    assert page.evaluate("testMic.interimResults")
    page.locator("#civicMic").click()
    expect(page.locator("#citizenListening")).to_be_hidden()
    page.locator("#civicNextAction").click()
    sample = Path(__file__).resolve().parents[1]/"frontend/specimens/ramesh_valid/02_income_cert_VALID.jpg"
    page.locator('input[name="slot_income_cert"]').set_input_files(sample)
    page.locator("#civicThread").get_by_role("button",name="Saved documents").click()
    page.locator("#folderCreate").click()
    expect(page.locator("#folderSave")).to_be_visible()
    code = page.locator("#folderCode").input_value()
    page.locator("#folderSave").click()
    expect(page.locator("#folderList li")).to_have_count(1)
    page.close()
    page = browser.new_page()
    enter(page, base_url, 2)
    page.locator("#civicNextAction").click()
    page.locator("#documentLibrary").click()
    page.locator("#folderCode").fill(code)
    page.locator("#folderOpen").click()
    page.get_by_role("button",name="Use in this application").click()
    expect(page.locator('[data-slot="income_cert"] .selected-file')).to_have_text("income_cert.jpg")
    page.close()

    page = browser.new_page(viewport={"width": 1120, "height": 840})
    enter(page, base_url, 1, household="410285", digital=True)
    page.locator("#civicNextAction").click()
    filing = page.get_by_role("link", name="Review submission form")
    expect(filing).to_be_visible()
    if output:
        output.mkdir(parents=True, exist_ok=True)
        app_link = page.locator('a[href*="/api/pdf/application"]').first.get_attribute("href")
        receipt_link = page.locator('a[href*="/api/pdf/receipt"]').first.get_attribute("href")
        for name, href in (("application",app_link),("receipt",receipt_link)):
            response = page.request.get(base_url+href)
            assert response.ok
            (output/(name+".pdf")).write_bytes(response.body())
    with page.expect_popup() as opened:
        filing.click()
    form = opened.value
    expect(form.locator("#sections section").first).to_be_visible()
    expect(form.locator("#official")).to_have_attribute("href",re.compile(r"^https://sspy-up\.gov\.in/"))
    assert any(field.input_value() for field in form.locator("#sections input[readonly]").all())
    if output:
        form.screenshot(path=output/"filing-desktop.png")
    form.set_viewport_size({"width":390,"height":844})
    assert form.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if output:
        form.screenshot(path=output/"filing-phone.png")
    form.locator("#confirm").check()
    form.locator("#submit").click()
    expect(form.locator("#reference")).to_have_text(re.compile(r"DEMO-[0-9A-F]+"))
    reference = form.locator("#reference").inner_text()
    form.reload()
    expect(form.locator("#reference")).to_have_text(reference)
    form.goto(form.url.replace("lang=en", "lang=ur"))
    expect(form.locator("html")).to_have_attribute("dir", "rtl")
    expect(form.locator("#receipt h2")).to_have_text("مشق کی درخواست جمع ہو گئی")
    expect(form.locator("#reference")).to_have_text(reference)
    form.close()
    page.close()


def simulator_checks(page):
    endpoint = "/api/simulate-eligibility"
    page.locator("#civicPolicy").click()
    grid = page.locator("#simSchemesGrid")
    expect(grid.locator(":scope > div").first).to_be_visible()
    for preset, amount, passed in [("rural_oap_pass", 46080, True), ("rural_oap_fail", 46081, False)]:
        with page.expect_response(lambda r: r.url.endswith(endpoint) and r.request.post_data_json["annual_income_inr"] == amount) as response:
            page.locator(f'button[onclick*="{preset}"]').click()
        pension = next(s for s in response.value.json()["schemes"] if s["scheme_id"] == "up_old_age_pension")
        assert pension["eligible"] is passed

    held = []

    def delay_earlier(route):
        if route.request.post_data_json.get("accident_days_ago") == 75:
            held.append(route)
        else:
            route.continue_()

    page.route("**" + endpoint, delay_earlier)
    page.locator('button[onclick*="krishak_75"]').click()
    with page.expect_response(lambda r: r.url.endswith(endpoint) and r.request.post_data_json["accident_days_ago"] == 76) as result:
        page.locator('button[onclick*="krishak_76"]').click()
    idx = next(i for i, row in enumerate(result.value.json()["schemes"]) if row["scheme_id"] == "up_krishak_durghatna")
    card = grid.locator(":scope > div").nth(idx)
    expect(card).to_contain_text("BLOCKED")
    with page.expect_request_finished(lambda req: req.url.endswith(endpoint) and req.post_data_json["accident_days_ago"] == 75):
        held[0].fulfill(response=held[0].fetch())
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    expect(card).to_contain_text("BLOCKED")
    expect(page.locator("#simAccidentDays")).to_have_value("76")
    page.locator("#closeSimulatorBtn").click()


def operator_checks(browser, base_url, audit_specimens=False):
    page = browser.new_page()
    enter(page, base_url, 1)
    simulator_checks(page)
    page.locator("#operatorMode").click()
    family = page.request.get(base_url + "/api/family/UP-FID-2026-881942").json()["data"]
    page.locator("#familyIdInput").fill(family["ration_card_no"])
    page.locator("#lookupFamilyBtn").click()
    expect(page.locator("#familyVerifiedMsg")).to_contain_text(family["household_head"])
    expect(page.locator("#membersTableBody tr")).to_have_count(len(family["members"]))
    page.locator("#backToHomeBtn").click()
    search = page.locator("#heroSearchInput")
    search.fill("No matching scheme here")
    search.press("Enter")
    expect(page.locator("#heroSearchStatus")).to_contain_text("No matching scheme")
    expect(search).to_have_value("No matching scheme here")
    page.locator("#homeStartFamilyBtn").click()
    page.locator("#operatorMode").click()
    page.locator("#btnDirectMode").click()
    expect(page.locator("#stepSection2")).to_be_visible()
    page.reload()
    expect(page.locator("#stepSection2")).to_be_visible()
    page.route("**/api/audit", lambda route: route.abort("internetdisconnected"))
    page.locator("#btnJuryValidObc").click()
    expect(page.locator("#jurySandboxStatus")).to_contain_text("retry", timeout=30000)
    expect(page.locator("#auditErrorContainer")).to_be_visible()
    expect(page.locator("#runAuditBtn")).to_be_enabled()
    if audit_specimens:
        page.unroute("**/api/audit")
        for button in ("#runAuditBtn", "#btnJuryWidow"):
            with page.expect_response(lambda r: r.url.endswith("/api/audit"), timeout=360000) as audited:
                page.locator(button).click()
            result = streamed_audit(audited.value)
            assert (result["overall_status"], result["readiness_score"]) == ("APPLICATION_READY", 100), result["document_checks"]
            expect(page.locator("#stepTab3")).to_be_enabled()
            page.locator("#stepTab3").click()
            with page.expect_popup() as opened:
                page.locator("#manualFilingLink").click()
            form = opened.value
            expect(form.locator("#sections section").first).to_be_visible()
            expected_scheme = "up_post_matric_obc" if button == "#runAuditBtn" else "up_widow_pension"
            assert urlparse(form.url).path == "/filing/" + expected_scheme
            form.close()
            page.locator("#stepTab2").click()
            expect(page.locator("#jurySandboxStatus")).not_to_contain_text("retry")
            print(f"[PASS] {button}: ready for review at 100/100", flush=True)
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url")
    parser.add_argument("--review-dir", type=Path, help="Write local synthetic PDF and layout previews.")
    parser.add_argument("--audit-specimens", action="store_true", help="Run real OCR for both operator demo kits.")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    if urlparse(base).hostname not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("Use a disposable localhost instance.")
    with sync_playwright() as p:
        expect.set_options(timeout=20000)
        chrome = p.chromium.launch(channel="chrome")
        for check in (homepage_checks, citizen_checks, history_checks, next_action_checks):
            check(chrome, base)
            print(f"[PASS] {check.__name__}", flush=True)
        operator_checks(chrome, base, args.audit_specimens)
        print("[PASS] operator_checks", flush=True)
        release_checks(chrome, base, args.review_dir)
        print("[PASS] release_checks", flush=True)
        if args.audit_specimens:
            document_correction_checks(chrome, base)
            print("[PASS] document_correction_checks", flush=True)
        chrome.close()
