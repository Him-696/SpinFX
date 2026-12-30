"""Local release smoke test with a temporary Studio and loopback output."""

import os
from isolated_studio import isolated_studio
from playwright.sync_api import expect, sync_playwright

with isolated_studio() as (url, _), sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get("SPINFX_CHROME"),
        args=["--disable-dev-shm-usage"],
    )
    page = b.new_page(viewport={"width": 1340, "height": 940})
    page.set_default_timeout(12000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.goto(url)

    def click(s):
        page.locator(s).first.click()

    def button(s):
        page.get_by_role("button", name=s, exact=True).first.click()

    def wait(s):
        page.get_by_text(s, exact=True).first.wait_for(state="visible")

    def state():
        return page.request.get(url + "api/state").json()["config"]

    page.wait_for_selector(".card")
    initial = state()
    assert len(initial["outputs"]) == 1 and all(
        not o["host"] and not o["enabled"] for o in initial["outputs"]
    ), "Use a fresh test directory with no devices"
    assert not any(
        initial["audio"][k] for k in ("sendspin", "microphone", "udp", "toothspin")
    )
    # Studio is quiet on startup until a real or simulated input arrives.
    expect(page.locator("#awaiting")).to_be_visible()
    expect(page.locator("#track")).to_have_text("Waiting for sound")
    assert page.locator(".card").count() == 86
    for k, count in [
        ("LED strip", 86),
        ("Favourites", 0),
        ("Matrix", 14),
        ("LED strip", 86),
    ]:
        page.locator("#filters").get_by_role("button", name=k, exact=True).click()
        assert page.locator(".card").count() == count, k
    page.fill("#search", "moon transit")
    assert page.locator(".card").count() == 1
    click(".tile .star")
    page.fill("#search", "")
    button("Favourites")
    assert page.locator(".card").count() == 1
    click(".card")
    assert state()["outputs"][0]["effect"] == "spectrum"
    click("#apply")
    wait("Saved. Output is still off.")
    assert state()["outputs"][0]["effect"] == "moon-transit"
    button("LED strip")
    click("#next")
    assert page.locator("#name").text_content() == "Neon Marquee"
    click("#undo")
    assert page.locator("#name").text_content() == "Moon Transit"
    click("#hold")
    click("#hold")
    button("Sound mix")
    click("#unity")
    button("Presets")
    page.fill("#presetName", "Evening")
    click("#store")
    wait("Preset saved")
    assert "Evening" in state()["presets"]
    button("Look")
    click("#choose-scheme")
    page.fill("#choiceFind", "Glacier")
    click('#choiceItems [data-value="Glacier"]')
    click("#apply")
    page.wait_for_function("document.getElementById('apply').disabled")
    assert state()["outputs"][0]["palette"][0] == "#105dc9"
    button("Outputs")
    click("#add")
    wait("New output added")
    page.wait_for_function("document.getElementById('target').options.length===2")
    page.fill("#host", "127.0.0.43")
    page.fill("#outName", "Loopback simulator")
    page.fill("#pixels", "256")
    page.fill("#rows", "16")
    page.click("#choose-mode")
    page.locator('#choiceItems [data-value="' + "rgbw" + '"]').click()
    click("#saveOutput")
    wait("Output saved and stopped")
    assert state()["outputs"][1]["rows"] == 16
    click("#enable")
    wait("Stop output")
    button("Audio")
    page.uncheck("#sendspin")
    page.fill("#offset", "-60")
    click("#saveAudio")
    wait("Audio settings saved")
    assert state()["audio"]["offset_ms"] == -60
    # A simulated chooser returns a locally generated, inaudible analyser test signal.
    page.evaluate("""() => { window.testContext=new AudioContext();
      const ac=window.testContext,to=ac.createMediaStreamDestination(), signal=ac.createOscillator();
      signal.frequency.value=770;signal.connect(to);signal.start();
      navigator.mediaDevices.getDisplayMedia=async()=>to.stream;
    }""")
    click("#share")
    wait("Stop sharing")
    wait("Browser tab")
    page.wait_for_function(
        "document.getElementById('connect').textContent==='Browser tab'"
    )
    button("Diagnostics")
    page.wait_for_function(
        "document.getElementById('send').innerText.match(/Sending\\s+[1-9]/)!==null"
    )
    print(
        "Browser analyser active", page.locator("#send").inner_text().splitlines()[:8]
    )
    # Check current live Studio geometry and views, without an offline demo.
    button("Studio")
    expect(page.locator("#awaiting")).to_be_hidden()
    expect(page.locator("#monitorLabel")).to_have_text("Browser tab")
    expect(page.locator("#shape")).to_contain_text("16 × 16 matrix")
    expect(page.locator("#viewLabel")).to_have_text("2D Matrix")
    click("#choose-geometry")
    click('#choiceItems [data-value="strip"]')
    expect(page.locator("#shape")).to_contain_text("180 LEDs")
    for view, title in (
        ("pixels", "Pixel view"),
        ("ring", "Ring view"),
        ("trail", "Newest ↓"),
    ):
        click(f'#screens [data-view="{view}"]')
        expect(page.locator("#viewLabel")).to_have_text(title)
    page.wait_for_function("""Array.from(document.getElementById('meter').children)
        .some(cell => parseFloat(cell.style.height) > 4)""")
    click("#choose-geometry")
    click('#choiceItems [data-value="auto"]')
    expect(page.locator("#shape")).to_contain_text("16 × 16 matrix")
    assert state()["outputs"][1]["rows"] == 16
    button("Audio")
    click("#share")
    wait("Share tab audio")
    button("Studio")
    expect(page.locator("#awaiting")).to_be_visible()
    expect(page.locator("#track")).to_have_text("Waiting for sound")
    click("#enable")
    wait("Start output")
    for w, h in ((320, 700), (390, 844), (768, 1024), (1024, 768), (1440, 900)):
        page.set_viewport_size(dict(width=w, height=h))
        for nav in ("Studio", "Outputs", "Audio", "Advanced", "Diagnostics"):
            button(nav)
            width = page.evaluate("document.documentElement.scrollWidth")
            assert width <= w, (w, width, nav)
    button("Outputs")
    click("#remove")
    wait("Output removed")
    page.reload()
    page.wait_for_selector(".card")
    assert page.locator("#name").text_content() == "Moon Transit"
    assert not errors, errors
    print("Studio, input, multi-output, diagnostics and five widths passed.")
    b.close()
