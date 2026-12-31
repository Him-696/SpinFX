"""Check Advanced diagrams, touch/keyboard stops and Studio reset boundaries offline."""
import os

from playwright.sync_api import expect, sync_playwright
from isolated_studio import isolated_studio


with isolated_studio() as (url, root), sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("SPINFX_CHROME"))
    page = browser.new_page(has_touch=True, viewport={"width": 344, "height": 747})
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    q = page.locator
    q(".card[data-effect=energy]").first.tap()
    initial = (root / "studio.json").read_bytes()
    q("#layerPanel summary").tap()
    q("[data-fx=spark]").tap()
    q("#dynamicPanel summary").tap()
    q("#dynamicModes [data-palette=spectrum]").tap()
    q("#dynLock").check()
    expect(q("#dynLockState")).to_have_text("On")
    q("#dynReset").tap()
    expect(q("#dynReset")).to_be_disabled()
    expect(q("#dynamicModes [data-palette=off]")).to_have_attribute("aria-pressed","true")
    expect(q("[data-fx=spark]")).to_have_attribute("aria-pressed","true")

    q("#advancedToggle").tap()

    def choose(title):
        q("#groupRail").get_by_text(title, exact=True).tap()
        expect(q("#sectionTitle")).to_have_text(title)

    def enter(key, value):
        field = q('#pages [data-field="'+key+'"] input[type=number]')
        field.fill(str(value))
        field.press("Enter")

    choose("Lit sections")
    expect(q(".maskSketch i")).to_have_count(96)
    enter("span", 35)
    enter("pieces", 4)
    lit = q(".maskSketch i").evaluate_all("els=>els.map(i=>Number(i.style.opacity)>.5)")
    assert 26 < sum(lit) < 40 and sum(v and not lit[i-1] for i,v in enumerate(lit)) == 4
    expect(q('#groupRail .customised[data-section="Lit sections"]')).to_have_count(1)
    choose("16-band EQ")
    expect(q(".eqCurve button")).to_have_count(16)
    q('.eqCurve [data-key="eq11"]').tap()
    slider = q('#pages [data-field=eq11] input[type=range]')
    expect(slider).to_be_focused()
    slider.press("ArrowLeft")
    expect(q(".eqCurve button.cut")).to_have_count(1)
    q("#pages .clearGroup").tap()
    expect(q(".eqCurve button.cut")).to_have_count(0)
    choose("Lens & texture")
    tint = q('#pages [data-group=Duotone] .stageState')
    expect(tint).to_have_text("Off")
    enter("tint", 70)
    expect(tint).to_have_text("On")
    q("#pages [data-group=Duotone] .clearGroup").tap()
    expect(tint).to_have_text("Off")
    choose("Gradient editor")
    handle = q("#pages .ramp [role=slider]").first
    pos = q("#pages .stopRow input[type=number]").nth(1)
    for key, val in [("Home",1), ("End",49), ("ArrowRight",49), ("ArrowLeft",48)]:
        handle.press(key)
        expect(pos).to_have_value(str(val))
        expect(handle).to_have_attribute("aria-valuenow",str(val))
    # Real touch events are dispatched in the local test browser.
    cdp = page.context.new_cdp_session(page)
    for width in [320, 710, 1280]:
        page.set_viewport_size({"width":width, "height":800})
        q("#pages .stopActions").get_by_text("Space evenly").tap()
        handle.scroll_into_view_if_needed()
        box = handle.bounding_box()
        bar = q("#pages .ramp").bounding_box()
        x, y = box["x"]+box["width"]/2, box["y"]+box["height"]/2
        for event, shift in [("touchStart",0),("touchMove",.08),("touchMove",.15),("touchEnd",0)]:
            pts = [] if event=="touchEnd" else [{"x":x+shift*bar["width"], "y":y}]
            cdp.send("Input.dispatchTouchEvent",{"type":event,"touchPoints":pts})
        page.wait_for_function("() => +document.querySelector('.ramp [role=slider]').getAttribute('aria-valuenow')>35")
        assert abs(int(pos.input_value())-40)<=1, (width,pos.input_value())
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    choose("Lit sections")
    expect(q('#pages [data-field=span] input[type=number]')).to_have_value("35")
    q('#advLocal [data-tool=layerPanel]').tap()
    expect(q("[data-fx=spark]")).to_have_attribute("aria-pressed","true")
    assert (root / "studio.json").read_bytes() == initial
    assert not errors, errors
    browser.close()
print("Advanced touch stops at three widths, keyboard bounds, EQ, mask, stage state, palette and draft isolation passed")
