"""Check nine-source output and split-strip routing in a disposable Studio."""
from copy import deepcopy
import os

from playwright.sync_api import expect, sync_playwright
from isolated_studio import isolated_studio
import composer
import engine


def check():
    cfg = deepcopy(engine.BASE)
    cfg["audio"]["sendspin"] = False
    first = cfg["outputs"][0]
    first.update(name="Desk", effect="mix_keyhole", pixels=120, gains=[1.2, 1, 1, .8])
    second = deepcopy(first)
    second.update(id="rear", name="Rear", effect="energy")
    second["composition"] = composer.describe()["templates"][0]
    for index, layer in enumerate(second["composition"]["layers"]):
        layer["source"] = "mix:33" if index == 0 else "bass"
    cfg["outputs"].append(second)
    with isolated_studio(cfg) as (url, _), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
        page = browser.new_page(viewport={"width": 375, "height": 800}, has_touch=True)
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.goto(url)
        q, tap = page.locator, page.tap
        q(".card").first.wait_for()
        tap("[data-page=lights]")
        desk = q('.mxRow[data-output="main"]')
        rear = q('.mxRow[data-output="rear"]')

        def outputs():
            return page.request.get(url + "api/state").json()["config"]["outputs"]

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        def apply():
            tap(".mxApply")
            expect(q(".mxStatus")).to_contain_text("Mix saved")
            return outputs()

        # Exercise the shared source bank using the real controls in an
        # offscreen draft. Every non-empty mask must be reachable from 15.
        assert page.evaluate("""() => {
            const root = document.createElement('div');
            let mask = 15;
            const sync = spinMixer.sourceBank(root, 'Test', () => mask, value => {mask=value;sync()});
            const switches = [...root.querySelectorAll('.mxSwitch')];
            if (switches.length !== 9) return false;
            for (let target = 1; target < 512; target++) {
                mask = 15;
                sync();
                root.querySelector('.mxSolo').click();
                for (const [i, b] of switches.entries()) if (target & (1 << i)) b.click();
                if (mask !== target || switches.some((b, i) =>
                    (b.getAttribute('aria-pressed') === 'true') !== !!(target & (1 << i)))) return false;
            }
            return true;
        }""")

        button("Desk Beat").tap()
        expect(button("Desk Kick")).to_have_attribute("aria-pressed", "true")
        button("Desk All 9").tap()
        expect(desk.locator('.mxSwitch[aria-pressed="true"]')).to_have_count(9)
        button("Desk 4 bands").tap()
        expect(desk.locator('.mxSwitch[aria-pressed="true"]')).to_have_count(4)
        button("Desk Solo").tap()
        button("Desk Beat").tap()
        expect(desk.locator(".mxFollow")).to_be_hidden()
        expect(desk.locator(".mxNotice")).to_be_hidden()
        button("Rear Solo").tap()
        button("Rear Transient").tap()
        button("Rear Loudness").tap()
        button("Rear Mids").tap()
        desk.locator(".mxExpand").tap()
        signals = ["Beat", "Downbeat", "Transient", "Spectrum", "Loudness"]
        gains = [135, 0, 275, 300, 50]
        for name, gain in zip(signals, gains):
            desk.get_by_role("slider", name=f"Desk · {name} gain").fill(str(gain))
        for width in [320, 375, 540, 794, 1024, 1440]:
            page.set_viewport_size({"width": width, "height": 850})
            assert desk.evaluate("""row => [...row.querySelectorAll('.mxBank button,.mxFader')]
                .every(el => el.scrollWidth <= el.clientWidth + 2)"""), width
        assert [o["react_bands"] for o in outputs()] == [15, 15]
        a, b = apply()
        assert a["react_bands"] == 16 and b["react_bands"] == 64 + 256 + 4
        assert a["gains"] == first["gains"] and a["signal_gains"] == [v / 100 for v in gains]
        assert b["signal_gains"] == [1] * 5
        desk.locator(".mxMute").tap()
        muted, saved_rear = apply()
        assert not any(muted["gains"] + muted["signal_gains"]) and saved_rear == b
        desk.locator(".mxMute").tap()
        assert apply() == [a, b]
        page.set_viewport_size({"width": 375, "height": 800})

        tap("#stripToggle")
        button("Strip 1 Spectrum").tap()
        button("Strip 1 Bass").tap()
        button("Strip 2 Solo").tap()
        button("Strip 2 Downbeat").tap()
        button("Strip 2 Loudness").tap()
        tap("#saveOutput")
        expect(q("#studio")).to_be_visible()
        saved = outputs()[0]
        assert saved["react_bands"] == 16 + 128 + 2
        assert [s["bands"] for s in saved["strips"]] == [16 + 128 + 2, 32 + 256]
        assert saved["signal_gains"] == a["signal_gains"]
        page.reload()
        q(".card").first.wait_for()
        tap("#stripEdit")
        expect(button("Strip 2 Downbeat")).to_have_attribute("aria-pressed", "true")
        expect(button("Strip 1 Loudness")).to_have_attribute("aria-pressed", "false")
        button("Desk Solo").tap()
        button("Desk Downbeat").tap()
        expect(desk).to_contain_text("Other strips can still respond")
        after, other = apply()
        assert [s["bands"] for s in after["strips"]] == [32, 32 + 256]
        assert other == b
        # Follow bands must leave independent Creator sources alone. A layer
        # can still listen to Kick and Downbeat when Studio's mix is silent.
        button("Rear Solo").tap()
        button("Rear Treble").tap()
        rear.locator(".mxFollow").tap()
        rear.locator(".mxExpand").tap()
        rear.get_by_role("slider", name="Rear · Treble gain").fill("0")
        expect(rear).to_contain_text("Layers with their own inputs can still light up")
        expect(rear.locator(".mxMute")).to_have_text("Mute")
        _, rerouted = apply()
        layers = rerouted["composition"]["layers"]
        assert layers[0]["source"] == "mix:33"
        assert all(layer["source"] == "treble" for layer in layers[1:])
        rear.locator(".mxMute").tap()
        _, muted = apply()
        assert not any(muted["gains"] + muted["signal_gains"])
        rear.locator(".mxMute").tap()
        assert apply() == [after, rerouted]
        assert not errors, errors
        browser.close()
        print("Output and strip routing passed · 511 mixes, independent outputs, gains, mute, persistence")


if __name__ == "__main__":
    check()
