"""1.1 touch-width workflow in an isolated, disabled output."""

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
                "Creator",
                "Audio",
                "Advanced",
                "Outputs",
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
            for role in "khmb":
                await click(f"#routeAll [data-lane={role}]")
                await expect(
                    q(f".roleBody [data-lane={role}][aria-pressed=true]")
                ).to_have_count(4)
            await expect(q("#bandSummary")).to_have_text("All rows · Bass")
            await click(".roleBody:last-child [data-lane=h]")
            await expect(q(".roleBody [data-lane=b][aria-pressed=true]")).to_have_count(
                3
            )
            await click("[data-tab=style]")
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
            for button in await q("#focusRecipes button").all():
                await button.click()
                await expect(button).to_have_attribute("aria-pressed", "true")
            await q("#focusRecipes").get_by_text("Kick glitter", exact=True).click()
            await expect(q("#pages .parameter .hint")).to_have_count(12)
            assert (
                min(map(len, await q("#pages .parameter .hint").all_text_contents()))
                > 20
            )
            v = p.get_by_label("Lit sections · Lit width value", exact=True)
            await v.fill("29")
            await v.press("Enter")
            await expect(q("#focusRecipes [aria-pressed=true]")).to_have_count(0)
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
            assert cfg_look["details"]["order"] == "bbbh"
            assert (
                cfg_look["focus"]["span"] == 29 and cfg_look["focus"]["scope"] == "gaps"
            )
            assert (
                cfg_look["focus"]["spark"] == "kick"
                and cfg_look["focus"]["pieces"] == 3
            )
            assert cfg_look["palette"][0].lower() == "#150a26"
            assert client.cfg["outputs"][0] == out
            await p.reload()
            await click("[data-tab=saved]")
            await click('[aria-label="Load Three on Bass"]')
            await click("#advancedToggle")
            await click("#apply")
            await expect(q("#apply")).to_be_disabled()
            actual = client.cfg["outputs"][0]
            assert (
                actual["focus"] == cfg_look["focus"]
                and actual["details"]["order"] == "bbbh"
            )
            assert actual["device"]["hold_ms"] == 10000 and actual["brightness"] == 0.23
            assert not actual["enabled"] and not actual["host"] and not errors, errors
            await b.close()
            print(
                "Categories, artwork, palettes, focus controls, A/B, routing, presets and isolated apply passed."
            )
    finally:
        await client.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(run(Path(root)))
