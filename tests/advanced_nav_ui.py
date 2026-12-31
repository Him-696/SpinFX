"""Exercise Advanced touch navigation with no live inputs or outputs."""

import os

from playwright.sync_api import expect, sync_playwright

from isolated_studio import isolated_studio


with isolated_studio() as (url, _), sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("SPINFX_CHROME"))
    page = browser.new_page(has_touch=True, viewport={"width": 344, "height": 780})
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    q = page.locator

    def config():
        return page.request.get(url + "api/state").json()["config"]

    initial = config()
    assert not initial["outputs"][0]["enabled"]
    q(".card[data-effect=energy]").tap()
    q("#advancedToggle").tap()
    q("#groupRail button").first.wait_for()
    expect(q("#choose-sectionPicker")).to_have_count(0)
    expect(q("#sectionPicker")).to_be_hidden()

    selected = '#groupRail [aria-pressed="true"]'
    for w, h in [(320, 720), (344, 780), (794, 860), (960, 680), (974, 750), (1410, 900)]:
        page.set_viewport_size({"width": w, "height": h})
        expect(q("#groupRail button:visible")).to_have_count(10)
        assert q("#groupRail button").evaluate_all("""buttons => buttons.every(b =>
            b.querySelector('strong').textContent && b.querySelector('span span').textContent &&
            Number(b.querySelector('small').textContent)>0 && b.clientHeight>=44 &&
            b.scrollWidth<=b.clientWidth+1)"""), w
        assert page.evaluate("""() => document.documentElement.scrollWidth<=innerWidth &&
            document.getElementById("advMenu").scrollWidth<=document.getElementById("advMenu").clientWidth+1"""), w

        expect(q("#groupRail .advFamily")).to_have_count(3)
        q("#groupRail").get_by_text("Motion & modulation", exact=True).tap()
        q("#advModulation").tap()
        expect(q(selected + " strong")).to_have_text("Motion & modulation")
        expect(q("#pages .fieldset:focus strong").first).to_have_text("Modulation 1")
        box = q("#pages .fieldset:focus").bounding_box()
        assert 0 <= box["y"] < h / 2, (w, box)
        if w <= 960:
            assert box["y"] >= q("#advTrail").bounding_box()["height"]
            q("#advNext").tap()
            expect(q(selected + " strong")).not_to_have_text("Motion & modulation")
            q("#advPrev").tap()
            expect(q(selected + " strong")).to_have_text("Motion & modulation")
            q("#advBack").tap()
            expect(q(selected)).to_be_focused()
            expect(q("#advSearch")).to_be_in_viewport()
        q("#groupRail").get_by_text("16-band EQ", exact=True).tap()
        expect(q("#sectionTitle")).to_have_text("16-band EQ")
        expect(q("#pages .parameter")).to_have_count(16)
        expect(q(selected + " small")).to_have_text("16")

    page.set_viewport_size({"width": 344, "height": 780})
    q("#advSearch").fill("dynamic palettes")
    expect(q("#advMatches")).to_have_text("View 1 match ↓")
    expect(q(selected)).to_have_count(0)
    q("#advSearch").press("Enter")
    expect(q("#listIntro")).to_be_focused()
    expect(q("#pages .parameter")).to_have_count(0)
    q('#pages [data-tool="dynamicPanel"]').tap()
    expect(q("#dynamicPanel")).to_have_attribute("open","")
    live = q('#dynamicModes [data-palette="spectrum"]')
    live.tap()
    q("#advancedToggle").tap()
    q("#advSearch").fill("after effects")
    expect(q("#advMatches")).to_be_enabled()
    q("#advMatches").tap()
    expect(q("#sectionTitle")).to_have_text("Search results")
    expect(q("#pages .parameter")).to_have_count(0)
    q('#pages [data-tool="layerPanel"]').tap()
    expect(q("#layerPanel")).to_have_attribute("open","")
    q("#advancedToggle").tap()
    q("#advSearch").fill("no-such-setting")
    expect(q("#advMatches")).to_be_disabled()
    q("#advClear").tap()
    expect(q(selected + " strong")).to_have_text("16-band EQ")
    q("#advSearch").fill("musical modulation")
    expect(q("#advMatches")).to_have_text("View 12 matches ↓")
    q("#advSearch").press("Escape")
    expect(q("#advResults")).to_be_hidden()
    expect(live).to_have_attribute("aria-pressed", "true")
    q("#toggleScope").tap()
    expect(q("#monitorRack")).to_be_hidden()
    q("#resetAdvanced").tap()
    q("#acceptChoice").tap()
    expect(live).to_have_attribute("aria-pressed", "true")
    q("#restoreAdvanced").tap()
    expect(live).to_have_attribute("aria-pressed", "true")
    q("#toggleScope").tap()
    expect(q("#monitorRack")).to_be_visible()
    q("#backToStudio").tap()
    q("#gradientJump").tap()
    expect(q(selected + " strong")).to_have_text("Gradient editor")
    q("#backToStudio").tap()
    if not q("#layerPanel").evaluate("el=>el.open"): q("#layerPanel summary").tap()
    q("#focusJump").tap()
    expect(q(selected + " strong")).to_have_text("Lit sections")
    expect(q("#pages .parameter")).to_have_count(6)
    assert config() == initial
    assert not errors, errors
    browser.close()

print("Advanced touch groups, jumps, search, reset, draft and shortcuts passed at six widths")
