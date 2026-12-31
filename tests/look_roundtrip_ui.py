"""Keep a named palette, the three demo triggers and exact blend values across Apply and restart."""
from copy import deepcopy
import os
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright
from isolated_studio import isolated_studio
from engine import BASE


config = deepcopy(BASE)
config['audio']['sendspin'] = False
config['outputs'][0].update(effect='mix_zone_gear', pixels=360, react_bands=15)
colours = ['#112149','#0071bb','#23dbda','#ff7414','#fff0b5']
layers = dict(chase='pulse', chase_mix=59, islands='downbeat', islands_mix=56,
              spark='transient', glitter_mix=62)
with TemporaryDirectory() as root, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('SPINFX_CHROME'))
    p = browser.new_page(viewport={'width':704,'height':812},has_touch=True)
    p.set_default_timeout(9000)
    errors=[]
    p.on("pageerror", lambda err: errors.append(str(err)))
    q = p.locator
    def options(url):
        result = p.request.get(url+'api/state').json()['config']['outputs'][0]
        assert not result['enabled'] and not result['host']
        return result
    def check(saved,mode):
        assert saved['palette']==colours and saved['effect']=='mix_zone_gear'
        assert all(saved['focus'][k]==v for k,v in layers.items())
        assert saved['react_bands']==15
        motion=saved['motion']
        assert motion['reactive_palette']==mode and motion['palette_mix']==76
        assert motion['palette_smooth_ms']==1810 and not motion['palette_lock']
    with isolated_studio(config,folder=root) as (url,_):
        p.goto(url)
        q('.card').first.wait_for()
        before=options(url)
        q('#goLive').tap()
        q('#fiveSignal').tap()
        q('dialog').filter(has_text="76%").get_by_role('button',name="Build preview").tap()
        q('#choose-scheme').tap()
        q('#choiceItems [data-value=Kingfisher]').tap()
        q('#blend-chase').press('ArrowRight')
        q('#dynGlide').fill('1810')
        expect(q('#layerCount')).to_have_text('3 on')
        expect(q('#paletteNotice')).to_contain_text('76%')
        assert options(url)==before
        q('#apply').tap()
        expect(q('#apply')).to_be_disabled()
        check(options(url),'spectrum')
        p.goto('about:blank')
    with isolated_studio(folder=root) as (url,_):
        p.goto(url)
        q('.card').first.wait_for()
        check(options(url),'spectrum')
        expect(q('#scheme')).to_have_value('Kingfisher')
        expect(q('#layerCount')).to_have_text('3 on')
        if not q('#dynamicPanel').evaluate('e=>e.open'):
            q('#dynamicPanel summary').tap()
        q('[data-palette=off]').tap()
        expect(q('#paletteNotice')).to_be_hidden()
        expect(q('#layerCount')).to_have_text('3 on')
        q('#apply').tap()
        expect(q('#apply')).to_be_disabled()
        check(options(url),'off')
        assert not errors, errors
    browser.close()
print('Five-signal draft, Kingfisher, 1810 ms, three overlays, apply, restart and Spectrum Off passed.')
