"""Local UI checks with simulated outputs and no hardware or browser storage."""
import copy
import os
from playwright.sync_api import expect, sync_playwright
from isolated_studio import isolated_studio
from engine import BASE


SECTIONS = {
    'live': ('signals', 'preview', 'booth', 'sets'),
    'lights': ('mixer', 'controller', 'layout', 'strips'),
    'signal': ('latency', 'streams', 'receive', 'send'),
}
SIZES = [(320, 640), (360, 810), (412, 915), (540, 840), (680, 360),
         (762, 810), (1024, 768), (1366, 840)]


def check():
    cfg = copy.deepcopy(BASE)
    cfg['audio']['sendspin'] = False
    cfg['outputs'][0].update(name="North bedroom chandelier west corner", pixels=180,
                             mode="rgbw", effect="energy")
    cfg['outputs'].append(dict(copy.deepcopy(cfg['outputs'][0]), id='aux',
                               protocol='govee', name='Reading lamp'))
    with isolated_studio(cfg) as (url, root), sync_playwright() as pw:
        original = (root / 'studio.json').read_bytes()
        browser = pw.chromium.launch(executable_path=os.environ.get('SPINFX_CHROME'))
        p = browser.new_page(has_touch=True, reduced_motion='reduce',
                             viewport={'width': 360, 'height': 810})
        p.set_default_timeout(6000)
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.on('response', lambda r: errors.append(r.url) if r.status >= 400 else None)
        p.goto(url)
        q = p.locator
        q('.card').first.wait_for()
        p.evaluate('document.fonts.ready')
        nav = lambda k: q('#nav [data-page=' + k + ']')
        assert (nav('live').locator('path').first.get_attribute('d') !=
                nav('audio').locator('path').first.get_attribute('d'))
        q('#goLive').tap()
        expect(q('#booth')).to_be_focused()
        expect(q('#booth')).to_be_in_viewport()
        nav('studio').tap()
        q('#goMusic').tap()
        expect(q('#live .sectionJumps')).to_be_in_viewport()
        for page in ['studio', 'creator', *SECTIONS]:
            nav(page).tap()
            expect(nav(page)).to_have_attribute('aria-current', 'page')
            for width, height in SIZES:
                p.set_viewport_size(dict(width=width, height=height))
                issues = p.evaluate("""() => {
                    const issues = [];
                    if (document.documentElement.scrollWidth > innerWidth + 1)
                        issues.push('page overflow');
                    const controls = document.querySelectorAll(
                        '#nav button,#screens button,#expand,.cr-lane [data-solo],'+
                        '.cr-lane [data-mute],.sectionJumps button,#add,#report'
                    );
                    for (const el of controls) {
                        const r = el.getBoundingClientRect();
                        if (!r.width) continue;
                        if (r.width < 40 || r.height < 40 || r.left < -1 ||
                            r.right > innerWidth + 1 || el.scrollWidth > el.clientWidth + 2)
                            issues.push([el.id || el.textContent,r.width,r.height,r.right]);
                    }
                    return issues;
                }""")
                assert not issues, (page, width, issues)
            p.set_viewport_size(dict(width=360, height=810))
            if page == 'creator':
                for op in ['mute', 'solo']:
                    control = q('.cr-lane [data-' + op + ']').first
                    for expected in ('true', 'false'):
                        control.tap()
                        expect(control).to_have_attribute('aria-pressed', expected)
            if page in SECTIONS:
                row = q('#' + page + ' .sectionJumps')
                expect(row.locator('button:visible')).to_have_count(len(SECTIONS[page]))
                for i, key in enumerate(SECTIONS[page]):
                    link = row.locator('[data-jump=' + key + ']')
                    target = q('#' + link.get_attribute('aria-controls'))
                    if i % 2:
                        link.press('Enter')
                    else:
                        link.tap()
                    expect(target).to_be_focused()
                    expect(target).to_be_in_viewport()
                    assert p.url == url, p.url
        # Whole-light outputs cannot measure WLED latency. Their section link
        # should disappear and come back when switching the selected lamp.
        for output, count in [('aux', 0), (cfg['outputs'][0]['id'], 1)]:
            q('#choose-target').tap()
            q('#choiceItems [data-value="' + output + '"]').tap()
            expect(q('#target')).to_have_value(output)
            expect(q('#signal [data-jump=latency]:visible')).to_have_count(count)
        assert not errors, errors
        assert (root / 'studio.json').read_bytes() == original
        browser.close()
        print('Five workspaces at eight widths, twelve section jumps, mixer shortcuts, '
              'touch and keyboard controls, and unchanged saved settings passed.')


if __name__ == '__main__':
    check()
