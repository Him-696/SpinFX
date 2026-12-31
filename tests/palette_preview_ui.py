"""Change a colour while paused. Retain pause, replace stale frame, send no output."""
import os
from copy import deepcopy

from playwright.sync_api import sync_playwright, expect

from isolated_studio import isolated_studio
import engine


cfg = deepcopy(engine.BASE)
cfg["audio"]["sendspin"] = False
cfg["outputs"][0].update(effect="mix_zone_gear", brightness=1.0, react_bands=511)
with isolated_studio(cfg) as (url, _), sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("SPINFX_CHROME"))
    page = browser.new_page(viewport={"width": 690, "height": 720}, reduced_motion="no-preference")
    page.set_default_timeout(3600)
    page.goto(url)
    q = page.locator
    q("#choose-scheme").wait_for()
    q("#screens [data-view=pixels]").click()
    page.evaluate("""() => {
      const w = new WebSocket(location.href.replace('http','ws')+'api/monitor');
      w.onopen=()=>{window.dataTimer=setInterval(()=>{
        w.send(JSON.stringify({bins:Array(16).fill(0.76)}));
      },24)}
    }""")
    expect(q("#monitorLabel")).to_have_text("Browser tab")
    q("#hold").click()
    expect(q("#monitorLabel")).to_have_text("Preview paused")
    for name in ("Spectrum", "Kingfisher"):
        old = q("#hero").evaluate("c=>c.toDataURL()")
        q("#choose-scheme").click()
        q('#choiceItems [data-value="'+name+'"]').click()
        expect(q("#scheme")).to_have_value(name)
        page.wait_for_function("old=>document.querySelector('#hero').toDataURL()!==old",arg=old)
        expect(q("#monitorLabel")).to_have_text("Preview paused")
    q("#apply").click()
    expect(q("#apply")).to_be_disabled()
    saved=page.request.get(url+"api/state").json()["config"]["outputs"][0]
    assert saved["palette"]==["#112149","#0071bb","#23dbda","#ff7414","#fff0b5"]
    assert saved["effect"]=="mix_zone_gear" and saved["react_bands"]==511 and not saved["enabled"]
    browser.close()
print('Paused Escapement preview and palette apply passed')
