"""Run against an isolated localhost instance with a disposable chat database.

Usage: python scripts/verify_ui_regressions.py http://127.0.0.1:8032
Requires Playwright and local Chrome on the test machine.
"""
import argparse
import re
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


def enter(page, base_url, member):
    page.goto(base_url)
    page.locator('#languageWelcome button[value="en"]').click()
    page.locator("#gateFamilyId").fill("UP-FID-2026-881942")
    page.locator("#gateSend").click()
    hint = page.locator("#gateHint")
    expect(hint).to_contain_text(re.compile(r"\d{6}"))
    page.locator("#gateOtp").fill(re.search(r"\d{6}", hint.inner_text()).group())
    page.locator("#gateVerify").click()
    page.locator("#gateMember").select_option(f"UP-M-881942-{member}")
    page.locator("#gateSkip").click()
    page.locator("#gateContinue").click()
    expect(page.locator("#verifiedWorkspace")).to_be_visible()


def ask(page, question):
    page.locator("#civicQuery").fill(question)
    with page.expect_response(lambda r: r.url.endswith("/api/copilot/message")) as event:
        page.locator("#civicComposer button[type=submit]").click()
    expect(page.locator("#civicThread")).not_to_have_attribute("aria-busy", "true")
    return event.value.json()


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
    expect(page.locator("#civicThread .bot-card").first).to_contain_text("ट्रैक")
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
    page.locator("#homeStartDirectBtn").click()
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
            result = audited.value.json()["audit_result"]
            assert (result["overall_status"], result["readiness_score"]) == ("APPLICATION_READY", 100), result["document_checks"]
            expect(page.locator("#stepTab3")).to_be_enabled()
            expect(page.locator("#jurySandboxStatus")).not_to_contain_text("retry")
            print(f"[PASS] {button}: ready for review at 100/100", flush=True)
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url")
    parser.add_argument("--audit-specimens", action="store_true", help="Run real OCR for both operator demo kits.")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    if urlparse(base).hostname not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("Use a disposable localhost instance.")
    with sync_playwright() as p:
        expect.set_options(timeout=20000)
        chrome = p.chromium.launch(channel="chrome")
        for check in (citizen_checks, history_checks):
            check(chrome, base)
            print(f"[PASS] {check.__name__}", flush=True)
        operator_checks(chrome, base, args.audit_specimens)
        print("[PASS] operator_checks", flush=True)
        chrome.close()
