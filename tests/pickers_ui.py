"""Exercise the real Studio controls using touch and a keyboard, without hardware."""

import asyncio, os, json, sys, tempfile
from pathlib import Path
from copy import deepcopy
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, engine


async def test(data):
    cfg = deepcopy(engine.BASE)
    cfg["audio"]["sendspin"] = False
    o = cfg["outputs"][0]
    o.update(name="Dig-Quad-V3", mode="rgbw", pixels=180, effect="mix_aftershock")
    o["device"]["hold_ms"] = 10000
    cfg["outputs"].append(
        dict(
            deepcopy(o),
            id="two",
            name="Other room with an extra long output name",
            rows=10,
        )
    )
    (data / "studio.json").write_text(json.dumps(cfg))
    studio = app.SpinFX(data)
    await studio.start()
    try:
        async with TestServer(
            app.application(studio), host="127.0.0.1"
        ) as server, async_playwright() as pw:
            b = await pw.chromium.launch(executable_path=os.getenv("SPINFX_CHROME"))
            p = await b.new_page(viewport=dict(width=344, height=862), has_touch=True)
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.set_default_timeout(6500)
            q = p.locator

            async def snapshot(name):
                if os.getenv("SPINFX_SHOTS"):
                    await p.screenshot(
                        path=os.getenv("SPINFX_SHOTS") + "/" + name + ".png"
                    )

            async def size():
                assert await p.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                )
                assert not await p.evaluate(
                    """() => [...document.querySelectorAll('.choiceTrigger:enabled, #resetMovements, #choiceItems button')].filter(el=>el.offsetWidth && !el.hidden).some(el=>el.getBoundingClientRect().width < 43.9 || el.getBoundingClientRect().height < 39.9)"""
                )
                assert await q("select:visible").count() == 0
                if await q("#choiceSheet").is_visible():
                    assert await q("#choiceSheet").evaluate(
                        "n=>n.getBoundingClientRect().bottom<=innerHeight+1 && n.getBoundingClientRect().top>=-1 && n.scrollWidth<=n.clientWidth+1"
                    )

            await p.goto(str(server.make_url("/")))
            await q("#choose-target").wait_for()
            await p.tap("#choose-target")
            await p.tap("#choiceItems [data-value=two]")
            await expect(q("#target")).to_have_value("two")
            await p.tap("#choose-target")
            await p.tap("#choiceItems [data-value=main]")
            await expect(q("#target")).to_have_value("main")
            await expect(q("#source")).to_have_count(0)
            for w, h in (
                (320, 680),
                (344, 882),
                (390, 844),
                (690, 730),
                (740, 360),
                (768, 908),
                (1024, 672),
                (1366, 891),
            ):
                await p.set_viewport_size(dict(width=w, height=h))
                await size()
                for name in ("geometry", "scheme", "order"):
                    await p.tap("#choose-" + name)
                    await expect(q("#choiceSheet")).to_be_visible()
                    await size()
                    if w in (344, 1366) and name != "order":
                        await snapshot(name + str(w))
                    await p.keyboard.press("Escape")
                    await expect(q("#choiceSheet")).to_be_hidden()
                    await expect(q("#choose-" + name)).to_be_focused()
                assert not await q("#apply").is_enabled()
            await p.set_viewport_size(dict(width=344, height=880))
            await p.tap("#choose-scheme")
            initial_y = (await q("#choiceFind").bounding_box())["y"]
            await p.fill("#choiceFind", "unmatched")
            await expect(q("#choiceEmpty")).to_be_visible()
            assert abs((await q("#choiceFind").bounding_box())["y"] - initial_y) <= 1
            await p.fill("#choiceFind", "glac")
            assert abs((await q("#choiceFind").bounding_box())["y"] - initial_y) <= 1
            await p.keyboard.press("Enter")
            await expect(q("#scheme")).to_have_value("Glacier")
            await expect(q("#choose-scheme")).to_have_text("Glacier")
            await p.tap("#choose-scheme")
            await p.keyboard.press("Home")
            await p.keyboard.press("ArrowRight")
            await p.keyboard.press("Enter")
            await expect(q("#scheme")).to_have_value("Radio City")
            await p.tap("#undo")
            await expect(q("#choose-scheme")).to_contain_text("Afterglow")
            await p.tap("#bandJump")
            await expect(q("#roleMap, #roleRows, #routeAll")).to_have_count(0)
            await p.tap("#advancedToggle")
            await p.tap("#groupRail button.advSpecific")
            await p.tap("#movementInputs > summary")
            await expect(q("#movementInputs .movementRow")).to_have_count(4)
            await expect(q("#movement-0")).to_have_value("k")
            opener = q("#choose-movement-0")
            await opener.tap()
            await expect(q("#choiceItems [data-value]")).to_have_count(10)
            await size()
            await p.keyboard.press("Escape")
            await expect(opener).to_be_focused()
            await expect(q("#movement-0")).to_have_value("k")
            await opener.press("Enter")
            await p.keyboard.press("Home")
            await p.keyboard.press("ArrowRight")
            await p.keyboard.press("ArrowRight")
            await expect(q('#choiceItems [data-value="2"]')).to_be_focused()
            await p.keyboard.press("Enter")
            await expect(q("#choiceSheet")).to_be_hidden()
            await expect(q("#movement-0")).to_have_value("2")
            await expect(opener).to_contain_text("Bass")
            await expect(q("#movement-1")).to_have_value("b")
            await expect(q("#name")).to_have_text("Aftershock")
            await expect(q("#bandSummary")).to_have_text("4 bands")
            await size()
            await snapshot("route")
            await p.tap("#resetMovements")
            await expect(q("#movement-0")).to_have_value("k")
            await p.locator("#groupRail").get_by_text("Motion & modulation",exact=True).tap()
            await p.tap("#advModulation")
            await p.get_by_role("button", name="Modulation 1 · Source ·").tap()
            await p.tap("#choiceItems [data-value=high]")
            await p.get_by_role(
                "button", name="Modulation 1 · Source · Treble"
            ).wait_for()
            await p.tap("#backToStudio")
            await expect(q("#mix")).to_be_visible()
            await p.tap('[data-tab="style"]')
            await p.tap("#choose-scheme")
            await p.tap("#choiceItems [data-value=Custom]")
            await expect(q("#sectionPicker")).to_have_value("Gradient editor")
            assert studio.cfg["outputs"] == cfg["outputs"] and not errors, errors
            await b.close()
            print(
                "Touch, keyboard, search, cancel, focus return, custom gradient, two outputs, movement routing and eight viewport sizes passed."
            )
    finally:
        await studio.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(test(Path(tmp)))
