"""Exercise Creator's in-page guide with a private project and disabled LEDs."""

import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, engine


async def check_guide(page):
    q = page.locator
    await page.wait_for_selector(".card")
    await page.click('[data-page="creator"]')
    guide = q("#creator details#crGuide")
    summary = guide.locator(":scope > summary")
    jump = q("#crGuideLink")
    back = q("#crBack")
    await expect(summary).to_contain_text("How to use Creator")
    await expect(jump).to_contain_text("How to")
    await expect(guide).to_have_js_property("open", False)
    await expect(back).to_be_hidden()
    assert await guide.evaluate("""el => el.getBoundingClientRect().top >=
          document.querySelector('#crInspector').getBoundingClientRect().bottom - 1""")
    await summary.focus()
    await page.keyboard.press("Enter")
    await expect(guide).to_have_js_property("open", True)
    await expect(back).to_be_visible()
    await page.keyboard.press("Space")
    await expect(guide).to_have_js_property("open", False)

    # A distinct draft, selection and control value expose accidental resets.
    await q("#crName").fill("My unsaved beams")
    selected = q('#crLanes [data-lane="1"]')
    await selected.click()
    await q('#crTabs [data-value="Motion"]').click()
    speed = q("#cr-speed")
    initial = await speed.input_value()
    await speed.fill("187")
    await expect(q("#crState")).to_have_text("Edited")

    for w, h in [
        (320, 640),
        (344, 882),
        (390, 844),
        (740, 360),
        (820, 980),
        (1440, 920),
    ]:
        await page.set_viewport_size({"width": w, "height": h})
        await jump.tap()
        await expect(guide).to_have_js_property("open", True)
        await expect(jump).to_have_attribute("aria-expanded", "true")
        await expect(summary).to_be_focused()
        await expect(summary).to_be_in_viewport()
        await expect(back).to_contain_text("Back to editor")
        for state in ("open", "expanded"):
            if state == "expanded":
                for item in await guide.locator("details").all():
                    if not await item.evaluate("el => el.open"):
                        await item.locator("summary").tap()
                    await expect(item.locator("p")).to_be_visible()
            overflow = await guide.evaluate("""el => [document.documentElement, el].map(
                    x => x.scrollWidth - x.clientWidth)""")
            assert max(overflow) <= 1, (w, state, overflow)
        await back.tap()
        await expect(guide).to_have_js_property("open", False)
        await expect(jump).to_have_attribute("aria-expanded", "false")
        await expect(q('#crTabs [data-value="Motion"]')).to_be_focused()
        await expect(q('#crTabs [data-value="Motion"]')).to_be_in_viewport()
        await expect(q("#creator")).to_be_visible()
        await expect(selected).to_have_attribute("aria-pressed", "true")
        await expect(speed).to_have_value("187")
        await expect(q("#crName")).to_have_value("My unsaved beams")
        await expect(q("#crState")).to_have_text("Edited")
        await expect(q("#ask")).to_be_hidden()

    # Opening help must not insert an entry in the design's undo history.
    await q('#creator [data-op="undo"]').click()
    await expect(speed).to_have_value(initial)
    await expect(q("#crName")).to_have_value("My unsaved beams")


async def run(root):
    cfg = deepcopy(engine.BASE)
    cfg["audio"]["sendspin"] = False
    cfg["outputs"][0].update(mode="rgbw", pixels=180, effect="energy", brightness=0.79)
    cfg["outputs"][0]["device"].update(hold_ms=10000)
    cfg["presets"]["Evening"] = deepcopy(next(iter(app.STARTERS.values())))
    path = root / "studio.json"
    path.write_text(json.dumps(cfg))
    client = app.SpinFX(root)
    await client.start()
    try:
        original = deepcopy(client.cfg)
        raw = path.read_bytes()
        assert all(not o["host"] and not o["enabled"] for o in original["outputs"])
        async with TestServer(
            app.application(client), host="127.0.0.1"
        ) as srv, async_playwright() as pw:
            browser = await pw.chromium.launch(
                executable_path=os.environ.get("SPINFX_CHROME"),
                args=["--disable-dev-shm-usage"],
            )
            try:
                page = await browser.new_page(has_touch=True)
                page.set_default_timeout(5000)
                errors = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                await page.goto(str(srv.make_url("/")))
                await check_guide(page)
                assert not errors, errors
                assert client.cfg == original and path.read_bytes() == raw
            finally:
                await browser.close()
    finally:
        await client.close()
    print(
        "Creator guide passed keyboard, open and return, draft isolation, undo, saved project and six widths."
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(run(Path(root)))
