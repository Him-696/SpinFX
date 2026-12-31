"""Real Studio on loopback. Generated 16-band messages, no player or network device."""
import os,copy,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from isolated_studio import isolated_studio
from engine import BASE
cfg=copy.deepcopy(BASE)
cfg['audio']['sendspin']=False
cfg['outputs'][0].update(name="Studio strip",pixels=180,mode="rgbw",effect="energy")
with isolated_studio(cfg) as (url,_),sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
 p=b.new_page(viewport={'width':1280,'height':890},reduced_motion='reduce')
 p.set_default_timeout(4800)
 errors=[]
 p.on("pageerror",lambda exc:errors.append(str(exc)))
 p.on("response", lambda r: errors.append([r.url,r.status]) if r.status>=400 else None)
 q=p.locator
 def shot(name,sel=None):
    if os.getenv("FX_SHOTS"):
        if sel:q(sel).screenshot(path=os.path.join(os.environ['FX_SHOTS'],name+'.png'))
        else:p.screenshot(path=os.path.join(os.environ['FX_SHOTS'],name+'.png'))
 def fit():
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), p.evaluate("[innerWidth,document.documentElement.scrollWidth]")
 try:
    p.goto(url)
    q(".card").first.wait_for()
    # Supplies levels only, never generates or records music.
    p.evaluate("""() => {
      const w = new WebSocket(location.href.replace('http','ws')+'api/monitor');
      w.onopen=()=>{window.dataTimer=setInterval(()=>{
         let t=performance.now()/1000;
         let bins=Array.from({length:16},(_,i)=>i<5?(t%.5<.125?.91:.055):.08+.54*Math.abs(Math.sin(t*(i+1)*.62+i)));
         w.send(JSON.stringify({bins}));
      },20)}
    }""")
    q('#goLive').click()
    expect(q('#musicMeters>div')).to_have_count(5)
    expect(q('#liveBpm')).not_to_have_text('— BPM',timeout=8500)
    shot('mixer')
    q('#soloB').click()
    expect(q('#lvPos')).to_contain_text('100% B')
    q('[data-clock=auto]').click()
    q('#addCue').click()
    q('#cueCount').fill('4')
    q('#cueCount').press('Tab')
    q('#cueColour').select_option('dominant')
    q('#adaptiveRate').check()
    q('#nextCue').click()
    expect(q('#lvPos')).to_contain_text('2 /')
    shot('dj')
    p.once('dialog',lambda d:d.accept('Night mix'))
    q('#saveSet').click()
    expect(q('#savedSets')).to_contain_text('Night mix')
    q('[data-clock=beats]').click()
    q('#cueUnit').select_option('bars')
    q('#savedSets button').first.click()
    expect(q('[data-clock=auto]')).to_have_attribute('aria-pressed','true')
    q('#fiveSignal').click()
    q('#acceptChoice').click()
    expect(q('#layerCount')).to_have_text('3 on')
    q('[data-fx=wash]').click()
    q('[data-fx=trail]').click()
    expect(q('#layerCount')).to_have_text('5 on')
    q('[data-fx=chase]').click()
    expect(q('#layerCount')).to_have_text('4 on')
    expect(q('#dynamicState')).to_have_text('Spectrum')
    q('[data-palette=dominant]').click()
    shot('layers','#layerPanel')
    q('#apply').click()
    expect(q('#apply')).to_be_disabled()
    output=p.request.get(url+'api/state').json()['config']['outputs'][0]
    assert output['motion']['input1']=='loudness' and output['motion']['reactive_palette']=='dominant'
    assert output['focus']['chase']=='off' and output['focus']['trail']=='mid' and output['focus']['islands']=='downbeat'
    assert not output['enabled']
    q('[data-page=connectors]').click()
    expect(q('#cliPanel')).to_contain_text('Sendspin Python CLI')
    q('#connectBridge').click()
    expect(q('#sendNative')).to_be_visible()
    expect(q('#sendNative')).to_be_disabled()
    q('[data-page=connectors]').click()
    q('#connectMap').click()
    expect(q('#pxGrid')).to_be_visible()
    q('[data-page=connectors]').click()
    q('[data-open-route=android]').click()
    expect(q('#cxSteps')).to_contain_text('AriaCast')
    for width in [1280,1152,1040,971,872,795,690,653,575,420,360,320]:
        p.set_viewport_size(dict(width=width,height=950))
        for page in ['live','studio','connectors','advanced','lights','audio','signal','creator']:
            q('[data-page='+page+']').first.click()
            fit()
            if width==795 and page in ['live','advanced','connectors']:shot('fold'+page)
    print('Live controls + 5 signals, A/B, Auto DJ, playlists, set save, after-effects, connections and 96 viewport checks passed.')
 finally:
    print(errors[:10])
    b.close()
 assert not errors
