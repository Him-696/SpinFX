"""Controller edits on a touch viewport with fake WLED responses and no lamps."""

import os

from playwright.sync_api import sync_playwright, expect
from isolated_studio import isolated_studio


def check():
    with isolated_studio() as (url, _), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
        page = browser.new_page(viewport=dict(width=344, height=838), has_touch=True)
        page.set_default_timeout(6800)
        q, tap = page.locator, page.tap
        errors, checks, discoveries = [], [], []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def state():
            return page.request.get(url + "api/state").json()["config"]

        def discover(route):
            discoveries.append(route.request.method)
            route.fulfill(json=dict(hosts=[] if len(discoveries) == 1 else ["127.0.0.7"]))

        def controller(route):
            checks.append(route.request.post_data_json["host"])
            if len(checks) == 1:
                route.fulfill(status=400, body="No WLED response.")
                return
            route.fulfill(
                json=dict(
                    name="Local test",
                    ver="simulated",
                    pixels=180,
                    ms=7,
                    wifi=88,
                    receiver_fps=58,
                    live=True,
                    protocol="DDP",
                    sender="127.0.0.9",
                )
            )

        # The find and check actions stop at these handlers. No actual network
        # discovery, device requests, output enable or Bluetooth activity.
        page.route("**/api/discover", discover)
        page.route("**/api/check", controller)
        page.goto(url)
        page.wait_for_selector(".card")
        initial = state()
        assert not any(o["enabled"] or o["host"] for o in initial["outputs"])
        tap("#setup")
        tap("#discover")
        expect(q("#checked")).to_contain_text("No devices found")
        tap("#discover")
        tap("#found button")
        assert discoveries == ["POST", "POST"]
        expect(q("#host")).to_have_value("127.0.0.7")
        tap("#check")
        expect(q("#checked")).to_have_text("No WLED response.")
        tap("#check")
        expect(q("#checked")).to_contain_text("DDP active from 127.0.0.9")
        expect(q("#checked")).to_contain_text("WLED 58 fps")
        expect(q("#pixels")).to_have_value("180")
        assert checks == ["127.0.0.7"] * 2
        page.fill("#rows", "16")
        expect(q("#mapLabel")).to_contain_text("divides")
        tap("#saveOutput")
        expect(q("#notice")).to_contain_text("Rows must divide")
        assert state() == initial

        page.fill("#rows", "4")
        tap("#choose-mode")
        tap("#choiceItems [data-value=rgbw]")
        page.check("#serpentine")
        expect(q("#mapLabel")).to_have_text("45 × 4 · Alternating rows")
        # Sample actual canvas pixels. The yellow-to-coral map must turn around
        # on even rows. This is wiring guidance only and cannot set lamp colour.
        colour_runs = q("#map").evaluate("""canvas => {
            const {width: w, height: h} = canvas;
            const data = canvas.getContext('2d').getImageData(0, 0, w, h).data;
            const cell = Math.min(h * .9 / 4, w * .96 / 45);
            return Array.from({length:4}, (_, y) => {
                const row = Math.floor(h / 2 + (y - 1.6) * cell);
                const green = [];
                for (let x=0; x<w; x++) {
                    const i = (row*w + x)*4;
                    if (data[i+3] > 240) green.push(data[i+1]);
                }
                return [green[0],green.at(-1)];
            });
        }""")
        assert abs(colour_runs[0][0] - 218) <= 1
        assert abs(colour_runs[-1][0] - 108) <= 1
        assert [a > b for a, b in colour_runs] == [True, False, True, False]
        tap("#lights .tuningSheet summary")
        latency = page.get_by_label("Playback · Check controller latency", exact=True)
        expect(latency).to_be_checked()
        q("#deviceSettings").get_by_text(
            "Check controller latency", exact=True
        ).tap()
        expect(latency).not_to_be_checked()
        tap("[data-protocol=govee]")
        expect(q("#mode")).to_have_value("rgb")
        expect(q("#modeHelp")).to_contain_text("whole lamp")
        expect(q("#serpentine")).not_to_be_checked()
        expect(q("#checked")).to_have_text("")
        expect(q("#found button")).to_have_count(0)
        expect(latency).to_be_hidden()
        tap('#deviceSettings [aria-label="Reset Playback"]')
        expect(latency).to_be_hidden()
        assert state() == initial

        # Switch away with the Govee form open. The WLED form's channel profile
        # and row direction must be restored on just this output.
        tap("#add")
        expect(q(".mxRow")).to_have_count(2)
        expect(q("#protocol")).to_have_value("wled")
        expect(q("#mode")).to_have_value("rgb")
        expect(q("#serpentine")).not_to_be_checked()
        expect(latency).to_be_checked()
        tap('.mxRow[data-output="main"] .mxIdentity')
        expect(q("#protocol")).to_have_value("govee")
        tap("[data-protocol=wled]")
        expect(q("#mode")).to_have_value("rgbw")
        expect(q("#serpentine")).to_be_checked()
        expect(latency).not_to_be_checked()
        tap("#saveOutput")
        expect(q("#studio")).to_be_visible()
        first, second = state()["outputs"]
        assert first["mode"] == "rgbw" and first["serpentine"]
        assert first["host"] == "127.0.0.7" and not first["device"]["watch_latency"]
        assert not first["enabled"] and not second["enabled"]
        tap("[data-page=lights]")
        tap(f'.mxRow[data-output="{second["id"]}"] .mxIdentity')
        tap("[data-protocol=govee]")
        page.fill("#host", first["host"])
        tap("#saveOutput")
        expect(q("#notice")).to_contain_text("Use each controller address only once")
        assert state()["outputs"] == [first, second]
        page.fill("#host", "127.0.0.8")
        tap("#saveOutput")
        expect(q("#ambientOut")).to_be_visible()
        assert not state()["outputs"][1]["enabled"]
        tap("[data-page=signal]")
        expect(q("#send")).to_contain_text("Govee LAN")
        expect(q("#send")).to_contain_text("Up to 5 changes/s")
        expect(q("#timingHint")).to_contain_text("whole lamp")
        expect(q("#linkPanel")).to_be_hidden()
        tap("#choose-target")
        expect(q(f'#choiceItems [data-value="{second["id"]}"]')).to_contain_text(
            "Govee LAN · whole light"
        )
        tap("#choiceItems [data-value=main]")
        expect(q("#send")).to_contain_text("127.0.0.7")
        expect(q("#timingHint")).to_contain_text("check WLED and the connection")
        expect(q("#timingHint")).to_contain_text("Ping cannot confirm frame arrival")
        expect(q("#linkPanel")).to_have_attribute("data-state", "off")
        expect(q("#linkPanel")).to_be_visible()
        assert not errors, errors
        assert not any(o["enabled"] for o in state()["outputs"])
        browser.close()
        print(
            "Mock WLED discovery and check, layout and duplicate-address errors, "
            "protocol and per-output draft retention, playback reset and two "
            "protocol-specific diagnostic views passed."
        )


if __name__ == "__main__":
    check()
