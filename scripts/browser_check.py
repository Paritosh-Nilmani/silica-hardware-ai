"""Optional headless acceptance check against a clean, keyless demo on port 8501."""

import json
import os
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

captures = Path(
    os.environ.get("SILICA_CAPTURES", tempfile.mkdtemp(prefix="silica-browser-"))
)
captures.mkdir(exist_ok=True, parents=True)
print("Captures", captures)
with sync_playwright() as play:
    browser = play.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"), headless=True
    )
    page = browser.new_page(
        viewport={"width": 1440, "height": 900}, accept_downloads=True
    )
    errors = []
    page.on("requestfailed", lambda req: errors.append(req.failure))
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.set_default_timeout(5000)
    page.goto("http://127.0.0.1:8501")
    loc = page.locator

    def save(name):
        page.wait_for_timeout(200)
        page.screenshot(path=captures / f"{name}.png")

    def click(selector):
        loc(selector).first.click()

    def ask(q):
        loc("textarea").fill(q)
        loc("textarea").press("Enter")
        expect(loc(".busy")).to_be_hidden()

    def check(selector, value):
        expect(loc(selector).first).to_contain_text(value)

    def check_layout():
        expect(loc(".badge")).to_have_text("Sample data")
        expect(loc(".badge")).to_be_in_viewport()
        expect(loc(".busy")).to_be_hidden()
        # Include scrollable panels. Checking only the outer main could hide
        # controls or long tool identifiers clipped inside nested containers.
        overflow = loc("#silica").evaluate("""root => [...root.querySelectorAll(
            '.scroll,.content,header,.traceScroll,.receipt,.event,summary,.compose'
        )].filter(n=>n.clientWidth && n.scrollWidth>n.clientWidth+1)
          .map(n=>n.className || n.tagName)""")
        assert not overflow, (page.viewport_size, overflow)
        unnamed = loc("#silica").evaluate("""root => [...root.querySelectorAll(
            'button,select,textarea,summary'
        )].filter(n=>n.checkVisibility() && !n.getAttribute('aria-label') &&
           !n.innerText.trim()).map(n=>n.tagName)""")
        assert not unnamed, unnamed

    def keyboard_drawer(trigger, drawer, last):
        loc(trigger).focus()
        page.keyboard.press("Enter")
        expect(loc(drawer)).to_have_attribute("aria-modal", "true")
        close = loc(drawer + " [data-do=close]")
        expect(close).to_be_focused()
        if drawer == ".right":
            # The audit button precedes Close in the trace header.
            page.keyboard.press("Shift+Tab")
            expect(loc("[data-do=audit]")).to_be_focused()
        page.keyboard.press("Shift+Tab")
        expect(loc(last)).to_be_focused()
        page.keyboard.press("Tab")
        if drawer == ".right":
            expect(loc("[data-do=audit]")).to_be_focused()
            page.keyboard.press("Tab")
        expect(close).to_be_focused()
        page.keyboard.press("Escape")
        expect(loc(drawer)).to_be_hidden()
        expect(loc(trigger)).to_be_focused()

    try:
        check(".snapshot", "Atlas 14")
        page.wait_for_timeout(500)
        check(".receipt", "Workspace")
        save("overview")
        click('nav [aria-current="page"]')
        expect(loc("textarea")).to_be_enabled()
        expect(loc(".send")).to_be_disabled()
        click('[data-ask="0"]')
        check(".response", "48 GiB")
        check(".receipt", "Local rules")
        click(".raw summary")
        save("upgrade")
        ask("What about the GPU?")
        check(".turn:last-of-type", "Iris Xe")
        click('[data-turn="0"]')
        check(".traceScroll", "Memory topology")
        check(".traceContext", "Answer 1")
        click('.strip [data-page="1"]')
        check("h1", "System Overview")
        click('nav [data-page="0"]')
        check(".traceContext", "Answer 2")
        check(".traceScroll", "get_gpu_info")
        ask("run sudo dmidecode")
        check(".turn:last-of-type", "Request blocked")
        check(".traceScroll", "Policy rejection")
        print("chat, trace, unsafe check passed")
        click("[data-do=audit]")
        check("h1", "Security Audit")
        click("[data-do=audit]")
        expect(loc(".busy")).to_be_hidden()
        check(".content", "Policy rejection")
        click(".panel .event summary")
        save("audit")
        for i, title in enumerate(
            [
                "Hardware Assistant",
                "System Overview",
                "Memory & Upgrades",
                "Storage & Devices",
                "Security Audit",
                "Settings & Privacy",
            ]
        ):
            click(f'[data-page="{i}"]')
            check("h1", title)
            for width, height in [
                (1440, 900),
                (1081, 700),
                (820, 1180),
                (390, 844),
                (320, 568),
                (740, 320),
            ]:
                page.set_viewport_size({"width": width, "height": height})
                check_layout()
            page.set_viewport_size({"width": 1440, "height": 900})
            if i in [1, 2, 3]:
                click("[data-do=refresh]")
                check(".banner", "refreshed")
                click("[data-do=dismiss]")
                click(".finding summary")
                expect(loc(".finding pre").first).to_be_visible()
                if i == 2:
                    save("memory")
        click(".panel [data-do=clear]")
        check(".snapshot", "Atlas 14")
        print("all six views passed layout, control labels and sample checks")
        page.reload()
        check(".snapshot", "Atlas 14")
        click("[data-do=mode]")
        check("dialog", "Disabled")
        expect(page.get_by_role("dialog", name="Operating mode")).to_be_visible()
        click("dialog button")
        click("[data-do=sources]")
        expect(page.get_by_role("dialog", name="Tool availability")).to_be_visible()
        check("dialog", "get_gpu_info")
        page.keyboard.press("Escape")
        loc("#profile").select_option(label="Slate Air 13")
        check(".snapshot", "Slate Air")
        click('[data-ask="0"]')
        check(".response", "onboard")
        loc("#profile").select_option(label="Fieldbook 15")
        check(".snapshot", "Fieldbook")
        click('[data-ask="0"]')
        check(".response", "Permission denied")
        with page.expect_download() as download:
            click("[data-do=download]")
        payload = json.loads(download.value.path().read_text())
        assert (
            payload["sample"]
            and payload["profile"] == "Fieldbook 15"
            and "Permission denied" in str(payload)
        )
        print("sample profiles, sources and report passed")
        click("main [data-do=clear]")
        check(".snapshot", "Fieldbook 15")
        loc("#profile").select_option(label="Atlas 14")
        check(".snapshot", "Atlas 14")
        for w, h in [(1024, 768), (820, 1180), (320, 700), (390, 844)]:
            page.set_viewport_size({"width": w, "height": h})
            assert loc("#silica main").evaluate("m=>m.scrollWidth <= m.clientWidth")
            click("[data-do=trace]")
            expect(loc(".right")).to_be_visible()
            click(".right [data-do=close]")
            if w <= 820:
                click("[data-do=menu]")
                expect(loc(".left")).to_be_visible()
                click(".left [data-do=close]")
        save("mobile")
        ask("How much RAM is installed?")
        check(".response", "16 GiB")
        ask("Can I add another 16 GB RAM module?")
        check(".turn:last-of-type", "16 GiB + 16 GiB = 32 GiB")
        check(".turn:last-of-type", "Compatibility is unverified")
        check_layout()
        page.reload()
        check(".snapshot", "Atlas 14")
        keyboard_drawer("[data-do=menu]", ".left", '.left [data-page="5"]')
        keyboard_drawer("[data-do=trace]", ".right", "[data-do=download]")
        loc("textarea").fill("Is my SSD NVMe?")
        loc("textarea").press("Shift+Enter")
        expect(loc(".turn")).to_have_count(0)
        expect(loc(".send")).to_be_enabled()
        click(".send")
        check(".response", "NVMe")
        click(".evidenceLink")
        check(".traceContext", "Answer 1 · Sample data")
        expect(loc(".right [data-do=close]")).to_be_focused()
        page.keyboard.press("Escape")
        expect(loc(".evidenceLink")).to_be_focused()
        click("[data-do=menu]")
        click("[data-do=mode]")
        page.keyboard.press("Escape")
        expect(loc(".left")).to_be_visible()
        click('nav [data-page="2"]')
        check("h1", "Memory & Upgrades")
        check_layout()
        click("[data-do=menu]")
        click('nav [data-page="0"]')
        check(".response", "NVMe")
        click(".formFoot [data-page]")
        check("h1", "Settings & Privacy")
        check(".panel", "only engine configured")
        check(".connection", "Gemini is off")
        expect(loc("[data-do=probe]")).to_have_count(0)
        expect(loc("#engine")).to_have_count(0)
        assert not errors, errors
        print("mobile drawers, reset, narrow layout and reload passed")
    except Exception:
        print(errors)
        save("debug")
        raise
    finally:
        browser.close()
