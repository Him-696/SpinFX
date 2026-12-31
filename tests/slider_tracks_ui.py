"""Check actual rail pixels, touch, keyboard, signal feedback and draft persistence."""
from copy import deepcopy
from io import BytesIO
import os

from PIL import Image
from playwright.sync_api import sync_playwright, expect
from isolated_studio import isolated_studio
from engine import BASE


def check_rail(slider, touch=True):
    slider.evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
    target, value, paint, height = slider.evaluate("""el=>[
      el.id,100*(el.valueAsNumber-Number(el.min||0))/(Number(el.max||100)-Number(el.min||0)),
      parseFloat(getComputedStyle(el).getPropertyValue('--value')),el.offsetHeight]""")
    assert abs(value-paint)<.001, (target,value,paint)
    if touch:
        assert height>=40,(target,height)
    image = Image.open(BytesIO(slider.screenshot(animations="disabled",scale="css"))).convert('RGB')
    w, h = image.size
    # Ignore corners and the thumb, but require a continuous track on both sides.
    filled, empty = (255,218,57), (115,115,124)
    rows = [[image.getpixel((i,j)) for i in range(w)] for j in range(h//2-3,h//2+4)]
    row = max(rows,key=lambda r:r.count(filled)+r.count(empty))
    counts = [row.count(filled),row.count(empty)]
    assert sum(counts)>=w-32 and abs(counts[0]-w*value/100)<26,(target,w,value,counts)


cfg=deepcopy(BASE)
cfg['audio']['sendspin']=False
o=cfg['outputs'][0]
o.update(effect='mix_zone_gear', pixels=360, palette=['#112149','#0071bb','#23dbda','#ff7414','#fff0b5'])
o['motion'].update(reactive_palette='spectrum',palette_mix=76,palette_smooth_ms=1810,palette_lock=False)
o['focus'].update(chase='pulse',chase_mix=59,islands='downbeat',islands_mix=56,spark='transient',
                  glitter_mix=62, trail='mid', trail_mix=38, wash='pulse', wash_mix=17)
with isolated_studio(cfg) as (url,_), sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('SPINFX_CHROME'))
    for width,touch in ((704,True),(360,True),(1360,False)):
        page=browser.new_page(viewport={'width':width,'height':812},has_touch=touch,
                              is_mobile=touch,reduced_motion='no-preference')
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.set_default_timeout(9500)
        q=page.locator
        page.goto(url)
        q('.card').first.wait_for()
        page.evaluate('document.fonts.ready')
        for panel in ('dynamicPanel','layerPanel'):
            q('#'+panel+' summary').click()
        expect(q('#layerCount')).to_have_text('5 on')
        expect(q('#paletteNotice')).to_contain_text('76%')
        expect(q('#layerNote')).to_contain_text('Waiting for sound')
        for ctrl in ('dynBlend','dynGlide','blend-spark','blend-chase','blend-trail','blend-islands','blend-wash'):
            check_rail(q('#'+ctrl),touch)
        slider=q('#blend-spark')
        slider.press('Home')
        expect(q('#layerCount')).to_have_text('4 on · 1 muted')
        expect(q('#help-spark')).to_contain_text('0%')
        check_rail(slider,touch)
        slider.press('End')
        check_rail(slider,touch)
        if touch:
            slider.tap(position={'x':int(slider.bounding_box()['width']*.61),'y':20})
            assert 54<=int(slider.input_value())<=66
            check_rail(slider,touch)
        q('#dynLock').check()
        expect(q('#paletteNotice')).to_be_hidden()
        expect(q('#layerNote')).to_contain_text('Apply look')
        page.evaluate("""() => {
          const w=new WebSocket(location.href.replace('http','ws')+'api/monitor');
          let t=0;
          w.onopen=()=>{window.dataTimer=setInterval(()=>{
            w.send(JSON.stringify({bins:Array(16).fill((++t%16)<8?.88:.05)}));
          },35)}
        }""")
        page.wait_for_function("""()=>document.getElementById('dynRamp').style.background.includes('gradient')
            && [...document.querySelectorAll('.layerMeter')].some(e=>Number(e.style.getPropertyValue('--level'))>0)""")
        q('#hold').click()
        expect(q('#layerNote')).to_contain_text('Preview paused')
        q('#hold').click()
        q('[data-palette=off]').click()
        expect(q('#dynControls')).to_be_hidden()
        expect(q('#layerCount')).to_have_text('5 on')
        q('#goLive').click()
        check_rail(q('#cueLevel'),touch)
        q('#soloB').click()
        expect(q('#positionAB')).to_have_value('100')
        assert q('#positionAB').evaluate("e=>e.style.getPropertyValue('--value')")=='100%'
        assert not errors, errors
        assert not page.request.get(url+'api/state').json()['config']['outputs'][0]['enabled']
        print('Controls, rail pixels and live feedback OK at',width,flush=True)
        page.close()
    browser.close()
