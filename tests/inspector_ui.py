"""Exercise WLED segments using local Playwright interception, no device I/O."""
import os

from playwright.sync_api import expect, sync_playwright
from isolated_studio import isolated_studio
from test_wled_inspect import controller
from wled_inspect import snapshot


def check():
    with isolated_studio() as (url, _), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
        page = browser.new_page(viewport=dict(width=344, height=838), has_touch=True)
        page.set_default_timeout(5500)
        q, tap = page.locator, page.tap
        errors, calls, delayed = [], [], []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def state():
            return page.request.get(url+"api/state").json()["config"]

        host = "127.0.0.8"
        raw = controller()
        raw["state"]["seg"][0]["n"] = "<i>Test name</i>"
        raw["state"]["seg"].extend([
            dict(start=0, stop=180, id=3, n="Whole strip"),
            dict(start=10, stop=11, id=4, rev=True, n="Reversed"),
        ])

        def fake_read(route):
            assert route.request.method == "POST"
            assert route.request.post_data_json == {"host": host}
            calls.append(host)
            if len(calls) == 1:
                route.fulfill(status=400, body="No reply from the test fixture.")
            elif len(calls) == 2:
                delayed.append(route)
            else:
                route.fulfill(json=dict(snapshot(raw), host=host, ms=12))

        page.route("**/api/wled-inspect", fake_read)
        page.goto(url)
        page.wait_for_selector(".card")
        initial = state()
        assert not any(o["enabled"] or o["host"] for o in initial["outputs"])
        tap("#setup")
        tap("#wiPanel > summary")
        tap("#wiRead")
        expect(q(".wiResult")).to_contain_text("Enter the WLED address")
        assert not calls
        page.fill("#host", host)
        page.fill("#pixels", "180")
        tap("#wiRead")
        expect(q(".wiResult")).to_contain_text("No reply")
        tap("#wiRead")
        expect(q("#wiRead")).to_be_disabled()
        page.fill("#host", "")
        delayed.pop().fulfill(json=dict(snapshot(raw), host=host, ms=222))
        expect(q("#wiRead")).to_be_enabled()
        expect(q(".wiResult")).to_have_text("")
        page.fill("#host", host)
        tap("#wiRead")
        expect(q("#wiCreate")).to_be_disabled()
        expect(q(".wiReason")).to_contain_text("Save the matching")
        assert initial == state()
        tap("#saveOutput")
        expect(q("#studio")).to_be_visible()
        saved = state()
        tap('[data-page="creator"]')
        page.fill("#crName", "Keep my draft")
        expect(q("#crState")).to_have_text("Edited")
        tap('[data-page="lights"]')
        tap("#wiPanel > summary")
        raw["state"]["lor"] = 1
        tap("#wiRead")
        expect(q(".wiReason")).to_contain_text("overriding realtime")
        expect(q("#wiCreate")).to_be_disabled()
        raw["state"]["lor"] = 0
        raw["info"]["leds"]["matrix"] = dict(w=18, h=10)
        tap("#wiRead")
        expect(q(".wiReason")).to_contain_text("Matrix")
        del raw["info"]["leds"]["matrix"]
        page.fill("#rows", "4")
        tap("#wiRead")
        expect(q(".wiReason")).to_contain_text("one row")
        page.fill("#rows", "1")
        tap("#lights .tuningSheet summary")
        page.fill("#segments", "0-25")
        tap("#wiRead")
        expect(q(".wiReason")).to_contain_text("remap")
        page.fill("#segments", "")
        original_segments = raw["state"]["seg"]
        raw["state"]["seg"] = [dict(id=i, start=i*20, stop=i*20+20) for i in range(9)]
        tap("#wiRead")
        expect(q(".wiZone")).to_have_count(9)
        for i in range(8):
            tap(f".wiZone input[value='{i}']")
        expect(q("#wiCreate")).to_be_enabled()
        tap(".wiZone input[value='8']")
        expect(q("#wiCreate")).to_be_disabled()
        expect(q(".wiReason")).to_contain_text("no more than eight")
        raw["state"]["seg"] = original_segments
        tap("#wiRead")
        expect(q(".wiZone")).to_have_count(5)
        expect(q(".wiLive")).to_contain_text("DDP active from 10.1.2.3")
        expect(q(".wiList")).to_contain_text("<i>Test name</i>")
        expect(q(".wiList i")).to_have_count(0)
        expect(q(".wiFacts")).to_contain_text("890 mA")
        tap(".wiGuide summary")
        expect(q(".wiGuide")).to_contain_text("gamma correction")
        expect(q(".wiZone input[value='4']")).to_be_disabled()
        for width in (320, 344, 794, 1440):
            page.set_viewport_size(dict(width=width, height=840))
            assert q("#wiPanel").evaluate("e=>e.scrollWidth <= e.clientWidth + 1"), width
        page.set_viewport_size(dict(width=344, height=840))
        for i in (0, 1, 2, 3):
            tap(f".wiZone input[value='{i}']")
        expect(q(".wiReason")).to_contain_text("overlap")
        expect(q("#wiCreate")).to_be_disabled()
        tap(".wiZone input[value='3']")
        expect(q(".wiReason")).to_contain_text("3 of 8")
        for button in ("#dismiss", "#acceptChoice"):
            tap("#wiCreate")
            expect(q("#askTitle")).to_contain_text("new Creator draft")
            tap("#acceptChoice")
            expect(q("#askTitle")).to_have_text("Replace this Creator draft?")
            tap(button)
            if button == "#dismiss":
                expect(q("#lights")).to_be_visible()
                expect(q("#crName")).to_have_value("Keep my draft")
                assert state() == saved

        expect(q("#creator")).to_be_visible()
        expect(q("#crName")).to_have_value("WLED zones")
        expect(q("#crCount")).to_have_text("3 / 8")
        expect(q('#crLanes [data-lane="1"]')).to_contain_text("LED 61–120")
        tap('#creator [data-op="undo"]')
        expect(q("#crName")).to_have_value("Keep my draft")
        tap('#creator [data-op="redo"]')
        expect(q("#crName")).to_have_value("WLED zones")
        tap('#crTabs [data-value="Zone"]')
        expect(q("#cr-start")).to_have_value("1")
        expect(q("#cr-end")).to_have_value("60")
        tap('#creator [data-step="end"][data-by="-1"]')
        expect(q("#cr-end")).to_have_value("59")
        tap('#creator [data-step="end"][data-by="1"]')
        expect(q("#cr-end")).to_have_value("60")
        assert state() == saved
        tap("#crSave")
        expect(q("#crState")).to_have_text("Saved")
        config = state()
        layers = config["presets"]["WLED zones"]["composition"]["layers"]
        assert [l["source"] for l in layers] == ["kick", "bass", "mids"]
        assert [l["pixel_zone"] for l in layers] == [[180, a, a+60] for a in (0,60,120)]
        assert config["outputs"] == saved["outputs"]
        tap('#creator [data-step="end"][data-by="-1"]')
        tap("#crSave")
        expect(q("#askTitle")).to_contain_text("WLED zones")
        tap("#dismiss")
        expect(q("#crState")).to_have_text("Edited")
        assert state() == config
        tap('[data-page="lights"]')
        tap("[data-protocol=govee]")
        expect(q("#wiPanel")).to_be_hidden()
        tap("[data-protocol=wled]")
        expect(q("#wiPanel")).to_be_visible()
        assert not errors, errors
        browser.close()
        print("WLED snapshot, stale/error handling, blocked imports, consent, undo, "
              "exact LED ranges, preset save and responsive layout passed.")


if __name__ == "__main__":
    check()
