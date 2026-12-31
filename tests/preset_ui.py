"""Browser integration with a temporary 0.7-shaped project. No audio or physical devices."""

import os, json, tempfile
from contextlib import ExitStack
from isolated_studio import isolated_studio
from pathlib import Path
from playwright.sync_api import sync_playwright

from app import PRESET_KEYS, BASE
from copy import deepcopy

with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    cfg = deepcopy(BASE)
    cfg["audio"]["sendspin"] = False
    o = cfg["outputs"][0]
    o.pop("style")
    o.update(effect="energy", pixels=180, flip=True, brightness=0.35)
    o["device"]["segments"] = "1-90,180-91"
    cfg["presets"]["Old Energy"] = {k: o[k] for k in PRESET_KEYS if k != "style"}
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
        page.set_default_timeout(4000)
        page.goto(url)
        page.wait_for_selector(".card")

    def finish():
        page.close()
        server.close()

    def click(sel):
        page.locator(sel).first.click()

    def config():
        return page.request.get(url + "api/state").json()["config"]

    def rec(label):
        return page.get_by_role("button", name=label, exact=True).first

    def wait(label):
        page.get_by_text(label, exact=True).first.wait_for()

    def name(value):
        page.fill("#presetName", value)
        click("#store")

    try:
        start()
        old = config()["outputs"][0]
        assert old["effect"] == "energy" and old["pixels"] == 180 and not old["host"]
        page.locator("#filters").get_by_text("Matrix",exact=True).click()
        assert page.locator(".card .matrix").count() == 14
        click('[data-effect="grid_harbour"]')
        page.wait_for_function(
            "document.getElementById('shape').textContent.includes('32 × 16')"
        )
        page.click("#choose-geometry")
        page.locator('#choiceItems [data-value="' + "tall" + '"]').click()
        page.wait_for_function(
            "document.getElementById('shape').textContent.includes('16 × 32')"
        )
        page.click("#choose-geometry")
        page.locator('#choiceItems [data-value="' + "device" + '"]').click()
        wait("Strip version")
        page.click("#choose-geometry")
        page.locator('#choiceItems [data-value="' + "auto" + '"]').click()
        click("#advancedToggle")
        blocks = page.get_by_label("Night Harbour · Buildings value", exact=True)
        blocks.fill("5")
        blocks.press("Enter")
        page.locator("#groupRail").get_by_text("Lens & texture",exact=True).click()
        page.get_by_role("button", name="Lens · Projection ·").click()
        page.locator('#choiceItems [data-value="kaleido"]').click()
        click("#openSave")
        name("Late night")
        rec("Load Late night").wait_for()
        expected = config()["presets"]["Late night"]
        assert (
            expected["details"]["blocks"] == 5
            and expected["style"]["projection"] == "kaleido"
        )
        assert (
            expected["brightness"] == 0.35
            and "device" not in expected
            and "rows" not in expected
        )
        assert config()["outputs"][0] == old
        name("Late night")
        click("#dismiss")
        assert config()["presets"]["Late night"] == expected
        page.uncheck("#withLight")
        name("Late night")
        click("#acceptChoice")
        page.wait_for_function(
            "!document.querySelector('#presets .presetItem small').textContent.includes('%')"
        )
        assert "brightness" not in config()["presets"]["Late night"]
        rec("Manage Late night").click()
        rec("Rename Late night").click()
        page.fill("#renameField", "Blue room")
        click("#acceptChoice")
        rec("Manage Blue room").click()
        rec("Duplicate Blue room").click()
        click("#acceptChoice")
        rec("Manage Blue room copy").click()
        rec("Delete Blue room copy").click()
        click("#acceptChoice")
        rec("Manage Blue room copy").wait_for(state="detached")
        assert len(config()["presets"]) == 2
        page.check("#withLight")
        name("Keep level")
        rec("Load Keep level").wait_for()
        page.fill("#presetQuery", "level")
        assert page.locator(".presetItem").count() == 1
        page.fill("#presetQuery", "")
        assert page.locator("#export,#import,#loadFile").count()==0
        assert page.locator("#openWorkshop").is_visible()
        kept=config()["presets"]
        assert config()["outputs"][0] == old
        finish()
        start()
        assert kept == config()["presets"]
        click("[data-tab=saved]")
        rec("Load Keep level").click()
        assert page.locator("#name").text_content() == "Night Harbour"
        assert config()["outputs"][0] == old
        click("#apply")
        page.wait_for_selector("#apply:disabled")
        new = config()["outputs"][0]
        assert all(new[k] == v for k, v in expected.items())
        assert all(
            new[k] == old[k]
            for k in (
                "id",
                "host",
                "device",
                "enabled",
                "rows",
                "pixels",
                "mode",
                "fps",
            )
        )
        assert json.loads(saved.read_text())["outputs"][0] == new
        for w in (320, 390, 680, 728, 1104, 1440):
            page.set_viewport_size({"width": w, "height": 830})
            click("[data-tab=saved]")
            page.locator("#starterLibrary").evaluate("(e)=>e.open=true")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), w
            assert page.locator("#starterList button").count() == 10
            click("#starterList button")
            assert page.locator("#name").text_content() == "Wet Ink"
            page.wait_for_function(
                "document.getElementById('shape').textContent.includes('180 LEDs')"
            )
            click("[data-view=ring]")
            assert page.locator("#expand svg").is_visible(), (w, "hidden expand icon")
            click("#expand")
            assert page.locator("body").get_attribute("class").find("large") >= 0
            page.keyboard.press("Escape")
            click("#browse")
            page.locator("#filters").get_by_text("Matrix",exact=True).click()
            click("[data-effect=grid_harbour]")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), w
        assert not errors, errors
        print(
            "Preset create/replace/cancel/rename/duplicate/delete/filter, Creator shortcut, process restart, recall, apply, physical isolation and six widths passed."
        )
    finally:
        browser.close()
        server.close()
