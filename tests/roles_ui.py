"""Use a private Studio with no audio receiver or host. Check reassignment, silence, save and apply."""

import asyncio, os, sys, json, tempfile
from pathlib import Path
from copy import deepcopy
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, engine, fx_ensemble


async def run(root):
    cfg = deepcopy(engine.BASE)
    cfg["audio"]["sendspin"] = False
    out = cfg["outputs"][0]
    out.update(pixels=180, mode="rgbw", effect="energy", brightness=0.23)
    out["device"].update(hold_ms=10000)
    (root / "studio.json").write_text(json.dumps(cfg))
    client = app.SpinFX(root)
    await client.start()
    try:
        async with TestServer(
            app.application(client), host="127.0.0.1"
        ) as srv, async_playwright() as pw:
            b = await pw.chromium.launch(
                executable_path=os.environ.get("SPINFX_CHROME")
            )
            p = await b.new_page(viewport=dict(width=1050, height=944))
            p.set_default_timeout(5600)
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            await p.goto(str(srv.make_url("/")))
            click = p.click
            q = p.locator
            await q("#filters").get_by_role(
                "button", name="LED strip", exact=True
            ).click()
            await expect(q(".card")).to_have_count(86)
            await expect(q(".card .matrix")).to_have_count(0)
            await expect(q("#source")).to_have_count(0)
            for e in sorted(fx_ensemble.EFFECTS, key=lambda fx: fx["layout"]):
                await q("#filters").get_by_role(
                    "button",
                    name="Matrix" if e["layout"] == "matrix" else "LED strip",
                    exact=True,
                ).click()
                await click('[data-effect="' + e["id"] + '"]')
                await click("#bandJump")
                await expect(q("#roleMap")).to_be_visible()
                await expect(q("#roleRows .roleBody")).to_have_count(4)
                await q("#roleRows .roleBody").first.locator("[data-lane=h]").click()
                await expect(
                    q("#roleRows .roleBody").last.locator("[aria-pressed=true]")
                ).to_have_attribute("data-lane", "h")
                await expect(q("#desc")).to_contain_text("Treble → " + e["roles"][0])
                await click("#restoreRoles")
                await expect(
                    q("#roleRows .roleBody").first.locator("[aria-pressed=true]")
                ).to_have_attribute("data-lane", "k")
            await click('[data-effect="mix_aftershock"]')
            await click("#bandJump")
            await q("#roleRows .roleBody").first.locator("[data-lane=b]").click()
            await click('[data-mask="2"]')
            await click('[data-mask="8"]')
            await expect(q("#roleRows .roleOff")).to_have_count(1)
            for width in (320, 360, 412, 712, 1024, 1440):
                await p.set_viewport_size(dict(width=width, height=915))
                assert await p.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), width
                for el in await q("#roleRows .roleSlot").all():
                    box = await el.bounding_box()
                    assert box["width"] >= 44 and box["height"] >= 44, (width, box)
                if width == 360 and os.getenv("SPINFX_TEST_IMAGE"):
                    await q("#mix").screenshot(path=os.environ["SPINFX_TEST_IMAGE"])
            await click("#advancedToggle")
            for name, val in (
                ("Aftershocks", "7"),
                ("Motion smoothing", "44"),
                ("Spread", "83"),
            ):
                control = p.get_by_label("Aftershock · " + name + " value", exact=True)
                await control.fill(val)
                await control.press("Enter")
            await click("#backToStudio")
            await expect(q("#roleMap")).to_be_visible()
            await expect(
                q("#roleRows .roleBody").first.locator("[aria-pressed=true]")
            ).to_have_attribute("data-lane", "b")
            await click('[data-tab="saved"]')
            await p.fill("#presetName", "Aftershock club")
            await click("#store")
            await expect(q('[aria-label="Load Aftershock club"]')).to_be_visible()
            assert client.cfg["outputs"][0] == out
            preset = client.cfg["presets"]["Aftershock club"]
            assert preset["react_bands"] == 10 and preset["details"]["order"] == "bbmh"
            assert [preset["details"][k] for k in ("shape", "glide", "texture")] == [
                7,
                44,
                83,
            ]
            await p.reload()
            await click('[data-tab="saved"]')
            await click('[aria-label="Load Aftershock club"]')
            await click("#bandJump")
            await expect(
                q("#roleRows .roleBody").first.locator("[aria-pressed=true]")
            ).to_have_attribute("data-lane", "b")
            await click("#unity")
            await expect(
                q("#roleRows .roleBody").first.locator("[aria-pressed=true]")
            ).to_have_attribute("data-lane", "k")
            await expect(q("#roleRows .roleOff")).to_have_count(0)
            await q("#roleRows .roleBody").last.locator("[data-lane=m]").click()
            await click("#apply")
            await expect(q("#apply")).to_be_disabled()
            active = client.cfg["outputs"][0]
            assert (
                active["details"]["order"] == "kbmm"
                and not active["enabled"]
                and active["device"] == out["device"]
            )
            assert [active["details"][k] for k in ("shape", "glide", "texture")] == [
                7,
                44,
                83,
            ]
            assert active["brightness"] == 0.23 and not active["host"]
            await p.reload()
            await click("#bandJump")
            await expect(
                q("#roleRows .roleBody").last.locator("[aria-pressed=true]")
            ).to_have_attribute("data-lane", "m")
            await click('[data-effect="energy"]')
            await click("#bandJump")
            await expect(q("#roleMap")).to_be_hidden()
            assert not errors, errors
            await b.close()
            print(
                "72 role maps. Reusing, restoring, muting, preset reload, apply, disabled output and 6 widths passed."
            )
    finally:
        await client.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(run(Path(root)))
