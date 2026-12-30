"""Exercise Advanced in a private fixture with no controller or real audio."""

import os
from playwright.sync_api import sync_playwright, expect

from isolated_studio import isolated_studio

with isolated_studio() as (url, _), sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
    page = browser.new_page(viewport={"width": 1170, "height": 850})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(5000)
    page.goto(url)

    def state():
        return page.request.get(url + "api/state").json()["config"]

    def click(sel):
        page.locator(sel).first.click()

    def shot(name):
        if os.getenv("SPINFX_SHOTS"):
            page.screenshot(path=os.environ["SPINFX_SHOTS"] + "/" + name + ".jpg")

    def edit(name, x):
        field = page.get_by_label(name, exact=True)
        field.fill(str(x))
        field.press("Enter")

    def sizing():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.evaluate(
            "document.getElementById('pages').scrollWidth<=document.getElementById('pages').clientWidth+1"
        )

    page.wait_for_selector(".card")
    assert not state()["outputs"][0]["host"] and not state()["outputs"][0]["enabled"]
    click("[data-effect=energy].card")
    click("#advancedToggle")
    edit("Energy · Meter sensitivity value", 400)
    expect(page.get_by_label("Energy · Meter sensitivity value", exact=True)).to_have_value("300")
    edit("Energy · Meter sensitivity value", 153)
    page.wait_for_selector("#frequencyBars b[style]")
    shot("energy")
    click("#compareSaved")
    assert "Saved" in page.inner_text("#compareStatus")
    click("#compareDraft")
    page.fill("#advSearch", "Horizontal blur")
    edit("Trails · Horizontal blur value", 5)
    for w, h in [(320, 720), (344, 880), (390, 844), (728, 824), (794, 1464), (1080, 800), (1420, 918)]:
        page.set_viewport_size(dict(width=w, height=h))
        assert page.locator("#sectionPicker option").count() == 10
        for i in range(10):
            if page.locator("#choose-sectionPicker").is_visible():
                page.click("#choose-sectionPicker")
                page.locator("#choiceItems button").nth(i).click()
            else:
                page.locator("#groupRail button").nth(i).click()
            try:
                sizing()
            except Exception:
                print("overflow", w, i)
                shot("overflow")
                raise
            if w == 390 and i == 0:
                shot("mobile")
            if w == 1080 and i == 2:
                shot("gradient")
        if w == 390:
            shot("equaliser")
    page.locator("#groupRail").get_by_text("Gradient editor", exact=True).click()
    ramp = page.locator("#pages .stops")
    add = ramp.get_by_role("button", name="+ Add stop")
    expect(ramp.get_by_label("Remove stop 1", exact=True)).to_be_disabled()
    expect(ramp.get_by_label("Remove stop 5", exact=True)).to_be_disabled()
    original = ramp.get_by_label("Stop 1 hex").input_value()
    edit("Stop 1 hex", "invalid")
    expect(ramp.get_by_label("Stop 1 hex")).to_have_value(original)
    edit("Stop 1 hex", "FE1122")
    expect(ramp.get_by_label("Stop 1 hex")).to_have_value("#fe1122")
    ramp.get_by_role("button", name="Reverse", exact=True).click()
    expect(ramp.get_by_label("Stop 5 hex")).to_have_value("#fe1122")
    for _ in range(19):
        add.click()
    expect(add).to_be_disabled()
    expect(ramp.locator(".stopRow")).to_have_count(24)
    ramp.get_by_role("button", name="Space evenly").click()
    expect(ramp.get_by_label("Stop 2 percent")).to_have_value("4")
    ramp.get_by_role("button", name="Remove stop 2", exact=True).click()
    expect(add).to_be_enabled()
    ramp.get_by_role("button", name="Reset", exact=True).click()
    expect(ramp.locator(".stopRow")).to_have_count(5)
    expect(ramp.get_by_label("Stop 1 hex")).to_have_value(original)
    add.click()
    edit("Stop 2 percent", 9)
    page.locator("#groupRail").get_by_text("Motion & modulation", exact=True).click()
    page.get_by_role("button", name="Modulation 1 · Source ·").click()
    page.locator('#choiceItems [data-value="high"]').click()
    page.get_by_role("button", name="Modulation 1 · Destination ·").click()
    page.locator('#choiceItems [data-value="palette"]').click()
    assert not errors, errors
    o = state()["outputs"][0]
    assert o["finish"]["blur"] == 0 and not o["stops"]
    click("#apply")
    page.wait_for_selector("#apply:disabled")
    o = state()["outputs"][0]
    assert (
        o["details"]["sensitivity"] == 153
        and o["finish"]["blur"] == 5
        and len(o["stops"]) == 6
    )
    assert (
        o["motion"]["input1"] == "high" and o["stops"][1][0] == 9 and not o["enabled"]
    )
    click("#backToStudio")
    click("[data-tab=saved]")
    page.fill("#presetName", "Custom")
    click("#store")
    page.get_by_text("Custom", exact=True).filter(visible=True).first.wait_for()
    assert state()["presets"]["Custom"]["details"]["sensitivity"] == 153
    click("[data-effect=spectrum].card")
    click("#advancedToggle")
    assert page.input_value("#sectionPicker") == "Spectrum"
    click("#undo")
    assert page.text_content("#name") == "Energy"
    click("#advancedToggle")
    for nav, sel in [("audio", "#analyserSettings"), ("lights", "#deviceSettings")]:
        click("[data-page=" + nav + "]")
        click("#" + nav + " .tuningSheet > summary")
        expect(page.locator(sel)).to_be_visible()
        for width in (320, 390, 730, 1210):
            page.set_viewport_size(dict(width=width, height=840))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width,
                nav,
            )
        if nav == "audio":
            page.get_by_role("button", name="Analysis · FFT size ·").click()
            page.locator('#choiceItems [data-value="4096"]').click()
            click("#saveAudio")
            page.get_by_text("Audio settings saved").wait_for()
            assert state()["analysis"]["fft"] == "4096"
        else:
            page.fill("#segments", "1-60,120-61")
            edit("Playback · Brightness ceiling value", 60)
            click("#saveOutput")
            page.get_by_text("Output saved and stopped").wait_for()
            assert state()["outputs"][0]["device"]["limit"] == 60
    page.reload()
    page.wait_for_selector(".card")
    assert not errors, errors
    print(
        "Advanced editor, presets, comparisons, gradients, seven widths, analysis and output settings passed"
    )
    browser.close()
