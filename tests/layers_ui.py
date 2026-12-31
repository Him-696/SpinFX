"""Exercise the five Studio after-effects against an isolated app and saved draft."""
from copy import deepcopy
import os

from playwright.sync_api import sync_playwright, expect
from isolated_studio import isolated_studio
from engine import BASE

keys = ('spark', 'chase', 'trail', 'islands', 'wash')
fields = dict(scatter=11, life=615, trigger=87, chase_ms=630, trail_ms=800,
              island_count=8, wash_ms=310)
cfg = deepcopy(BASE)
cfg['audio']['sendspin'] = False
cfg['outputs'][0].update(effect='energy', pixels=180)
cfg['outputs'][0]['focus'].update(pieces=3, feather=18)
initial = deepcopy(cfg['outputs'][0]['focus'])


def verify(url, browser, width):
    p = browser.new_page(viewport={'width':width, 'height':810}, has_touch=True,
                         is_mobile=width < 800, reduced_motion='reduce')
    p.set_default_timeout(8500)
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    q=p.locator

    def output():
        o=p.request.get(url+'api/state').json()['config']['outputs'][0]
        assert not o['enabled'] and not o['host']
        return o['focus']

    def choose(key, value):
        q('#choose-'+key).tap()
        q('#choiceItems [data-value="'+value+'"]').tap()

    p.goto(url)
    q('.card').first.wait_for()
    q('#layerPanel summary').tap()
    expect(q('#resetLayers')).to_be_disabled()
    expect(q('#quickLayers .fxState')).to_have_text(['Off']*5)
    expect(q('#quickLayers .fxTools:visible')).to_have_count(0)
    for key in keys:
        q('[data-fx='+key+']').tap()
        expect(q('[data-fx='+key+']')).to_have_attribute('aria-pressed','true')
        q('[data-layer-id='+key+'] .fxExpand').tap()
        expect(q('#fx-detail-'+key)).to_be_visible()
    expect(q('#quickLayers .fxState')).to_have_text(['On']*5)
    expect(q('#layerCount')).to_have_text('5 on')
    # One trigger, one blend and the remaining options per layer.
    expect(q('#quickLayers select')).to_have_count(8)
    expect(q('#quickLayers input[type=range]')).to_have_count(12)
    assert q('#quickLayers').evaluate("""e=>{
        const buttons=[...e.querySelectorAll('.fxPower')].map(b=>b.getBoundingClientRect());
        return buttons.every(b=>b.height>=44 && Math.abs(b.right-buttons[0].right)<1)
           && e.scrollWidth<=e.clientWidth && document.documentElement.scrollWidth<=innerWidth;
    }""")
    for key, value in fields.items():
        ctrl=q('#layer-'+key)
        number=ctrl.locator('..').locator('input[type=number]')
        number.fill(str(value))
        number.press('Enter')
        expect(ctrl).to_have_value(str(value))
        slider=ctrl.evaluate('e => [e.min, e.max, e.style.getPropertyValue("--value")]')
        low, high = map(int,slider[:2])
        assert abs(float(slider[2][:-1])-100*(value-low)/(high-low)) < .001
    choose('layer-scope','gaps')
    expect(q('#help-spark')).to_contain_text('Muted')
    expect(q('#layerCount')).to_have_text('4 on · 1 muted')
    choose('layer-scope','window')
    choose('layer-spark_colour','gold')
    choose('layer-chase_dir','out')
    choose('fx-trigger-chase','downbeat')
    q('[data-fx=chase]').tap()
    expect(q('#fx-tools-chase')).to_be_hidden()
    expect(q('#layerCount')).to_have_text('4 on')
    q('[data-fx=chase]').tap()
    expect(q('#fx-trigger-chase')).to_have_value('downbeat')
    expect(q('#layer-chase_dir')).to_have_value('out')
    q('#resetLayers').tap()
    q('#dismiss').tap()
    expect(q('#layerCount')).to_have_text('5 on')
    assert output()==initial
    q('#apply').tap()
    expect(q('#apply')).to_be_disabled()
    saved=output()
    assert all(saved[k]==v for k,v in fields.items())
    assert saved['scope']=='window' and saved['spark_colour']=='gold'
    assert saved['chase_dir']=='out' and saved['chase']=='downbeat'
    assert saved['pieces']==3 and saved['feather']==18
    p.reload()
    q('.card').first.wait_for()
    if not q('#layerPanel').evaluate('e=>e.open'):
        q('#layerPanel summary').tap()
    expect(q('#layerCount')).to_have_text('5 on')
    expect(q('#layer-chase_ms')).to_have_value('630')
    q('[data-layer-id=chase] .fxExpand').tap()
    q('#fx-detail-chase .fxReset').tap()
    expect(q('#fx-trigger-chase')).to_have_value('bass')
    expect(q('#layer-chase_dir')).to_have_value('alternate')
    expect(q('#layer-chase_ms')).to_have_value('440')
    expect(q('#layer-life')).to_have_value('615')
    expect(q('#layerCount')).to_have_text('5 on')
    q('#resetLayers').tap()
    q('#acceptChoice').tap()
    expect(q('#layerCount')).to_have_text('Off')
    assert output()==saved
    q('#apply').tap()
    expect(q('#apply')).to_be_disabled()
    assert output()==initial
    assert not errors,errors
    print('Layer switches, exact settings, persistence and independent resets OK',width,flush=True)
    p.close()


if __name__=='__main__':
    with isolated_studio(cfg) as (url,_),sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('SPINFX_CHROME'))
        for width in (704,320,1360):
            verify(url,browser,width)
        browser.close()
