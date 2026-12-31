"""Drive Creator through the live editor, monitor and library with two disabled outputs."""

import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile
import time

from aiohttp.test_utils import TestServer
import numpy as np
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, composer, engine

TITLE = """New Luna's "Arc" & <i>Râul</i> 🌙"""


async def simulated_input(client):
    """Only analyser levels reach the local test server. No browser/device capture."""
    while True:
        client.engine.tab = (time.monotonic(), np.full(16, 0.88))
        await asyncio.sleep(0.035)


async def exercise(page, client, original):
    q = page.locator
    click = page.click

    def button(op):
        return q(f'#creator [data-op="{op}"]')

    async def choose(key, value):
        target = q(f'#creator [data-key="{key}"][data-value="{value}"]')
        await target.click()
        if key != "range":
            await expect(target).to_have_attribute("aria-pressed", "true")

    async def tab(name):
        await choose("tab", name)

    async def slider(field, value):
        item = q("#cr-" + field)
        await item.fill(str(value))
        await expect(item).to_have_value(str(value))

    async def preview(colour):
        # Read RGB, excluding alpha. Solo should show the muted blue layer
        # alone, then restore the actual red layer without changing its mute.
        await page.wait_for_function(
            """colour => {
          const c=document.querySelector('#crPix');
          const data=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
          let red=false, blue=false;
          for(let i=0;i<data.length;i+=4){red ||= data[i]>4;blue ||= data[i+2]>4}
          return red===(colour==='red') && blue===(colour==='blue');
        }""",
            arg=colour,
        )

    await page.wait_for_selector(".card")
    await click('[data-page="creator"]')
    await expect(q("#creator")).to_be_visible()
    await expect(q("#crSource")).to_have_text("No audio")
    await expect(q("#crQuiet")).to_be_visible()
    await button("browse").click()
    await expect(q("#crShelf [data-template]")).to_have_count(
        len(composer.describe()["templates"])
    )
    await q("#crShelf").get_by_text("Echo pool", exact=True).click()
    await expect(q("#crMonitor")).to_have_attribute("data-layout", "matrix")
    await button("browse").click()
    await button("new").click()
    await expect(q("#crCount")).to_have_text("1 / 8")
    await expect(button("remove")).to_be_disabled()
    await choose("layout", "strip")
    await q("#crName").fill(" ")
    await expect(q("#crSave")).to_be_disabled()
    await expect(q("#crLoad")).to_be_disabled()
    await q("#crName").fill("  " + TITLE + " ")
    await expect(q("#crEditor [data-key=kind]")).to_have_count(17)
    await choose("kind", "bar")
    await tab("Sound")
    await expect(q("#crEditor .cr-listen button")).to_have_count(9)
    await choose("source", "spectral")
    await choose("input", "256")
    await choose("input", "511")
    await expect(q('.cr-listen [aria-pressed=true]')).to_have_count(9)
    for bit in (4, 8, 32, 64, 128, 256):
        await click(f'.cr-listen button[data-value="{bit}"]')
    await expect(q("#crSelection")).to_contain_text("Kick + Bass + Beat")
    await button("undo").click()
    await expect(q("#crSelection")).to_contain_text("Loudness")
    await button("redo").click()
    await expect(q("#crSelection")).to_contain_text("Kick + Bass + Beat")
    await choose("trigger", "level")
    await slider("sensitivity", 157)
    await slider("threshold", 21)
    await tab("Motion")
    await choose("direction", "out")
    await slider("speed", 131)
    await slider("width", 56)
    await slider("tail", 35)
    await click('#crEditor [data-step="repeat"][data-by="1"]')
    await expect(q("#cr-repeat")).to_have_value("2")
    await tab("Zone")
    await expect(q("#cr-top")).to_have_count(0)
    await choose("range", "middle")
    await expect(q("#cr-start")).to_have_value("25")
    await expect(q("#cr-end")).to_have_value("75")
    await choose("layout", "matrix")
    await slider("start", 22)
    await slider("end", 78)
    await slider("top", 12)
    await slider("bottom", 88)
    await expect(q("#cr-top")).to_have_attribute("max", "87")
    await expect(q("#cr-bottom")).to_have_attribute("min", "13")
    await tab("Colour")
    await q("#crEditor").get_by_text("Neon Noir", exact=True).click()
    await q('#crEditor [data-slot="2"]').fill("#51abca")
    await choose("colour", "fixed")
    await q('#crEditor [data-field="hex"]').fill("#ff0000")
    await choose("blend", "screen")
    await slider("opacity", 83)
    await button("copy").click()
    await expect(q("#crCount")).to_have_text("2 / 8")
    await q('#crEditor [data-field="hex"]').fill("#0000ff")
    await tab("Shape")
    await choose("kind", "columns")
    await tab("Sound")
    await expect(q("#crSelection")).to_contain_text("Kick + Bass + Beat")
    await choose("source", "all")
    await choose("input", "8")
    await choose("input", "64")
    await expect(q("#crSelection")).to_contain_text("Treble + Transient")
    await button("up").click()
    await expect(q('#crLanes [data-lane="0"]')).to_contain_text("Columns")
    await button("down").click()
    await expect(q('#crLanes [data-lane="1"]')).to_contain_text("Columns")
    await button("add").click()
    await button("remove").click()
    await button("undo").click()
    await expect(q("#crCount")).to_have_text("3 / 8")
    await button("redo").click()
    await expect(q("#crCount")).to_have_text("2 / 8")
    await click('#crLanes [data-mute="1"]')
    await expect(q('#crLanes [data-mute="1"]')).to_have_attribute(
        "aria-pressed", "true"
    )
    source = asyncio.create_task(simulated_input(client))
    try:
        await expect(q("#crSource")).to_have_text("Browser tab")
        await expect(q("#crQuiet")).to_be_hidden()
        await preview("red")
        await click('#crLanes [data-mute="0"]')
        await expect(q("#crHelp")).to_contain_text("All layers are muted")
        await preview("dark")
        await click('#crLanes [data-mute="0"]')
        await preview("red")
        await click('#crLanes [data-solo="1"]')
        await expect(q("#crHelp")).to_contain_text("layer 2 only")
        await preview("blue")
        await click("#crSave")
        await expect(q("#crState")).to_have_text("Saved")
        await expect(q("#crName")).to_have_value(TITLE)
    finally:
        source.cancel()
        await asyncio.gather(source, return_exceptions=True)
        client.engine.tab = None
    await expect(q("#crQuiet")).to_be_visible()
    record = deepcopy(client.cfg["presets"][TITLE])
    first = dict(
        composer.describe()["layer"],
        kind="bar",
        source="mix:19",
        trigger="level",
        sensitivity=157,
        threshold=21,
        direction="out",
        speed=131,
        width=56,
        tail=35,
        repeat=2,
        start=22,
        end=78,
        top=12,
        bottom=88,
        colour="fixed",
        hex="#ff0000",
        blend="screen",
        opacity=83,
    )
    second = dict(first, kind="columns", source="mix:72", mute=True, hex="#0000ff")
    assert record["composition"] == dict(
        layout="matrix", name=TITLE, layers=[first, second]
    ), record["composition"]
    assert record["palette"][2] == "#51abca" and record["palette"][0] == "#150a26"
    assert set(record) == set(app.PRESET_KEYS)
    assert client.cfg["outputs"] == original
    await click("#crLoad")
    await expect(q("#studio")).to_be_visible()
    await expect(q("#name")).to_have_text(TITLE)
    await expect(q("#name i")).to_have_count(0)
    await expect(q("#editBuild")).to_be_visible()
    await expect(q("#desc")).to_contain_text("Kick + Bass + Beat")
    await click('[data-tab=mix]')
    await expect(q("#mixLayers")).to_contain_text("One Creator layer")
    await expect(q('#signalMixers input[aria-label=Beat]')).to_be_enabled()
    await expect(q('#signalMixers input[aria-label=Transient]')).to_be_disabled()
    await click('[data-tab=style]')
    await expect(q("#apply")).to_be_enabled()
    assert client.cfg["outputs"] == original

    # Reload discards the Studio draft but retains a saved matrix card.
    await page.reload()
    await expect(q("#name")).to_have_text("Energy")
    await q("#filters").get_by_text("Matrix", exact=True).click()
    card = q('.card[data-edition="Yours"]').filter(has_text=TITLE)
    await expect(card).to_have_count(1)
    await expect(card.locator("span")).to_have_text(TITLE)
    # “New” is also a collection keyword and the start of the default
    # Creator name. A direct title search must still find personal designs.
    await q("#search").fill(TITLE)
    await expect(card).to_have_count(1)
    await card.click()
    await click("#editBuild")
    await expect(q("#crName")).to_have_value(TITLE)
    await expect(q('#crLanes [data-mute="1"]')).to_have_attribute(
        "aria-pressed", "true"
    )
    await expect(q('#crLanes [data-solo="1"]')).to_have_attribute(
        "aria-pressed", "false"
    )
    await click('#crLanes [data-lane="0"]')
    await tab("Sound")
    await expect(q("#crSelection")).to_contain_text("Kick + Bass + Beat")
    await click('#crLanes [data-lane="1"]')
    await expect(q("#crSelection")).to_contain_text("Treble + Transient")
    await click('#crLanes [data-lane="0"]')
    await tab("Motion")
    await slider("speed", 184)
    await click("#crSave")
    await expect(q("#ask")).to_be_visible()
    await click("#dismiss")
    await expect(q("#crSave")).to_be_enabled()
    assert client.cfg["presets"][TITLE] == record
    await click("#crSave")
    await click("#acceptChoice")
    await expect(q("#crState")).to_have_text("Saved")
    record["composition"]["layers"][0]["speed"] = 184
    assert client.cfg["presets"][TITLE] == record
    await click("#crLoad")
    await expect(q("#askTitle")).to_have_text("Replace the Studio draft?")
    await click("#acceptChoice")
    await expect(q("#studio")).to_be_visible()
    assert client.cfg["outputs"] == original
    await click("#apply")
    await expect(q("#apply")).to_be_disabled()
    expected = deepcopy(original)
    expected[0].update(record)
    assert client.cfg["outputs"] == expected
    assert not any(o["enabled"] or o["host"] for o in expected)
    await page.reload()
    await expect(q("#name")).to_have_text(TITLE)
    await expect(q("#apply")).to_be_disabled()
    await click("#editBuild")
    await tab("Motion")
    await expect(q("#cr-speed")).to_have_value("184")
    await button("browse").click()
    await expect(q("#crShelf [data-saved]")).to_have_count(1)
    await click("#crShelf [data-saved]")
    await expect(q("#crName")).to_have_value(TITLE)
    for _ in range(6):
        await button("add").click()
    await expect(q("#crCount")).to_have_text("8 / 8")
    await expect(button("add")).to_be_disabled()
    await expect(button("copy")).to_be_disabled()
    await button("browse").click()
    await button("new").click()
    await click("#dismiss")
    await expect(q("#crCount")).to_have_text("8 / 8")
    await button("close").click()
    for width, height in (
        (320, 680),
        (390, 844),
        (740, 360),
        (768, 1024),
        (1100, 800),
        (1440, 900),
    ):
        await page.set_viewport_size(dict(width=width, height=height))
        for name in ("Shape", "Sound", "Motion", "Zone", "Colour"):
            await tab(name)
            extent = await page.evaluate("document.documentElement.scrollWidth")
            assert extent <= width, (width, extent, name)
    assert client.cfg["outputs"] == expected


async def run(root):
    cfg = deepcopy(engine.BASE)
    cfg["audio"]["sendspin"] = False
    main = cfg["outputs"][0]
    main.update(mode="rgbw", pixels=180, brightness=0.23, effect="energy")
    main["device"].update(hold_ms=10000, segments="1-90,180-91")
    spare = deepcopy(engine.DEFAULT)
    spare.update(id="second", name="Spare panel", pixels=512, rows=16, serpentine=True)
    cfg["outputs"].append(spare)
    original = deepcopy(cfg["outputs"])
    (root / "studio.json").write_text(json.dumps(cfg))
    client = app.SpinFX(root)
    await client.start()
    try:
        async with TestServer(
            app.application(client), host="127.0.0.1"
        ) as srv, async_playwright() as pw:
            browser = await pw.chromium.launch(
                executable_path=os.environ.get("SPINFX_CHROME"),
                args=["--disable-dev-shm-usage"],
            )
            try:
                page = await browser.new_page(viewport=dict(width=1250, height=950))
                page.set_default_timeout(10000)
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                await page.goto(str(srv.make_url("/")))
                try:
                    await exercise(page, client, original)
                finally:
                    assert not errors, errors
            finally:
                await browser.close()
    finally:
        await client.close()
    print(
        "Creator passed creation, editing, live mute and solo, layouts, persistence, isolated apply and six widths."
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(run(Path(root)))
