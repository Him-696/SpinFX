"""Exercise Audio in an isolated studio. Bluetooth and HA use local responses."""

from playwright.sync_api import sync_playwright, expect
import os
from pathlib import Path

from isolated_studio import isolated_studio

with isolated_studio() as (url, _), sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get("SPINFX_CHROME"),
        args=["--disable-dev-shm-usage"],
    )
    page = b.new_page(viewport={"width": 1300, "height": 935})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(5000)

    def state():
        return page.request.get(url + "api/state").json()["config"]

    def shot(name):
        if "SPINFX_SHOTS" in os.environ:
            page.screenshot(path=str(Path(os.environ["SPINFX_SHOTS"], name + ".png")))

    def audio():
        page.goto(url)
        page.locator(".card").first.wait_for()
        page.locator('[data-page="audio"]').click()

    audio()
    ini = state()
    assert all(not o["enabled"] and not o["host"] for o in ini["outputs"])
    assert not ini["audio"]["sendspin"]
    for k in ["btSwitch", "btSetup", "btInstall", "saveAudio", "share", "btMainName"]:
        expect(page.locator("#" + k)).to_be_visible()
    expect(page.locator("#btLinks")).to_be_hidden()
    switch = page.get_by_role("switch", name="ToothSpin lights-only receiver")
    expect(switch).to_have_attribute("aria-checked", "false")
    wait = page.get_by_text
    # Open each built-in setup guide without following any external links.
    page.click("#cxAudioGuide")
    guides = page.locator("#cxChoices [data-cx]")
    assert guides.count() == 14
    for guide in guides.all():
        guide.click()
        expect(guide).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#cxSteps")).to_be_visible()
    page.click("[data-page=audio]")
    for key in ["sendspin","btTitle","share","udp","cxAnalysis"]:
        page.click(f".cxIndex [data-cx-jump={key}]")
        expect(page.locator("#"+key)).to_be_focused()
    expect(page.locator("#analyserSettings")).to_be_visible()
    page.click("#cxAnalysis")
    page.click("[data-cx-guide=bluetooth]")
    expect(page.locator("[data-cx=bluetooth]")).to_have_attribute("aria-pressed","true")
    page.click(".cxShortcuts [data-cx-jump=btTitle]")
    expect(page.locator("#btTitle")).to_be_focused()

    # Do not open a microphone or a PCM socket. Verify the form state, reject
    # an incomplete local sender, then close the unused routes before saving.
    page.check("#udp")
    expect(page.locator("#peerField")).to_be_visible()
    page.fill("#peer", "invalid")
    page.click("#saveAudio")
    expect(page.locator("#notice")).to_contain_text("PCM audio sender")
    page.uncheck("#udp")
    expect(page.locator("#peerField")).to_be_hidden()
    page.check("#mic")
    page.click("[data-page=signal]")
    page.click("[data-page=audio]")
    expect(page.locator("#mic")).to_be_checked()
    page.uncheck("#mic")
    assert state() == ini
    page.fill("#server", "http://127.0.0.1")
    page.click("#saveAudio")
    expect(page.locator("#notice")).to_contain_text("WebSocket address")
    assert state() == ini

    # Simulate selecting a browser tab without audio. No screen is captured.
    page.evaluate("navigator.mediaDevices.getDisplayMedia=async()=>new MediaStream()")
    page.click("#share")
    expect(page.locator("#notice")).to_contain_text("Share audio enabled")
    expect(page.locator("#share")).to_have_text("Share tab audio")
    page.locator("#server").fill("ws://127.0.0.1:59954/sendspin")
    page.locator("#saveAudio").click()
    wait("Audio settings saved").wait_for()
    expect(page.locator("#peer")).to_have_value("")
    page.locator("#player").fill("Draft main")
    switch.click()
    expect(switch).to_have_attribute("aria-checked", "true")
    expect(page.locator("#btOffset")).to_be_visible()
    assert state()["audio"]["name"] == ini["audio"]["name"]
    expect(page.locator("#player")).to_have_value("Draft main")
    for value in ["3001", "-3001", "", "0.1"]:
        page.fill("#btOffset", value)
        page.click("#btSet")
        assert state()["audio"]["toothspin_offset_ms"] == 0
    page.fill("#btOffset", "-90")
    page.click("#btSet")
    wait("Lights-only offset saved").wait_for()
    assert state()["audio"]["toothspin_offset_ms"] == -90
    # Global saving must neither reject nor commit an unfinished player offset.
    for pos, value in enumerate(("", "245")):
        page.fill("#btOffset", value)
        page.fill("#player", "Draft main" if pos else "Temporary")
        with page.expect_response(lambda r: r.request.method == "POST" and r.ok):
            page.click("#saveAudio")
        wait("Audio settings saved").wait_for()
        assert state()["audio"]["toothspin_offset_ms"] == -90
        expect(page.locator("#btOffset")).to_have_value(value)
    assert state()["audio"]["toothspin"] and state()["audio"]["name"] == "Draft main"
    assert ini["outputs"] == state()["outputs"]
    audio()
    expect(switch).to_have_attribute("aria-checked", "true")
    expect(page.locator("#btOffset")).to_have_value("-90")
    expect(page.locator("#btMainName")).to_have_text("Draft main")
    expect(page.locator("#btIssue")).to_be_visible(timeout=12000)
    switch.press("Space")
    expect(switch).to_have_attribute("aria-checked", "false")
    assert not state()["audio"]["toothspin"]
    assert state()["audio"]["toothspin_offset_ms"] == -90

    # Simulate only the HA link visibility flag, never contact an actual HA instance.
    def simulate(route):
        response = route.fetch()
        data = response.json()
        data["studio_ingress"] = True
        data["config"]["audio"]["name"] = "Z" * 48
        route.fulfill(response=response, json=data)

    page.route("**/api/state", simulate)
    # Emulate only the protected receiver API for browser interaction.
    calls = []

    def receiver(route):
        req = route.request
        if req.method == "POST":
            calls.append(req.post_data_json)
        action = calls[-1]["action"] if calls else "off"
        active = action != "off"
        pairing = action == "pair"
        route.fulfill(
            json=dict(
                enabled=active,
                busy=False,
                error="Test adapter offline" if action == "on" else "",
                audio=dict(
                    ready=active and action != "on",
                    connected=active,
                    paired=False,
                    signal=active,
                    link_open=action == "link",
                    pin="230-419" if action == "link" else None,
                ),
                pairing=dict(
                    alias="Test adapter",
                    remaining=105 if pairing else 0,
                    prompt=(
                        dict(name="Test device", code="000019", token="stub1")
                        if pairing
                        else None
                    ),
                ),
            )
        )

    page.route("**/api/bluetooth", receiver)
    audio()
    expect(page.locator("#btLinks")).to_be_visible()
    assert (
        page.locator("#btLinks a").first.get_attribute("href")
        == "/app/d5369777_music_assistant"
    )
    power = page.get_by_role("switch", name="ToothSpin Bluetooth receiver")
    expect(power).to_have_attribute("aria-checked", "false")
    expect(page.locator("#btPair")).to_be_hidden()
    power.click()
    expect(power).to_have_attribute("aria-checked", "true")
    assert not state()["audio"]["toothspin"]
    expect(page.locator("#btNotice")).to_have_text("Test adapter offline")
    expect(page.locator("#btPair")).to_be_disabled()
    page.click("#btRetry")
    expect(page.locator("#btNotice")).to_be_hidden()
    expect(page.locator("#btPair")).to_be_enabled()
    assert calls[-1] == dict(action="retry")
    page.click("#btPair")
    expect(page.locator("#btCode")).to_have_text("000019")
    expect(page.locator("#btSummary")).to_contain_text("Test adapter")
    page.click("#btNo")
    expect(page.locator("#btPrompt")).to_be_hidden()
    assert calls[-1] == dict(action="reject", token="stub1")
    page.click("#btPair")
    page.click("#btYes")
    expect(page.locator("#btPrompt")).to_be_hidden()
    assert calls[-1] == dict(action="approve", token="stub1")
    page.click("#btLink")
    expect(page.locator("#btPin")).to_have_text("230-419")
    page.click("#btPair")
    expect(page.locator("#btPin")).to_have_text("")
    for width in (1440, 1100, 851, 794, 768, 412, 360, 344, 320):
        page.set_viewport_size(dict(width=width, height=950))
        page.evaluate("window.scrollTo(0,0)")
        if width in (1100, 360):
            shot("audio" + str(width))
        for details in ("btSetup", "btInstall"):
            page.locator("#" + details + " summary").click()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        assert page.locator(".bt").evaluate("e=>e.scrollWidth<=e.clientWidth"), width
        for details in ("btSetup", "btInstall"):
            page.locator("#" + details + " summary").click()
    page.click("#btPair")
    expect(page.locator("#btPrompt")).to_be_hidden()
    assert calls[-1] == dict(action="close")
    power.click()
    expect(power).to_have_attribute("aria-checked", "false")
    assert calls[-1] == dict(action="off")
    assert not errors, errors
    print(
        "Passed fourteen audio guides, draft isolation, invalid input and missing tab audio, "
        "save and reload, offsets, keyboard, simulated radio recovery and pairing, "
        "app links and nine viewports."
    )
    b.close()
