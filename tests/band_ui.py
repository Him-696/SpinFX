"""Exercise a mixed 0.9.4 upgrade, live input, full catalogue and preset round trip."""

import asyncio, os, sys, json, tempfile
from pathlib import Path
from copy import deepcopy
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, engine


async def run(root):
    cfg = deepcopy(engine.BASE)
    cfg["audio"]["sendspin"] = False
    output = cfg["outputs"][0]
    output.update(
        effect="spin_triband", pixels=180, mode="rgbw", host="127.0.0.1", enabled=True
    )
    output["device"].update(hold_ms=10000)
    output.pop("react_bands")
    classic = {k: output[k] for k in app.PRESET_KEYS if k in output}
    energy = deepcopy(app.STARTERS["Energy · Smooth"])
    energy.pop("react_bands")
    cfg["presets"] = {"Former": classic, "Before smoothing": energy}
    (root / "studio.json").write_text(json.dumps(cfg))
    controller = app.SpinFX(root)
    assert not controller.cfg["outputs"][0]["enabled"]
    await controller.start()
    try:
        async with TestServer(
            app.application(controller), host="127.0.0.1"
        ) as srv, async_playwright() as pw:
            url = str(srv.make_url("/"))
            b = await pw.chromium.launch(
                executable_path=os.environ.get("SPINFX_CHROME")
            )
            page = await b.new_page(viewport={"width": 1200, "height": 900})
            page.set_default_timeout(4500)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            await page.goto(url)
            q = page.locator
            click = page.click
            await expect(q(".card")).to_have_count(86)
            await expect(q("#migration")).to_contain_text("Stopped outputs")
            await click("#dismissMigration")
            await expect(q("#monitorLabel")).to_have_text("Input preview")
            await expect(q("#source")).to_have_count(0)
            await expect(q("#awaiting")).to_be_visible()
            for e in engine.EFFECTS:
                await q("#filters").get_by_role(
                    "button",
                    name="Matrix" if e["layout"] == "matrix" else "LED strip",
                    exact=True,
                ).click()
                await click('[data-effect="' + e["id"] + '"]')
                await expect(q("#name")).to_have_text(e["name"])
                await click("#bandJump")
                await click('#bandSwitches [aria-label="Solo Bass"]')
                await click('#bandSwitches [data-mask="8"]')
                await expect(q("#bandSummary")).to_have_text("Bass + Treble")
                await expect(q("#mixers input:disabled")).to_have_count(2)
                await click('#bandSwitches [data-mask="15"]')
                await expect(q("#bandSummary")).to_have_text("4 bands")
                await expect(q("#mixers input:disabled")).to_have_count(0)
                assert not controller.cfg["outputs"][0]["enabled"]
            await expect(q("#monitorLabel")).to_have_text("Input preview")
            await q("#filters").get_by_role(
                "button", name="LED strip", exact=True
            ).click()
            await click('[data-effect="energy"]')
            await click('[data-tab="mix"]')
            await click('#bandSwitches [aria-label="Solo Kick"]')
            await click('#bandSwitches [data-mask="2"]')
            await click('#bandSwitches [data-mask="8"]')
            await expect(q("#bandSummary")).to_have_text("Kick + Bass + Treble")
            for width in (320, 360, 412, 712, 1024, 1440):
                await page.set_viewport_size({"width": width, "height": 910})
                assert await page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), width
                for index in (1, 2, 4, 8, 15):
                    box = await q(f'#bandSwitches [data-mask="{index}"]').bounding_box()
                    assert box and box["width"] >= 44 and box["height"] >= 36, box
                if width == 360 and os.getenv("SPINFX_TEST_IMAGE"):
                    await q("#mix").screenshot(path=os.environ["SPINFX_TEST_IMAGE"])
            await click('[data-tab="saved"]')
            await page.fill("#presetName", "Drums")
            await click("#store")
            await expect(q('[aria-label="Load Drums"]')).to_be_visible()
            assert controller.cfg["presets"]["Drums"]["react_bands"] == 11
            assert controller.cfg["outputs"][0]["react_bands"] == 15
            await page.reload()
            await expect(q("#migration")).to_be_hidden()
            await click('[data-tab="saved"]')
            await click('[aria-label="Load Drums"]')
            await expect(q("#bandSummary")).to_have_text("Kick + Bass + Treble")
            await click("#apply")
            await expect(q("#apply")).to_be_disabled()
            saved = controller.cfg["outputs"][0]
            assert saved["react_bands"] == 11 and not saved["enabled"]
            assert saved["device"]["hold_ms"] == 10000
            await click('[data-tab="saved"]')
            await expect(q("#loadFile")).to_have_count(0)
            await expect(q("#export")).to_have_count(0)
            assert controller.cfg["presets"]["Before smoothing"]["react_bands"]==15
            assert "Former" not in controller.cfg["presets"]
            await click('[data-tab="mix"]')
            await click("#unity")
            await expect(q("#bandSummary")).to_have_text("4 bands")
            await click("#undo")
            await expect(q("#bandSummary")).to_have_text("Kick + Bass + Treble")
            assert not errors, errors
            await b.close()
            print(
                "All cards, 6 screen widths, multi-band drafts, live monitor, presets, 10 s hold, legacy upgrade and inactive outputs passed."
            )
    finally:
        await controller.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(run(Path(root)))
