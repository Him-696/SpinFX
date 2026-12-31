"""Creator trigger, fallback, audio toggle and persistence with inputs disabled."""

import json
import os

from playwright.sync_api import expect, sync_playwright

from isolated_studio import isolated_studio


def main():
    with isolated_studio() as (url, root), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
        page = browser.new_page(has_touch=True, viewport={"width": 320, "height": 740})
        errors = []
        page.set_default_timeout(8000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.goto(url)
        q = page.locator

        def choose(key, value):
            opt = q(f'#creator [data-key="{key}"][data-value="{value}"]')
            opt.tap()
            expect(opt).to_have_attribute("aria-pressed", "true")

        page.wait_for_selector(".card")
        q("[data-page=creator]").tap()
        q("#crName").fill("Bar lantern")
        choose("tab", "Sound")
        for trigger in ("beat", "bar", "peak"):
            choose("trigger", trigger)
            choose("missing", "hit")
            expect(q("#crTiming")).to_contain_text({"beat":"locally detected beats","bar":"estimate 4/4","peak":"locally detected transients"}[trigger])
            choose("missing", "strict")
            expect(q("#crTiming")).to_contain_text("stays dark")
            for width in (320, 390, 794, 1150):
                page.set_viewport_size({"width": width, "height": 800})
                assert page.evaluate("""()=>document.documentElement.scrollWidth<=innerWidth+1 &&
                    [...document.querySelectorAll('#crEditor button')].every(el=>
                      el.scrollWidth<=el.clientWidth+2 && el.getBoundingClientRect().right<=innerWidth+1)"""), width
        choose("trigger", "hit")
        expect(q("#crTiming")).to_have_count(0)
        choose("trigger", "bar")
        expect(q("#crTiming")).to_contain_text("estimate 4/4")
        choose("missing", "strict")
        q("#crEditor [data-op=audio]").tap()
        expect(q("#visualizer")).not_to_be_checked()
        expect(q("#sendspin")).not_to_be_checked()
        q("#visualizer").check()
        q("#saveAudio").tap()
        expect(q("#beatStatus")).to_contain_text("Waiting")
        q("[data-page=creator]").tap()
        expect(q("#crName")).to_have_value("Bar lantern")
        expect(q("#crTiming")).to_contain_text("No bar starts")
        q("#crSave").tap()
        expect(q("#crState")).to_have_text("Saved")
        cfg = json.loads((root / "studio.json").read_bytes())
        assert cfg["audio"]["visualizer"] and not cfg["audio"]["sendspin"]
        assert cfg["presets"]["Bar lantern"]["composition"]["layers"][0]["trigger"] == "bar_strict"
        assert not errors, errors
        browser.close()
        print("Three timed triggers, both fallback paths, four sizes, audio setup and saved layer passed.")


if __name__ == "__main__":
    main()
