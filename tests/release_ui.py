"""Studio after-effects and independent Advanced masking on an isolated, disabled output."""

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
            p = await b.new_page(viewport=dict(width=344, height=870))
            p.set_default_timeout(5600)
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            await p.goto(str(srv.make_url("/")))
            click = p.click
            q = p.locator
            await p.wait_for_selector(".card")
            assert await q("#nav button").all_text_contents() == [
                "Studio",
                "Live",
                "Creator",
                "Audio",
                "Advanced",
                "Outputs",
                "Connect",
                "Diagnostics",
            ]
            assert await q("#filters button").all_text_contents() == [
                "LED strip",
                "Matrix",
                "Favourites",
            ]
            await p.fill("#search", "new")
            await expect(q(".card")).to_have_count(32)
            await expect(q('.card[data-effect^="mix_"]')).to_have_count(32)
            await p.wait_for_function(
                """() => [...document.querySelectorAll('.card img')].map(el=>{
                el.loading='eager';return el.naturalWidth>0;
            }).every(Boolean)"""
            )
            await expect(q("#source")).to_have_count(0)
            await expect(q("#awaiting")).to_be_visible()
            await click('[data-effect="mix_ray_crossfire"]')
            await click("#fav")
            await p.fill("#search", "")
            await click("#filters button:last-child")
            await expect(q(".card")).to_have_count(1)
            await click("#choose-scheme")
            for name, count in (
                ("All", 53),
                ("Nature", 12),
                ("Animation", 12),
                ("Cinema", 12),
            ):
                await q("#paletteIndex").get_by_role(
                    "button", name=name, exact=True
                ).click()
                await expect(q("#choiceItems button:visible")).to_have_count(count)
            await click('[data-value="Neon Noir"]')
            await click("#bandJump")
            await expect(q("#roleMap, #roleRows, #routeAll")).to_have_count(0)
            await expect(q("#bandSummary")).to_have_text("4 bands")
            await click("#advancedToggle")
            await click("#groupRail button.advSpecific")
            panel = q("#pages #movementInputs")
            await expect(panel).to_be_visible()
            await panel.locator("summary").first.click()
            await expect(panel.locator(".movementRow")).to_have_count(4)

            async def assign(row, value):
                await click(f"#choose-movement-{row}")
                await expect(q("#choiceItems [data-value]")).to_have_count(10)
                await click(f'#choiceItems [data-value="{value}"]')
                await expect(q(f"#movement-{row}")).to_have_value(value)
                await expect(q("#bandSummary")).to_have_text("4 bands")

            # Any of the nine inputs can drive a movement. Direct assignments
            # never implicitly turn on additional inputs in Sound mix.
            for value, label in enumerate(("Kick", "Bass", "Mids", "Treble", "Beat",
                                            "Downbeat", "Transient", "Spectrum", "Loudness"), 1):
                await assign(0, str(value))
                await expect(q("#choose-movement-0")).to_contain_text(label)
                await expect(q("#movementInputs .movementRow.isMuted #movement-0")).to_have_count(
                    int(value > 4)
                )
            # Bass can be reused on every row without changing Sound mix.
            for row in range(4):
                await assign(row, "2")
            await expect(panel.locator(".movementRow.isMuted")).to_have_count(0)
            await assign(3, "4")
            await click("#backToStudio")
            await expect(q("#bandSummary")).to_have_text("4 bands")
            await expect(q("#desc")).to_contain_text("Treble →")
            await click("[data-tab=style]")
            await click("#layerPanel summary")
            await expect(q("#quickLayers [data-fx]")).to_have_count(5)
            await click('#quickLayers [data-fx="spark"]')
            await expect(q("#layerCount")).to_have_text("1 on")
            # Studio exclusively owns the layer stack. A switch must never
            # replace another layer or change the spatial mask on the base look.
            layers = dict(spark="kick", chase="bass", trail="mid", islands="low", wash="pulse")
            enabled = q("#quickLayers [data-fx][aria-pressed=true]")
            await expect(q('#quickLayers [data-fx="spark"]')).to_have_attribute("aria-pressed", "true")
            for count, key in enumerate(("chase", "trail", "islands", "wash"), start=2):
                await click(f'#quickLayers [data-fx="{key}"]')
                await expect(enabled).to_have_count(count)
            await click('#quickLayers [data-fx="chase"]')
            await expect(enabled).to_have_count(4)
            await click('#quickLayers [data-fx="chase"]')
            await expect(enabled).to_have_count(5)
            await click("#focusJump")
            await expect(q("#studio")).to_be_hidden()
            await expect(q("#advanced")).to_be_visible()
            # Only a real monitor input should draw here. Inject test tab band levels.
            import time
            import numpy as np
            client.engine.tab = (time.monotonic(), np.array([0.82]*16))
            await p.wait_for_function(
                """()=>document.querySelector('#scopeDisplay').getContext('2d')
                .getImageData(0,0,300,50).data.some((c,i)=>i%4!==3 && c>15)"""
            )
            await click("#toggleScope")
            await expect(q("#monitorRack")).to_be_hidden()
            await expect(q('#advanced [data-layer]')).to_have_count(0)
            await expect(q("#pages .parameter .hint")).to_have_count(6)
            assert (
                min(map(len, await q("#pages .parameter .hint").all_text_contents()))
                > 20
            )
            v = p.get_by_label("Lit sections · Lit width value", exact=True)
            await expect(v).to_have_value("100")
            await v.fill("40")
            await v.press("Enter")
            await q('#pages .clearGroup[aria-label="Reset Lit sections"]').click()
            await expect(v).to_have_value("100")
            await expect(enabled).to_have_count(5)
            await v.fill("29")
            await v.press("Enter")
            await expect(enabled).to_have_count(5)
            for w, h in (
                (320, 640),
                (344, 882),
                (740, 360),
                (760, 780),
                (962, 770),
                (1250, 900),
            ):
                await p.set_viewport_size(dict(width=w, height=h))
                assert await p.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), w
            await click("#toggleScope")
            await click("#compareSaved")
            await click("#compareDraft")
            await click("#openSave")
            await p.fill("#presetName", "Three on Bass")
            await click("#store")
            await expect(q('[aria-label="Load Three on Bass"]')).to_be_visible()
            cfg_look = client.cfg["presets"]["Three on Bass"]
            assert cfg_look["details"]["order"] == "2224"
            assert cfg_look["react_bands"] == 15
            assert cfg_look["focus"] == dict(out["focus"], **layers, span=29, glitter_mix=68)
            assert cfg_look["palette"][0].lower() == "#150a26"
            assert client.cfg["outputs"][0] == out
            await p.reload()
            await click("[data-tab=saved]")
            await click('[aria-label="Load Three on Bass"]')
            await expect(q("#layerCount")).to_have_text("5 on")
            await click("#advancedToggle")
            await click("#groupRail button.advSpecific")
            await expect(panel.locator(".movementRow").first).to_be_visible()
            for row, value in enumerate("2224"):
                await expect(q(f"#movement-{row}")).to_have_value(value)
            await click("#apply")
            await expect(q("#apply")).to_be_disabled()
            actual = client.cfg["outputs"][0]
            assert (
                actual["focus"] == cfg_look["focus"]
                and actual["details"]["order"] == "2224"
                and actual["react_bands"] == 15
            )
            assert actual["device"]["hold_ms"] == 10000 and actual["brightness"] == 0.23
            assert not actual["enabled"] and not actual["host"] and not errors, errors
            await b.close()
            print(
                "Categories, artwork, palettes, five independent after-effects, mask reset, A/B, all nine movement sources, presets and isolated apply passed."
            )
    finally:
        await client.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(run(Path(root)))
