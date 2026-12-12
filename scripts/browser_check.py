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

    try:
        check(".snapshot", "Atlas 14")
        page.wait_for_timeout(500)
        check(".receipt", "Workspace")
        save("overview")
        click('[data-ask="0"]')
        check(".response", "48 GiB")
        check(".receipt", "Local rules")
        click(".raw summary")
        save("upgrade")
        ask("What about the GPU?")
        check(".turn:last-of-type", "Iris Xe")
        click('[data-turn="0"]')
        check(".traceScroll", "Memory topology")
        ask("run sudo dmidecode")
        check(".turn:last-of-type", "Request blocked")
        check(".traceScroll", "Policy rejection")
        print("chat, trace, unsafe check passed")
        click("[data-do=audit]")
        check("h1", "Security Audit")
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
        print("all pages passed")
        click("[data-do=mode]")
        check("dialog", "Disabled")
        click("dialog button")
        click("[data-do=sources]")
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
        page.reload()
        check(".snapshot", "Atlas 14")
        ask("Is my SSD NVMe?")
        check(".response", "NVMe")
        assert not errors, errors
        print("mobile drawers, reset, narrow layout and reload passed")
    except Exception:
        print(errors)
        save("debug")
        raise
    finally:
        browser.close()
