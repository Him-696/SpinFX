"""Exercise the production mixer and validator with isolated, synthetic controllers.

Browser-only checks exercise synthetic enabled outputs. The Studio integration
check uses a temporary local project with every receiver and output disabled.
"""

import asyncio
import base64
import json
import os
import re
import sys
import tempfile
from copy import deepcopy
from pathlib import Path

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1] / "spinfx"
STUDIO = ROOT / "studio"
sys.path.insert(0, str(ROOT))
import app, composer, details, engine


def project(n):
    cfg = deepcopy(engine.BASE)
    cfg["audio"]["sendspin"] = False
    cfg["outputs"] = []
    for i in range(n):
        o = deepcopy(engine.DEFAULT)
        o.update(
            id=f"output{i}",
            host=f"127.0.0.{10 + i}" if i != 2 else "",
            enabled=i == 0,
            name=[
                "Desk",
                "Cinema",
                "Kitchen",
                "Terrace",
                "Booth",
                "Left",
                "Right",
                "Rear",
            ][i],
            effect="mix_keyhole" if i < 2 else "energy",
        )
        if i == 0:
            o["gains"] = [1.25, 0.9, 1, 0.7]
            o["device"]["limit"] = 70
        if i == 1:
            o["details"] = dict(details.DEFAULT["mix_keyhole"], order="kkkk", glide=44)
        if i == 2:
            o["protocol"] = "govee"
            o["composition"] = deepcopy(composer.describe()["templates"][0])
            for k, layer in enumerate(o["composition"]["layers"]):
                layer.update(source="low", mute=k == 0)
        engine.validate(o)
        cfg["outputs"].append(o)
    return cfg


async def check(p):
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(3500)
    # This synthetic mixer has no HTTP asset server. Embed the same styles
    # and fonts as the full instance, including small-viewport breakpoints.
    assets = (STUDIO / "index.html").read_text()
    css = "\n".join(
        (STUDIO / name).read_text()
        for name in re.findall(r'href="([^"?]+\.css)(?:\?[^"]*)?"', assets)
    )
    assert "mixer.css" in assets and css
    for font in STUDIO.glob("*.woff2"):
        if font.name in css:
            url = "data:font/woff2;base64," + base64.b64encode(font.read_bytes()).decode()
            css = css.replace(font.name, url)
    await p.set_content(
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<style>{css}</style><main class="wrap"><div id="roomMixer"></div></main>'
    )
    await p.add_script_tag(path=str(STUDIO / "range.js"))
    await p.add_script_tag(path=str(STUDIO / "mixer.js"))
    run = p.evaluate
    await run(
        """({catalogue,defaults})=>{
        window.syncMixer=()=>window.mix.sync(state,catalogue,defaults,state.outputs[0].id);
        window.loadMixer=(cfg)=>{
            window.calls=[];
            window.state=cfg;
            window.mode='ok';
            window.mix=window.spinMixer(document.getElementById('roomMixer'),{
                edit:id=>window.editing=id,
                apply:async(changes,revision)=>{
                    if(revision!==state.revision) throw Error('Stale revision');
                    calls.push(changes);
                    if(mode==='cancel') return false;
                    if(mode==='error') throw Error('Save failed');
                    for(const patch of changes) Object.assign(state.outputs.find(o=>o.id===patch.id),patch);
                    state.revision++;
                    syncMixer();
                    return state;
                }
            });
            syncMixer();
        };
    }""",
        dict(catalogue=engine.EFFECTS, defaults=details.DEFAULT),
    )

    async def load(n):
        await run("cfg=>loadMixer(cfg)", project(n))

    q = p.locator
    rows = q(".mxRow")
    apply = q(".mxApply")
    plan = q(".mxPlans").get_by_role("button", name="Split bands", exact=True)
    reverse = q(".mxPlans").get_by_role("button", name="Reverse split", exact=True)
    for n in range(1, 9):
        await load(n)
        await expect(rows).to_have_count(n)
        await expect(apply).to_be_disabled()
        if n == 1:
            await expect(q(".mxPlans")).to_be_hidden()
            await q('.mxSolo').click()
            await q('.mxSwitch[data-mask="1"]').click()
            await q('.mxSwitch[data-mask="2"]').click()
            expected = [3]
        else:
            await plan.click()
            expected = {2: [3, 12], 3: [3, 4, 8]}.get(
                n, [1 << (i % 4) for i in range(n)]
            )
            await reverse.click()
            expected.reverse()
        assert await run("mix.dirty() && calls.length===0")
        await apply.click()
        assert await run("state.outputs.map(o=>o.react_bands)") == expected
        assert await run("calls.length===1 && !mix.dirty()")
        for change in await run("calls[0]"):
            assert set(change) == {"id", "react_bands"}

    await load(3)
    a, b, c = [rows.nth(i) for i in range(3)]
    await expect(a).to_contain_text("Enabled")
    await expect(c).to_contain_text("Govee")
    await expect(c).to_contain_text("Set up address")
    await expect(c).to_contain_text(project(3)["outputs"][2]["composition"]["name"])
    await b.locator(".mxIdentity").click()
    assert await run("editing==='output1' && !mix.dirty()")
    await plan.click()
    await expect(a.locator(".mxFollow")).to_be_visible()
    await expect(b.locator(".mxNotice")).to_contain_text("Mids")
    await expect(c.locator(".mxNotice")).to_contain_text("Treble")
    await b.locator(".mxFollow").click()
    await b.locator(".mxRevert").click()
    for row in [a, b, c]:
        await row.locator(".mxFollow").click()
    await a.get_by_role("slider", name="Desk · Brightness").fill("82")
    await expect(a).to_contain_text("70%")
    await c.locator(".mxExpand").click()
    await c.get_by_role("slider", name="Kitchen · Treble gain").fill("112")
    # Sync unrelated saves, including a new revision and changed output name.
    await run("state.revision++; state.outputs[1].name='Screen'; syncMixer()")
    assert await run("mix.dirty() && calls.length===0")
    before = await run("state")
    await apply.click()
    after = await run("state")
    assert await run("!mix.dirty() && calls.length===1")
    assert after["audio"] == before["audio"] and after["analysis"] == before["analysis"]
    first, second, third = after["outputs"]
    assert first["details"]["order"] == "kbkb" and first["brightness"] == 0.82
    assert second["details"]["order"] == "mmmm" and second["details"]["glide"] == 44
    assert third["gains"] == [1, 1, 1, 1.12]
    for layer in third["composition"]["layers"]:
        assert layer["source"] == ("low" if layer["mute"] else "treble")
    for saved, original in zip(after["outputs"], before["outputs"]):
        engine.validate(saved)
        for key in original.keys() - {
            "brightness",
            "react_bands",
            "details",
            "gains",
            "composition",
        }:
            assert original[key] == saved[key], key

    await a.locator(".mxMute").click()
    await apply.click()
    assert await run("state.outputs[0].gains.every(v=>!v) && state.outputs[0].enabled")
    await a.locator(".mxMute").click()
    await apply.click()
    assert await run("state.outputs[0].gains") == first["gains"]
    await a.locator('[data-mask="15"]').click()
    await a.locator('.mxSolo').click()
    await a.locator('[data-mask="1"]').click()
    await a.locator('[data-mask="8"]').click()
    await run("mode='error'")
    await apply.click()
    await expect(q(".mxStatus")).to_contain_text("Save failed")
    await run("mode='cancel'")
    await apply.click()
    assert await run("mix.dirty() && calls.at(-1)[0].react_bands===9")
    await run("state.outputs[0].react_bands=4; state.revision++; syncMixer()")
    await expect(apply).to_be_disabled()
    await expect(a.locator(".mxRevert")).to_have_text("Use saved")
    await a.locator(".mxRevert").click()
    assert await run("!mix.dirty() && state.outputs[0].react_bands===4")
    await reverse.click()
    await q(".mxDiscard").click()
    assert await run("!mix.dirty()")

    # Direct source codes only respond to the selected source at nonzero gain.
    # A signal-only mix can still drive any of the four legacy post-mix lanes.
    await load(2)
    await run("""state.outputs[0].react_bands=16;
        Object.assign(state.outputs[1], {native:true, react_bands:511});
        state.outputs[1].details.order='k789'; syncMixer()""")
    await expect(a.locator(".mxNotice")).to_be_hidden()
    await expect(b.locator(".mxNotice")).to_contain_text("only in direct mode")
    await expect(b.locator(".mxFollow")).to_be_hidden()
    await b.locator(".mxExpand").click()
    await b.get_by_role("slider", name="Cinema · Spectrum gain").fill("0")
    await expect(b.locator(".mxNotice")).to_contain_text("Muted movement inputs · Spectrum")
    await b.locator('[data-mask="64"]').click()
    await expect(b.locator(".mxNotice")).to_contain_text("Transient + Spectrum")
    await expect(b.locator(".mxNotice")).to_contain_text("Advanced → Movement inputs")
    await expect(b.locator(".mxFollow")).to_be_hidden()
    await plan.click()
    await expect(b.locator(".mxFollow")).to_be_hidden()
    await apply.click()
    native = await run("state.outputs[1]")
    assert native["native"] and not native["enabled"]
    assert native["details"] == dict(details.DEFAULT["mix_keyhole"], order="k789", glide=44)
    assert all("details" not in patch for patch in await run("calls[0]"))
    engine.validate(native)
    # A newer movement edit wins over a stale Follow bands operation.
    await load(2)
    await plan.click()
    await b.locator(".mxFollow").click()
    await run("state.outputs[1].details.order='1234'; state.revision++; syncMixer()")
    await expect(apply).to_be_disabled()
    await expect(b.locator(".mxFollow")).to_be_hidden()
    await b.locator(".mxRevert").click()
    await expect(b.locator(".mxNotice")).to_be_hidden()
    await apply.click()
    assert await run("state.outputs[1].details.order==='1234'")
    assert await run("calls[0].every(c=>c.id!=='output1')")

    # A single visible layer can follow both lows without rewriting hidden layers.
    await load(3)
    await run("""state.outputs[2].composition.layers.forEach((l,i)=>{
        l.opacity=i<2 ? 100 : 0;
        l.source='treble';
    }); syncMixer()""")
    await c.locator('.mxSolo').click()
    await c.locator('[data-mask="1"]').focus()
    await p.keyboard.press("Enter")
    await c.locator('[data-mask="2"]').click()
    await c.locator(".mxFollow").click()
    await apply.click()
    assert await run("state.outputs[2].composition.layers.map(l=>l.source)") == [
        "treble",
        "all",
        "treble",
        "treble",
    ]
    await load(8)
    await run("""state.outputs[0].name='<b>Test</b>'+'W'.repeat(32);
        state.outputs[2].composition.layers.forEach(l=>l.mute=true);
        syncMixer()""")
    await expect(c).to_contain_text("All layers are muted")
    await expect(c.locator(".mxFollow")).to_be_hidden()
    await expect(a.locator(".mxName b b")).to_have_count(0)
    await plan.click()
    await a.locator(".mxExpand").click()
    for width in [320, 344, 390, 540, 672, 730, 794, 890, 1024, 1280, 1630]:
        await p.set_viewport_size({"width": width, "height": 850})
        errors_at_width = await run("""() => {
          const parent = document.getElementById('roomMixer');
          const {left,right}=parent.getBoundingClientRect();
          return [...parent.querySelectorAll('input, button')].filter(el=>{
              const r=el.getBoundingClientRect();
              return r.width && (r.left<left-1||r.right>right+1||
                 (el.matches('.mxSwitch')&&(r.width<43||r.height<43)));
          }).map(el=>el.outerHTML.slice(0,110));
        }""")
        assert not errors_at_width, (width, errors_at_width)
    assert not errors, errors
    print(
        "Output mixer passed · 1–8 outputs, layer and movement routing, native WLED, schema, mute, conflicts and 11 widths"
    )


async def integrated(browser):
    """Verify draft collisions and a real project save with no live output."""
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        path = root / "studio.json"
        cfg = project(3)
        cfg["outputs"][0]["enabled"] = False
        path.write_text(json.dumps(cfg))
        client = app.SpinFX(root)
        await client.start()
        try:
            async with TestServer(app.application(client), host="127.0.0.1") as server:
                p = await browser.new_page(
                    viewport=dict(width=390, height=850), has_touch=True
                )
                errors = []
                p.on("pageerror", lambda e: errors.append(str(e)))
                p.set_default_timeout(5000)
                await p.goto(str(server.make_url("/")))
                await p.wait_for_selector(".card")
                tap = p.tap
                q = p.locator
                await tap("#bandJump")
                await tap('button[aria-label="Solo Treble"]')
                await tap('[data-page="lights"]')
                await p.fill("#outName", "Uncommitted address form")
                await q(".mxPlans").get_by_text("Split bands", exact=True).tap()
                for row in await q(".mxRow").all():
                    await row.locator(".mxFollow").tap()
                await tap(".mxApply")
                await expect(q("#ask")).to_be_visible()
                await tap("#dismiss")
                await expect(q(".mxApply")).to_be_enabled()
                assert json.loads(path.read_text()) == cfg
                await tap(".mxApply")
                await tap("#acceptChoice")
                await expect(q(".mxStatus")).to_contain_text("Mix saved")
                after = json.loads(path.read_text())
                assert after["revision"] == cfg["revision"] + 1
                assert [o["react_bands"] for o in after["outputs"]] == [3, 4, 8]
                assert [o["details"].get("order") for o in after["outputs"]] == [
                    "kbkb",
                    "mmmm",
                    None,
                ]
                assert after["outputs"][0]["name"] == "Desk"
                assert all(not o["enabled"] for o in after["outputs"])
                assert after["audio"] == cfg["audio"]
                assert after["analysis"] == cfg["analysis"]
                await expect(q("#outName")).to_have_value("Uncommitted address form")
                await tap('[data-page="studio"]')
                await expect(q("#bandSummary")).to_have_text("Treble")
                await tap("#undo")
                await expect(q("#bandSummary")).to_have_text("Kick + Bass")
                await tap('[data-page="lights"]')
                await tap('.mxRow[data-output="output2"] .mxIdentity')
                await expect(q("#outName")).to_have_value("Kitchen")
                await expect(q("#protocol")).to_have_value("govee")
                await expect(q("#goveeHelp")).to_be_visible()
                await tap('.mxRow[data-output="output0"] .mxIdentity')
                await expect(q("#outName")).to_have_value("Uncommitted address form")
                assert not errors, errors
                await p.close()
                print(
                    "Studio integration passed · overlapping draft, one save, device form and protocol switch"
                )
        finally:
            await client.close()


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            executable_path=os.environ.get("SPINFX_CHROME")
        )
        try:
            page = await browser.new_page(
                viewport=dict(width=390, height=850), has_touch=True
            )
            await check(page)
            await page.close()
            await integrated(browser)
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
