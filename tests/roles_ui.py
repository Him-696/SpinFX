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
            p = await b.new_page(viewport=dict(width=1050, height=944), has_touch=True)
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
            await expect(q("#roleMap, #roleRows, #routeAll, #restoreRoles")).to_have_count(0)

            # Exercise the real controls on every eligible effect. Use one
            # browser round-trip per effect and touch/keyboard on the flows below.
            async def exercise_movement(effect):
                await p.evaluate("""effect => {
                    const get = selector => {
                        const item = document.querySelector(selector);
                        if (!item) throw Error(effect.id + ' missing ' + selector);
                        return item;
                    };
                    const use = selector => {
                        const item = get(selector);
                        if (item.disabled || !item.getClientRects().length)
                            throw Error(effect.id + ' unavailable ' + selector);
                        item.click();
                    };
                    const order = () => Array.from({length: 4}, (_, i) =>
                        get('#movement-' + i).value).join('');
                    const check = (ok, message) => {
                        if (!ok) throw Error(effect.id + ' ' + message);
                    };
                    use('[data-effect="' + effect.id + '"]');
                    use('#advancedToggle');
                    use('#groupRail button.advSpecific');
                    const panel = get('#pages #movementInputs');
                    if (!panel.open) use('#movementInputs > summary');
                    check(panel.querySelectorAll('.movementRow').length === 4, 'movement count');
                    check(order() === 'kbmh', 'initial order ' + order());
                    effect.roles.forEach((role, i) => {
                        const row = get('#movement-' + i).closest('.movementRow');
                        check(row.textContent.includes(role), 'missing movement name ' + role);
                        check(get('#movement-' + i).options.length === 10, 'source count');
                    });
                    use('#choose-movement-0');
                    use('#choiceItems [data-value="4"]');
                    check(order() === '4bmh', 'unrelated movements changed ' + order());
                    check(get('#desc').textContent.includes('Treble → ' + effect.roles[0]),
                          'description ' + get('#desc').textContent);
                    check(get('#bandSummary').textContent === '4 bands', 'assignment changed mix');
                    use('#resetMovements');
                    check(order() === 'kbmh', 'reset ' + order());
                    use('#backToStudio');
                }""", {key: effect[key] for key in ("id", "roles")})

            assert len(fx_ensemble.EFFECTS) == 72
            for layout, label in (("matrix", "Matrix"), ("strip", "LED strip")):
                await q("#filters").get_by_role("button", name=label, exact=True).click()
                for effect in fx_ensemble.EFFECTS:
                    if effect["layout"] == layout:
                        await exercise_movement(effect)

            async def movements():
                await p.tap("#advancedToggle")
                await p.tap("#groupRail button.advSpecific")
                panel = q("#pages #movementInputs")
                if not await panel.evaluate("el => el.open"):
                    await panel.locator("summary").first.tap()
                await expect(panel.locator(".movementRow")).to_have_count(4)
                return panel

            async def assign(index, value):
                await p.tap(f"#choose-movement-{index}")
                await p.tap(f'#choiceItems [data-value="{value}"]')
                await expect(q(f"#movement-{index}")).to_have_value(value)

            await p.set_viewport_size(dict(width=360, height=915))
            await p.tap('[data-effect="mix_aftershock"]')
            await p.tap("#bandJump")
            await expect(q("#movementJump")).to_be_hidden()
            # Tapping the name toggles just that band, including at the default mask.
            await p.tap('#mixers [data-mask="1"]')
            await expect(q("#bandSummary")).to_have_text("Bass + Mids + Treble")
            await p.tap('#mixers [data-mask="1"]')
            await expect(q("#bandSummary")).to_have_text("4 bands")
            await p.tap('button[aria-label="Solo Bass"]')
            await p.tap('#mixers [data-mask="8"]')
            await expect(q("#bandSummary")).to_have_text("Bass + Treble")
            panel = await movements()
            await assign(0, "2")
            await assign(2, "3")
            # Muted assignment is a saved choice. It must not enable its source.
            muted = q("#movementInputs .movementRow.isMuted #movement-2")
            await expect(muted).to_have_count(1)
            await expect(q("#bandSummary")).to_have_text("Bass + Treble")
            for width in (320, 360, 412, 712, 1024, 1440):
                await p.set_viewport_size(dict(width=width, height=915))
                assert await p.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), width
                buttons = panel.locator(".movementRow button.choiceTrigger")
                await expect(buttons).to_have_count(4)
                for el in await buttons.all():
                    box = await el.bounding_box()
                    assert box and box["width"] >= 44 and box["height"] >= 44, (width, box)
                if width == 360 and os.getenv("SPINFX_TEST_IMAGE"):
                    await panel.screenshot(path=os.environ["SPINFX_TEST_IMAGE"])
            # Follow the link both ways. Re-enabling Mids should clear the
            # custom-assignment warning without replacing the direct Mids route.
            await panel.get_by_role("button", name="Sound mix").tap()
            await expect(q("#bandSwitches")).to_be_focused()
            await expect(q("#movementJump")).to_contain_text("1 muted")
            await click('#mixers [data-mask="4"]')
            await expect(q("#movementJump")).not_to_contain_text("muted")
            await q("#movementJump").tap()
            await expect(panel.locator("summary").first).to_be_focused()
            await expect(q("#choose-movement-2")).to_be_visible()
            await expect(muted).to_have_count(0)
            await expect(q("#movement-2")).to_have_value("3")
            await assign(2, "m")
            await click("#backToStudio")
            await click('#mixers [data-mask="4"]')
            await expect(q("#bandSummary")).to_have_text("Bass + Treble")
            await movements()
            for name, val in (
                ("Aftershocks", "7"),
                ("Motion smoothing", "44"),
                ("Spread", "83"),
            ):
                control = p.get_by_label("Aftershock · " + name + " value", exact=True)
                await control.fill(val)
                await control.press("Enter")
            await click("#backToStudio")
            await expect(q("#mix")).to_be_visible()
            await expect(q("#desc")).to_contain_text("Bass → Fault opening")
            await click('[data-tab="saved"]')
            await p.fill("#presetName", "Aftershock club")
            await click("#store")
            await expect(q('[aria-label="Load Aftershock club"]')).to_be_visible()
            assert client.cfg["outputs"][0] == out
            preset = client.cfg["presets"]["Aftershock club"]
            assert preset["react_bands"] == 10 and preset["details"]["order"] == "2bmh"
            assert [preset["details"][k] for k in ("shape", "glide", "texture")] == [
                7,
                44,
                83,
            ]
            await p.reload()
            await click('[data-tab="saved"]')
            await click('[aria-label="Load Aftershock club"]')
            await click("#bandJump")
            await expect(q("#bandSummary")).to_have_text("Bass + Treble")
            await movements()
            await expect(q("#movement-0")).to_have_value("2")
            await click("#backToStudio")
            await click("#unity")
            await expect(q("#bandSummary")).to_have_text("4 bands")
            await movements()
            await expect(q("#movement-0")).to_have_value("2")
            await q("#resetMovements").press("Enter")
            for i, value in enumerate("kbmh"):
                await expect(q(f"#movement-{i}")).to_have_value(value)
            await expect(q("#movementInputs .isMuted")).to_have_count(0)
            assert await q("#movementJump").evaluate("el => el.hidden")
            if not await panel.evaluate("el => el.open"):
                await panel.locator("summary").first.tap()
            await assign(3, "3")
            await click("#backToStudio")
            await click("#apply")
            await expect(q("#apply")).to_be_disabled()
            active = client.cfg["outputs"][0]
            assert (
                active["details"]["order"] == "kbm3"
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
            await movements()
            await expect(q("#movement-3")).to_have_value("3")
            await click("#backToStudio")
            await click('[data-effect="energy"]')
            await click("#advancedToggle")
            await click("#groupRail button.advSpecific")
            await expect(q("#pages #movementInputs")).to_be_hidden()
            assert not errors, errors
            await b.close()
            print(
                "72 movement editors. Reusing, restoring, muting, preset reload, apply, disabled output and 6 widths passed."
            )
    finally:
        await client.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(run(Path(root)))
