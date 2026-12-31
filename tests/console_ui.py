"""Verify the shipped console, responsive controls, theme and Creator outside Home Assistant."""
import json
import os
from playwright.sync_api import sync_playwright, expect
from isolated_studio import isolated_studio


def check():
    with isolated_studio() as (url, root), sync_playwright() as pw:
        original = (root / 'studio.json').read_bytes()
        b = pw.chromium.launch(executable_path=os.environ.get('SPINFX_CHROME'))
        p = b.new_page(has_touch=True, reduced_motion="reduce")
        errors = []
        p.set_default_timeout(7500)
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("response",lambda r:errors.append(r.url) if r.status>=400 else None)
        p.goto(url)
        q=p.locator
        p.wait_for_selector('.card')
        p.evaluate('document.fonts.ready')
        fonts = p.evaluate('Array.from(document.fonts).map(f=>[f.family,f.status])')
        assert len(fonts)==3 and all(f[1]=='loaded' for f in fonts), fonts
        assert 'Barlow Condensed' in q('.brand small').evaluate('x=>getComputedStyle(x).fontFamily')
        assert q('.brand small').text_content()==p.request.get(url+'api/state').json()['version']
        sizes=[(320,640),(344,882),(375,740),(390,844),(486,848),(682,905),
               (740,360),(794,1420),(819,1000),(820,1000),(871,820),(1024,768),(1440,900)]
        for name in ('creator','audio','advanced','lights','signal','studio','live','connectors'):
            tab=q('[data-page='+name+']')
            tab.tap()
            expect(tab).to_have_attribute('aria-current','page')
            expect(q('#'+name)).to_be_visible()
            assert tab.evaluate("x=>getComputedStyle(x).color")=='rgb(255, 218, 57)'
            for width,height in sizes:
                p.set_viewport_size(dict(width=width,height=height))
                problems=p.evaluate("""()=> {
                  const issues=[];
                  if(document.documentElement.scrollWidth>innerWidth+1)issues.push('page overflow');
                  for(const el of document.querySelectorAll('#nav button,#screens button,#setup,#enable,#expand,#creator .cr-work button')){
                    const box=el.getBoundingClientRect();
                    if(!box.width)continue;
                    if (box.width<24||box.height<32||box.left<0||box.right>innerWidth+1||
                        el.scrollWidth>el.clientWidth+2) issues.push([el.id||el.textContent,box.width,box.height,el.scrollWidth,el.clientWidth]);
                  }
                  return issues;
                }""")
                assert not problems,(name,width,problems)
        p.set_viewport_size(dict(width=794,height=1420))
        q('[data-page=creator]').tap()
        original_name='Unsaved arc'
        q('#crName').fill(original_name)
        q('#crLanes [data-lane="2"]').tap()
        q('#crTabs [data-value=Zone]').press('Enter')
        expect(q('#crTabs [data-value=Zone]')).to_be_focused()
        q('#crEditor [data-value=middle]').tap()
        expect(q('[data-active=true] .cr-extent')).to_have_text('25–75%')
        expect(q('#crMeters b')).to_have_text(['0%']*4)
        q('#crQuiet button').tap()
        expect(q('#audio')).to_be_visible()
        q('[data-page=creator]').tap()
        expect(q('#crName')).to_have_value(original_name)
        expect(q('[data-active=true] .cr-extent')).to_have_text('25–75%')
        expect(q('#crTabs [data-value=Zone]')).to_have_attribute('aria-pressed','true')
        for i in range(11):
            q('#creator [data-op=browse]').tap()
            q('[data-template="'+str(i)+'"]').tap()
            if q('#ask').is_visible(): q('#acceptChoice').tap()
            expect(q('#crShelf')).to_be_hidden()
            assert 1<=q('#crLanes .cr-lane').count()<=8
        # Traverse every shape, trigger, band, direction, blend, swatch, and zone shortcut.
        counts = {}
        for tab,keys in [('Shape',['kind']),('Sound',['source','input','trigger']),('Motion',['direction']),
                         ('Zone',['range']),('Colour',['colour','blend'])]:
            q('#crTabs [data-value='+tab+']').click()
            for key in keys:
                options=q('#crEditor [data-key='+key+']')
                counts[key]=options.count()
                assert counts[key]
                # Studio mix and Spectrum centre are still single choices. The
                # nine local inputs are toggles, plus an All nine shortcut.
                if key == 'source':
                    assert options.all_text_contents() == ['Studio mix', 'Spectrum centre']
                if key == 'input':
                    assert options.all_text_contents() == ['Kick', 'Bass', 'Mids', 'Treble', 'Beat',
                        'Downbeat', 'Transient', 'Spectrum', 'Loudness', 'All nine']
                    assert options.evaluate_all("items=>items.map(b=>+b.dataset.value)") == [
                        1, 2, 4, 8, 16, 32, 64, 128, 256, 511]
                    expect(q('#crEditor [data-key=input][aria-pressed=true]')).to_have_count(0)
                for i in range(counts[key]):
                    opt=options.nth(i)
                    opt.click()
                    if key!='range':expect(opt).to_have_attribute('aria-pressed','true')
                if key == 'input':
                    expect(q('#crInputCount')).to_have_text('9 / 9')
                    options.nth(4).click()
                    expect(options.nth(4)).to_have_attribute('aria-pressed', 'false')
                    expect(q('#crInputCount')).to_have_text('8 / 9')
                    options.last.click()
                    expect(q('#crEditor [data-key=input][aria-pressed=true]')).to_have_count(10)
        assert counts['kind']==17 and counts['source']==2 and counts['input']==10
        assert not errors,errors
        assert original==(root/'studio.json').read_bytes()
        b.close()
        print('Three fonts, eight pages at 13 widths, keyboard focus, audio shortcut, draft retention, eleven templates and',json.dumps(counts),'passed.')


if __name__=='__main__':
    check()
