"""Isolated browser test. No external network, credentials or live devices."""
import copy
import os
from playwright.sync_api import sync_playwright, expect
from isolated_studio import isolated_studio
from engine import BASE

config = copy.deepcopy(BASE)
config["audio"]["sendspin"] = False
config["outputs"][0].update(pixels=180, mode="rgbw")
config["outputs"].append(dict(copy.deepcopy(config["outputs"][0]),id="other"))
with isolated_studio(config) as (url, root), sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
    page = browser.new_page(has_touch=True,viewport=dict(width=344,height=840),reduced_motion="reduce")
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda e:errors.append(str(e)))
    page.on("request", lambda r:errors.append(r.url) if not r.url.startswith((url,"data:","blob:")) else None)
    page.goto(url)
    q = page.locator
    def cfg():
        return page.request.get(url+"api/state").json()["config"]
    q(".card").first.wait_for()
    q("[data-page=audio]").tap()
    q("#cxGuide > summary").tap()
    q("[data-cx=spotify]").tap()
    guide = q("#cxSteps")
    expect(guide).to_contain_text("no Spotify sign-in")
    assert guide.locator("a, input, button, form").count() == 0
    assert not q("#cxBody input, #cxBody form, #cxBody a[href]").count()
    assert not q("#visualizer").is_checked()
    q("#visualizer").check()
    with page.expect_response("**/api/save"):
        q("#saveAudio").click()
    assert cfg()["audio"]["visualizer"] is True
    q("[data-page=lights]").tap()
    q("#host").fill("127.0.0.49")
    q("#saveOutput").click()
    expect(q("#studio")).to_be_visible()
    q("[data-page=lights]").tap()
    q("#nativeMode summary").tap()
    q("#nativeToggle").tap()
    q("#dismiss").tap()
    assert not cfg()["outputs"][0]["native"]
    q("#nativeToggle").tap()
    q("#acceptChoice").click()
    expect(q("#enable")).to_contain_text("WLED native")
    saved = cfg()
    assert saved["outputs"][0]["native"] and not saved["outputs"][0]["enabled"]
    assert saved["outputs"][1] == config["outputs"][1]
    assert page.request.put(url+"api/outputs/main",data={"active":True}).status == 400
    combined = copy.deepcopy(saved)
    combined["outputs"][0].update(native=False,enabled=True)
    assert page.request.post(url+"api/save",data=combined).status == 400
    assert cfg()==saved
    page.reload()
    q("#enable").click()
    expect(q("#nativeToggle")).to_be_visible()
    q("#nativeToggle").click()
    q("#acceptChoice").click()
    expect(q("#enable")).to_contain_text("Start output")
    assert not cfg()["outputs"][0]["native"] and not cfg()["outputs"][0]["enabled"]
    q("[data-page=advanced]").click()
    q("#advSearch").fill("Colour follows sound")
    page.get_by_role("button",name="Live colour · Colour follows sound ·").click()
    q('#choiceItems [data-value=spectrum]').click()
    q("#apply").click()
    expect(q("#apply")).to_be_disabled()
    assert cfg()["outputs"][0]["motion"]["reactive_palette"]=="spectrum"
    q("[data-page=signal]").tap()
    q("#streamPanel summary").tap()
    for w in (320,390,794,1440):
        page.set_viewport_size(dict(width=w,height=815))
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    example=page.evaluate("""()=>window.spinIntervals.update({source:'toothspin',
      toothspin:{stream_timing:{start_decode_ms:54,resume_ms:1721,resume_event:'End',resume_count:2}}})""")
    assert example["Start to first decoded block"]=="54 ms"
    assert example["Resume after end or clear"]=="End · 1.72 s"
    assert not errors,errors
    browser.close()
    print("Playback guide, music timing toggle, reservation, restore, colour and stream diagnostics passed.")
