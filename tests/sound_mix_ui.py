"""Exercise all nine Studio sound sources with a disposable local project."""

from copy import deepcopy
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from isolated_studio import isolated_studio
from engine import BASE


def exercise(page, url):
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.on('response', lambda r: errors.append((r.status, r.url)) if r.status >= 400 else None)
    page.set_default_timeout(6500)
    q = page.locator
    mix = q('#bandSwitches')

    def select(mask):
        mix.locator(f'[data-mask="{mask}"]').click()

    def solo(name):
        mix.get_by_role('button', name='Solo ' + name, exact=True).click()

    def state():
        return page.request.get(url + 'api/state').json()['config']

    page.goto(url)
    q('.card').first.wait_for()
    q('[data-tab=mix]').click()
    rows = mix.locator('.sourceRow')
    expect(rows).to_have_count(9)
    expect(mix.locator('.sourceName')).to_have_text([
        'Kick', 'Bass', 'Mids', 'Treble', 'Beat', 'Downbeat', 'Transient', 'Spectrum', 'Loudness'
    ])
    expect(q('#mixCount')).to_have_text('4/9')
    select(16)
    expect(q('#bandSummary')).to_have_text('Kick + Bass + Mids + Treble + Beat')
    for bit in (1, 2, 4, 8):
        select(bit)
    expect(q('#bandSummary')).to_have_text('Beat')
    select(16)
    expect(q('#mixCount')).to_have_text('1/9')
    select(15)
    select(2)
    expect(q('#bandSummary')).to_have_text('Kick + Mids + Treble')
    select(2)
    expect(q('#mixCount')).to_have_text('4/9')
    solo('Bass')
    expect(q('#bandSummary')).to_have_text('Bass')
    select(32)
    solo('Loudness')
    expect(q('#bandSummary')).to_have_text('Loudness')
    solo('Loudness')
    expect(q('#bandSummary')).to_have_text('Bass + Downbeat')
    select(511)
    expect(mix.locator('input:enabled')).to_have_count(9)

    # Inspect preview payloads locally during exhaustive button checks to
    # avoid flooding the real rendering loop with thousands of rapid edits.
    page.evaluate("""() => {
      const root = document.getElementById('bandSwitches');
      const rows = [...root.querySelectorAll('.sourceRow')];
      const send = WebSocket.prototype.send;
      let last;
      try {
        WebSocket.prototype.send = function(s) {last = JSON.parse(s).output};
        for(let mask=1; mask<=511; mask++){
          root.querySelector('[data-mask="15"]').click();
          let first = true;
          rows.forEach((row,i) => {
            if (!(mask & (1<<i))) return;
            row.querySelector(first ? '.sourceSolo' : '.sourceName').click();
            first = false;
          });
          rows.forEach((row,i) => {
            const on = !!(mask & (1<<i));
            if (row.querySelector('input').disabled === on ||
                row.querySelector('.sourceName').getAttribute('aria-pressed') !== String(on))
              throw Error('Incorrect button or gain for ' + mask);
          });
          if (last.react_bands !== mask) throw Error('Preview mask ' + mask);
        }
      } finally {WebSocket.prototype.send = send;}
    }""")
    q('#unity').click()
    solo('Spectrum')
    gain = mix.get_by_role('slider', name='Spectrum')
    gain.press('Home')
    expect(q('#mixGuide')).to_contain_text('zero')
    gain.press('End')
    expect(q('#mixGuide')).not_to_contain_text('zero')
    select(1)
    select(32)
    select(64)
    select(256)
    mix.get_by_role('slider', name='Downbeat').press('ArrowRight')
    expect(q('#bandSummary')).to_have_text('Kick + Downbeat + Transient + Spectrum + Loudness')

    # Stepped synthetic levels only, no playback, recording or external input.
    page.evaluate("""() => {
      const w = new WebSocket(location.href.replace('http','ws')+'api/monitor');
      w.onopen=()=>setInterval(()=>{
        let t=performance.now()/1000;
        const bins=Array.from({length:16},(_,i)=>i<5?(t%.5<.125?.91:.055):.08+.54*Math.abs(Math.sin(t*(i+1)*.62+i)));
        w.send(JSON.stringify({bins}));
      },20);
    }""")
    expect(q('#signalMixers small').last).to_have_text('Local')
    expect(q('#mixTempo')).not_to_have_text('— BPM', timeout=9500)
    expect(q('#quickLevels')).not_to_have_text('Mix peak · 0%')
    page.evaluate("document.activeElement.blur()")
    if os.getenv('FX_SHOTS'):
        q('#hold').click()
    for width in (320, 360, 412, 794, 1024, 1440):
        page.set_viewport_size({'width': width, 'height': 1150})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        assert rows.evaluate_all("""rows => rows.every(row =>
          getComputedStyle(row).display === 'grid' && row.offsetHeight <= 64 &&
          row.scrollWidth <= row.clientWidth + 1 &&
          [...row.querySelectorAll('button')].every(el =>
            el.offsetWidth >= 44 && el.offsetHeight >= 44 && el.scrollWidth <= el.clientWidth + 1))"""), width
        if os.getenv('FX_SHOTS'):
            target = Path(os.environ['FX_SHOTS'])
            target.mkdir(parents=True, exist_ok=True)
            q('#mix').screenshot(path=target / f'mix-{width}.png')
            if width in (412, 794, 1440):
                page.set_viewport_size({'width': width, 'height': 1340 if width == 1440 else 1750})
                page.evaluate("window.scrollTo(0, 0); document.querySelector('.inspector').scrollTop = 0")
                page.screenshot(path=target / f'studio-{width}.png')
    q('[data-tab=saved]').click()
    q('#presetName').fill('Signals')
    q('#store').click()
    expect(q('[aria-label="Load Signals"]')).to_be_visible()
    preset = state()['presets']['Signals']
    assert preset['react_bands'] == 481 and preset['signal_gains'] == [1, 1.01, 1, 3, 1]
    assert state()['outputs'][0]['react_bands'] == 15
    page.reload()
    q('[data-tab=saved]').click()
    q('[aria-label="Load Signals"]').click()
    q('#bandJump').click()
    expect(gain).to_have_value('3')
    q('#apply').click()
    expect(q('#apply')).to_be_disabled()
    saved = state()['outputs'][0]
    assert saved['react_bands'] == preset['react_bands']
    assert saved['signal_gains'] == preset['signal_gains'] and not saved['enabled']
    q('#unity').click()
    expect(q('#mixCount')).to_have_text('4/9')
    expect(gain).to_have_value('1')
    q('#undo').click()
    expect(q('#mixCount')).to_have_text('5/9')
    expect(gain).to_have_value('3')
    q('[data-effect="mix_aftershock"]').click()
    q('#bandJump').click()
    solo('Beat')
    expect(q('#roleMap,#roleRows,#routeAll')).to_have_count(0)
    expect(q('#movementJump')).to_be_hidden()
    expect(q('#bandSummary')).to_have_text('Beat')
    expect(q('#mix .sourceRow')).to_have_count(9)
    q('#filters').get_by_role('button', name='Matrix', exact=True).click()
    q('.card[data-effect]').first.click()
    q('#bandJump').click()
    select(511)
    expect(mix.locator('input:enabled')).to_have_count(9)
    q('#mixHelp summary').click()
    q('#mixLive').click()
    expect(q('#musicMeters')).to_be_visible()
    assert not errors, errors


if __name__ == '__main__':
    config = deepcopy(BASE)
    config['audio']['sendspin'] = False
    config['outputs'][0].update(name='Studio strip', pixels=180, effect='energy')
    with isolated_studio(config) as (url, _), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('SPINFX_CHROME'))
        try:
            page = browser.new_page(viewport={'width': 1280, 'height': 930}, reduced_motion='reduce')
            exercise(page, url)
        finally:
            browser.close()
    print('Sound mix passed: 511 preview masks, Solo, meters, six widths, presets, roles, matrix and Live.')
