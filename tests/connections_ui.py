"""Exercise the setup guide against loopback and synthetic in-browser snapshots."""

import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from isolated_studio import isolated_studio

with isolated_studio() as (url, _), sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get("SPINFX_CHROME"),
        args=["--disable-dev-shm-usage"],
    )
    page = browser.new_page(viewport={"width": 1170, "height": 920}, has_touch=True)
    errors, external, writes = [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: writes.append(r.url) if r.method != "GET" else None)

    def only_local(route):
        if route.request.url.startswith(url):
            return route.continue_()
        external.append(route.request.url)
        route.abort()

    page.route("**/*", only_local)
    page.set_default_timeout(3500)
    page.goto(url)
    page.locator(".card").first.wait_for()
    page.click("[data-page=audio]")
    page.fill("#player", "Draft player")
    state = page.request.get(url + "api/state").json()["config"]
    expect(page.locator("#cxBody")).to_be_hidden()
    page.click("#cxAudioGuide")
    summary = page.locator("#cxGuide > summary")
    expect(summary).to_be_focused()
    expect(page.locator("#connectors #cxBody")).to_be_visible()
    summary.press("Enter")
    expect(page.locator("#cxBody")).to_be_hidden()
    summary.press("Enter")
    expect(page.locator("#cxBody")).to_be_visible()
    status = page.locator("#cxHead")
    expect(status).to_have_text("Sendspin off")
    expect(page.locator("#routes, #cxApps, #audioFast")).to_have_count(0)
    expect(page.get_by_text("Other apps", exact=True)).to_have_count(0)
    for mode, keys in [("in", "spotify tidal youtube sonos phone computer shield mic group bluetooth android air tab pcm"), ("out", "strip native govee hue")]:
        page.tap("[data-cx-mode=" + mode + "]")
        assert page.locator("[data-cx]").count() == len(keys.split())
        for key in keys.split():
            button = page.locator("[data-cx=" + key + "]")
            expect(button.locator("svg")).to_have_count(1)
            button.tap()
            expect(button).to_have_attribute("aria-pressed", "true")
            expect(page.locator("#cxSteps li")).to_have_count(3)
            expect(page.locator("#cxFlow li")).to_have_count(3)
            expect(page.locator("#cxTrouble p")).to_be_hidden()
            page.click("#cxTrouble summary")
            expect(page.locator("#cxTrouble p")).to_be_visible()
            doc = page.locator("#cxDoc")
            if key in ("spotify", "mic"):
                expect(doc).to_be_hidden()
                assert doc.get_attribute("href") is None
            else:
                assert doc.get_attribute("href").startswith("https://")
                assert set(doc.get_attribute("rel").split()) >= {"noopener", "noreferrer"}
                assert doc.get_attribute("target") == "_blank"
            if key == "bluetooth":
                expect(status).to_have_text("Home Assistant required")
            if key == "strip":
                expect(status).to_have_text("Address needed")
            page.click("#cxJump")
            if key in ("strip", "native", "govee"):
                expect(page.locator("#lights")).to_be_visible()
                if key == "native":
                    expect(page.locator("#nativeMode summary")).to_be_focused()
                page.click("[data-page=audio]")
            else:
                expect(page.locator("#" + {"bluetooth": "btTitle", "tab": "share",
                                            "phone": "btTitle", "shield": "btTitle", "mic": "mic",
                                            "youtube": "share", "computer": "share", "pcm": "udp"}.get(key, "sendspin"))).to_be_focused()
            expect(page.locator("#player")).to_have_value("Draft player")
            page.click("[data-page=connectors]")
    page.click("#cxDiag")
    expect(page.locator("#signal")).to_be_visible()
    page.click("[data-page=connectors]")
    page.click("[data-cx-mode=in]")
    expect(page.locator("[data-cx=pcm]")).to_have_attribute("aria-pressed", "true")
    page.click("#cxTerminal summary")
    expect(page.locator("#cliPanel")).to_be_visible()
    expect(page.get_by_text("SpinFX only prepares the commands.", exact=False)).to_be_visible()
    page.click("#cxTerminal summary")
    page.click("[data-cx=tidal]")
    page.click("#cxTrouble summary")
    page.click("#cxRelated [data-cx-guide=bluetooth]")
    expect(page.locator("#cxTitle")).to_be_focused()
    expect(page.locator("[data-cx=bluetooth]")).to_have_attribute("aria-pressed", "true")
    page.click("[data-cx=tidal]")
    for width in (320, 360, 390, 520, 740, 780, 794, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 915})
        assert page.eval_on_selector("#connections", "(el) => el.scrollWidth <= el.clientWidth + 1"), width
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), width
        assert page.locator("[data-cx]").evaluate_all("""buttons => buttons.every(b =>
          b.offsetHeight >= 44 && b.offsetWidth >= 44 && b.scrollWidth <= b.clientWidth + 1 &&
          b.querySelector('span').scrollWidth <= b.querySelector('span').clientWidth + 1)"""), width
        if "SPINFX_SHOTS" in os.environ and width in (320, 390, 794, 1024, 1440):
            page.locator("#connections").screenshot(
                path=str(Path(os.environ["SPINFX_SHOTS"], "connections-%d.png" % width))
            )
    assert page.request.get(url + "api/state").json()["config"] == state
    assert not errors and not external and not writes, (errors, external, writes)

    # Only synthetic packets reach this detached view, including failure and idle states.
    fixture = browser.new_page()
    fixture.set_default_timeout(1500)
    fixture.on("pageerror", lambda e: errors.append(str(e)))
    fixture.set_content('<section id="audio"><div id="connections"></div></section>')
    fixture.add_script_tag(path=str(Path(__file__).resolve().parents[1] / "spinfx/studio/connections.js"))
    expect(fixture.locator("#cxBody")).to_be_visible()
    fixture.evaluate("""() => {
        window.now = 0;
        performance.now = () => now;
        window.tick = (changes={}) => {
          now += 250;
          const cfg = {audio:{sendspin:true,udp:true,name:"<i>Player</i>"},revision:1,
            outputs:[{id:"a",enabled:true,protocol:"wled",name:"<i>LED</i>",host:"192.0.2.3",...changes.out}]};
          spinConnections.update({revision:changes.revision||1, audio:{source:"idle",...changes.audio},
            outputs:[{id:"a", send_state:"Sending",...changes.tx}]},cfg,"a",changes.bt,true);
        }
    }""")

    def tick(label, **changes):
        fixture.evaluate("(data)=>tick(data)", changes)
        expect(fixture.locator("#cxHead")).to_have_text(label)
        assert fixture.locator("#cxMessage i").count() == 0

    tick("Waiting for Music Assistant")
    tick("Matching clocks", audio={"connected": True})
    tick("Connected to Sendspin", audio={"connected": True, "synced": True})
    tick("Receiving Sendspin audio", audio={"connected": True, "synced": True, "source": "sendspin"})
    tick("Project changed", revision=2)
    fixture.click("[data-cx=spotify]")
    tick("Speakers only")
    fixture.click("[data-cx=tidal]")
    tick("Current input", audio={"source": "sendspin"})
    tick("Another input active", audio={"source": "microphone"})
    fixture.click("[data-cx=mic]")
    tick("Microphone off")
    fixture.click("[data-cx=bluetooth]")
    tick("Receiving audio", audio={"source": "bluetooth"})
    tick("Lights-only player active", audio={"source": "toothspin"})
    tick("Bluetooth off", bt={"enabled": False})
    tick("Check ToothSpin", bt={"enabled": True, "audio": {"error": "unavailable"}})
    tick("Receiver ready", bt={"enabled": True, "audio": {"ready": True}})
    fixture.click("[data-cx=pcm]")
    tick("Receiver unavailable")
    tick("Receiving local PCM", audio={"udp_listening": True, "source": "udp"})
    fixture.click("[data-cx-mode=out]")
    tick("Sending")
    tick("Check Diagnostics", tx={"error": "offline"})
    fixture.click("[data-cx=native]")
    tick("SpinFX output is on")
    tick("Output stopped", out={"enabled": False})
    tick("Reserved for WLED", out={"enabled": False, "native": True})
    fixture.click("[data-cx=govee]")
    tick("Select a Govee output")
    tick("Sending", out={"protocol": "govee"})
    fixture.evaluate("now += 5000")
    expect(fixture.locator("#cxHead")).to_have_text("Waiting for Studio")
    assert not errors, errors
    browser.close()
print("Connections passed · 18 guides, draft retention, local-only, 9 widths and synthetic statuses")
