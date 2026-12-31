"""Advanced reset and controller protocol editing on a local disabled fixture."""

import asyncio
import json
import os
from pathlib import Path
from copy import deepcopy
import sys
import tempfile

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, engine, composer, tuning


async def run(root):
    cfg = deepcopy(engine.BASE)
    cfg["audio"]["sendspin"] = False
    o = cfg["outputs"][0]
    o.update(
        effect="mix_ray_crossfire",
        brightness=0.38,
        react_bands=5,
        gains=[0.6, 0.7, 1, 0.5],
        mode="rgbw",
        pixels=180,
        stops=[[0, "#ff0000"], [100, "#123456"]],
    )
    o["device"]["hold_ms"] = 10000
    o["focus"]["span"] = 28
    o["focus"].update(spark="kick",glitter_mix=64)
    o["motion"].update(reactive_palette="spectrum",palette_mix=68)
    o["motion"]["rate"] = 1.5
    o["sound"]["bass_db"] = 2
    o["style"]["zoom"] = 75
    o["finish"]["trail"] = 35
    o["details"] = {
        **tuning.details.DEFAULT[o["effect"]],
        "order": "mmhk",
        "texture": 18,
    }
    cfg["presets"]["Custom"] = dict(
        {k: deepcopy(o[k]) for k in app.PRESET_KEYS},
        composition=composer.describe()["templates"][0],
        effect="spectrum",
        details={},
    )
    engine.validate(o)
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
            p = await b.new_page(viewport=dict(width=360, height=812))
            p.set_default_timeout(4800)
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            await p.goto(str(srv.make_url("/")))
            await p.wait_for_selector(".card")
            q = p.locator
            click = p.click
            await click("[data-page=advanced]")
            await click("#resetAdvanced")
            await click("#dismiss")
            await expect(q("#restoreAdvanced")).to_be_hidden()
            await expect(q("#apply")).to_be_disabled()
            for restore in [True, False]:
                await click("#resetAdvanced")
                await click("#acceptChoice")
                await expect(q("#restoreAdvanced")).to_be_visible()
                await expect(q("#apply")).to_be_enabled()
                assert client.cfg["outputs"] == [o]
                if restore:
                    await click("#restoreAdvanced")
                    await expect(q("#apply")).to_be_disabled()
            await click("#apply")
            await expect(q("#apply")).to_be_disabled()
            await expect(q("#restoreAdvanced")).to_be_hidden()
            expected = deepcopy(o)
            expected.update(deepcopy(tuning.EXTRAS))
            expected["focus"].update(spark="kick",glitter_mix=64)
            expected["motion"].update(reactive_palette="spectrum",palette_mix=68)
            # Movement inputs now live in Advanced, alongside the other details.
            expected["details"] = {}
            assert client.cfg["outputs"] == [expected], {
                k: v for k, v in client.cfg["outputs"][0].items() if v != expected[k]
            }
            assert (
                client.cfg["audio"] == cfg["audio"]
                and client.cfg["analysis"] == cfg["analysis"]
            )
            assert client.cfg["presets"] == cfg["presets"]
            await click("[data-page=studio]")
            await click(".card[data-edition=Yours]")
            await click("[data-page=advanced]")
            await click("#resetAdvanced")
            await click("#acceptChoice")
            await click("#apply")
            await expect(q("#apply")).to_be_disabled()
            assert (
                client.cfg["outputs"][0]["composition"]
                == cfg["presets"]["Custom"]["composition"]
            )
            assert client.cfg["presets"] == cfg["presets"]
            await click("[data-page=lights]")
            await click("[data-protocol=govee]")
            await expect(q("#goveeHelp")).to_be_visible()
            await expect(q("#check")).to_be_hidden()
            await expect(q("#discover")).to_be_hidden()
            await expect(q("#mode")).to_have_value("rgb")
            await click("#saveOutput")
            await expect(q("#studio")).to_be_visible()
            assert (
                not client.cfg["outputs"][0]["enabled"]
                and not client.cfg["outputs"][0]["host"]
            )
            assert client.cfg["outputs"][0]["protocol"] == "govee"
            await p.reload()
            await p.wait_for_selector(".card")
            await click("[data-page=lights]")
            await expect(q("#protocol")).to_have_value("govee")
            await expect(q("#goveeHelp")).to_be_visible()
            await click("[data-protocol=wled]")
            await expect(q("#check")).to_be_visible()
            await click("#saveOutput")
            await expect(q("#studio")).to_be_visible()
            assert client.cfg["outputs"][0]["protocol"] == "wled"
            assert client.cfg["outputs"][0]["device"]["hold_ms"] == 10000
            assert not errors, errors
            await b.close()
            print(
                "Advanced cancel, reset, undo, apply, role and layer retention, Govee ↔ WLED editing and reload passed."
            )
    finally:
        await client.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(run(Path(root)))
