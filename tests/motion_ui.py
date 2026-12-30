"""Browser integration with a temporary 0.7-shaped project. No audio or physical devices."""

import os, json, tempfile
from contextlib import ExitStack
from isolated_studio import isolated_studio
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

from app import PRESET_KEYS, BASE
from copy import deepcopy

with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    cfg = deepcopy(BASE)
    cfg["audio"]["sendspin"] = False
    o = cfg["outputs"][0]
    # Exercise migration from before layer recipes, focus and output protocols.
    for field in ("style", "focus", "composition", "protocol", "react_bands"):
        o.pop(field)
    o.update(effect="energy", pixels=180, flip=True, brightness=0.35)
    o["device"]["segments"] = "1-90,180-91"
    cfg["presets"]["Old Energy"] = {k: o[k] for k in PRESET_KEYS if k in o}
    cfg["revision"] = 3
    saved = Path(folder) / "studio.json"
    saved.write_text(json.dumps(cfg))
    server = ExitStack()
    browser = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
    errors = []

    def start():
        global page, url
        url, _ = server.enter_context(isolated_studio(folder=folder))
        page = browser.new_page(viewport={"width": 1100, "height": 900})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(10000)
        page.goto(url)
        page.wait_for_selector(".card")

    def click(sel):
        page.locator(sel).first.click()

    def config():
        return page.request.get(url + "api/state").json()["config"]

    def rec(label):
        return page.get_by_role("button", name=label, exact=True).first

    def wait(label):
        page.get_by_text(label, exact=True).first.wait_for()

    try:
        start()
        before = config()
        assert before["outputs"][0]["composition"] == {}
        assert before["outputs"][0]["protocol"] == "wled"
        assert before["presets"]["Old Energy"]["composition"] == {}
        page.locator("#awaiting").wait_for()
        rec("Diagnostics").click()
        wait("Full-strip red frames")
        wait("Main disconnects")
        wait("Stopped")
        live = (
            page.locator("#send .readout").filter(has_text="Live effect").locator("b")
        )
        expect(live).to_have_text("Energy")
        for width in [360, 412, 1024]:
            page.set_viewport_size({"width": width, "height": 916})
            assert page.evaluate(
                "document.documentElement.scrollWidth<=innerWidth"
            ), width
        updated = deepcopy(before)
        target = updated["outputs"][0]
        target.update(
            page.request.get(url + "api/state").json()["starters"]["Spectrum · Studio"]
        )
        assert page.request.post(url + "api/save", data=updated).ok
        page.locator("#outdated").wait_for(state="visible")
        expect(live).to_have_text("Spectrum", timeout=10000)
        assert config()["outputs"][0]["effect"] == "spectrum"
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        click("#syncTab")
        page.wait_for_selector(".card")
        page.locator("#outdated").wait_for(state="hidden")
        click("[data-tab=saved]")
        click("#starterLibrary summary")
        page.locator("#starterList button").filter(has_text="Energy · Smooth").click()
        assert config()["outputs"][0]["effect"] == "spectrum"
        click("#apply")
        page.locator("#apply:disabled").wait_for(state="attached")
        look = config()["outputs"][0]
        assert (
            look["effect"] == "energy"
            and look["finish"]["rise"] == 15
            and look["finish"]["trail"] == 25
        )
        assert look["sound"]["attack_ms"] == 10 and look["details"]["edge"] == 5
        for key in ("host", "id", "enabled", "pixels", "brightness", "device"):
            assert look[key] == before["outputs"][0][key]
        assert not errors, errors
        print(
            "OK. Tested current effect, stale-tab prompt, responsive diagnostics, both looks and output isolation."
        )
    finally:
        browser.close()
        server.close()
