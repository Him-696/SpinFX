"""Exercise the local feedback workflow without sending anything to GitHub."""
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from isolated_studio import isolated_studio


FORMS = [
    ("01-bug.yml", "Report a bug"),
    ("02-effect.yml", "Request an effect"),
    ("03-feature.yml", "Suggest a feature"),
    ("04-feedback.yml", "Beta feedback"),
    ("05-support.yml", "Get help"),
]
SIZES = [(320,640),(344,882),(375,740),(390,844),(486,848),(682,905),
         (740,360),(794,1420),(819,1000),(820,1000),(871,820),(966,900),
         (1024,768),(1141,800),(1280,840),(1440,900)]


def check_forms():
    """Check the local staging repository too when running from the release workspace."""
    template_dir = Path(__file__).resolve().parents[1] / ".github/ISSUE_TEMPLATE"
    if not template_dir.exists():
        template_dir = Path(__file__).resolve().parents[2] / "repo/.github/ISSUE_TEMPLATE"
    if not template_dir.exists():
        return
    import yaml

    for filename, name in FORMS:
        template = yaml.safe_load((template_dir / filename).read_text())
        assert template['name'] == name
        body = template['body']
        assert body[0]['type'] == 'markdown' and 'public' in body[0]['attributes']['value']
        assert body[1]['type'] == 'textarea' and body[1]['attributes']['label'] == 'Your notes'
        assert body[1]['validations']['required'] is True
        assert len({x['id'] for x in body[1:]}) == len(body) - 1
        for row in body[1:]:
            assert row['attributes']['label']
            assert row['type'] in ('input','textarea','dropdown')
            if row['type'] == 'dropdown':
                assert all(isinstance(x,str) for x in row['attributes']['options'])
    config = yaml.safe_load((template_dir / 'config.yml').read_text())
    assert config['blank_issues_enabled'] is False


def check():
    check_forms()
    with isolated_studio() as (url,root), sync_playwright() as pw:
        original = (root / 'studio.json').read_bytes()
        b = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
        p = b.new_page(has_touch=True, reduced_motion="reduce")
        p.set_default_timeout(6500)
        errors = []
        outside = []
        def guard(route):
            if urlsplit(route.request.url).netloc == urlsplit(url).netloc:
                route.continue_()
            else:
                outside.append(route.request.url)
                route.abort()
        p.context.route("**/*", guard)
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        p.add_init_script("""Object.defineProperty(navigator, 'clipboard', {value:{
          writeText: async s => { if(window.refuse)throw Error('clipboard disabled'); window.copied=s; }
        }});""")
        p.goto(url)
        q = p.locator
        q(".card").first.wait_for()
        p.evaluate("document.fonts.ready")
        for tab in ("studio","audio","advanced","lights","signal","creator"):
            q("[data-page="+tab+"]").click()
            q("#feedbackOpen").tap()
            expect(q("#feedback")).to_be_visible()
            p.keyboard.press("Escape")
            expect(q("#feedback")).to_be_hidden()
            expect(q("#feedbackOpen")).to_be_focused()
            expect(q("#"+tab)).to_be_visible()
        q("#crName").fill("Unpublished private draft")
        for w,h in SIZES:
            p.set_viewport_size(dict(width=w,height=h))
            q("#feedbackOpen").click()
            problems=p.evaluate("""()=> {
              const issues=[];
              if(document.documentElement.scrollWidth > innerWidth+1) issues.push('page overflow');
              const dlg=document.getElementById('feedback');
              if(dlg.scrollWidth > dlg.clientWidth+1) issues.push('dialog overflow');
              for(const el of document.querySelectorAll('#nav button,#feedbackOpen,#feedback button,#feedback a,#feedback textarea')){
                const box = el.getBoundingClientRect();
                if(!box.width)continue;
                if(box.width<24||box.height<32||box.left<0||box.right>innerWidth+1||
                    el.scrollWidth>el.clientWidth+2)issues.push([el.id||el.textContent,box.width,box.height,el.scrollWidth,el.clientWidth]);
              }
              return issues;
            }""")
            assert not problems, (w,h,problems)
            q("#feedbackClose").tap()
        expect(q("#crName")).to_have_value("Unpublished private draft")
        q("#feedbackOpen").press("Enter")
        expect(q("#feedbackCopy")).to_be_disabled()
        expect(q("#feedbackLink")).to_have_attribute("target","_blank")
        expect(q("#feedbackLink")).to_have_attribute("rel","noopener noreferrer")
        expect(q("#feedbackLink")).to_have_attribute("referrerpolicy","no-referrer")
        expect(q("#feedbackTopics button")).to_have_count(5)
        def topic(name):
            return q("#feedbackTopics").get_by_role("button",name=name,exact=True)
        for i,(template,name) in enumerate(FORMS):
            topic(name).tap()
            expect(topic(name)).to_have_attribute("aria-pressed","true")
            expect(q("#feedbackNote")).to_have_value("")
            q("#feedbackNote").fill(f"Local text {i} & # private")
            expect(q("#feedbackLink")).to_have_attribute(
                "href","https://github.com/Him-696/SpinFX/issues/new?template="+template)
            assert q("#feedbackTiming").is_visible() == (i in (0,3,4))
            q("#feedbackCopy").click()
            assert p.evaluate("window.copied").startswith(f"Local text {i} & # private\n\nSpinFX ")
        q("#feedbackClose").click()
        q("[data-page=signal]").click()
        p.wait_for_function("!document.querySelector('#report').disabled")
        q("#feedbackBug").click()
        expect(topic("Report a bug")).to_have_attribute("aria-pressed","true")
        expect(q("#feedbackNote")).to_have_value("Local text 0 & # private")
        q("#feedbackClear").click()
        q("#feedbackInclude").check()
        expect(q("#feedbackData")).to_contain_text("Output · WLED")
        q("#feedbackCopy").click()
        real = p.evaluate("window.copied")
        assert "Unpublished private draft" not in real and "Sending" in real
        # Deliberately feed private names and malformed values to the local summary.
        p.evaluate("""window.spinFeedback(() => ({audio: {source:'sendspin', title:'SecretTrack',
          group_name:'MyRoom',error:'10.1.2.3',blocks:132,drops:'123.45.67.89',
          decode_errors:0,stream_timing:{start_decode_ms:24,resume_ms:301}},
          output:{host:'10.1.2.3',name:'SecretStrip',protocol:'wled',error:'token=123',
          composition_name:'PRIVATE',send_state:'MyRoom',target_fps:60,frames_per_second:59,
          max_gap_ms:18,latency:{state:'warning',median_ms:19,replies:18,p95_ms:102}}}))""")
        q("#feedbackRefresh").click()
        q("#feedbackCopy").click()
        msg = p.evaluate("window.copied")
        assert all(x not in msg for x in ('Secret','10.1.2.3','MyRoom','PRIVATE','token','123.45.67.89'))
        assert all(x in msg for x in ('Sendspin','132','59 fps','18 ms','102 ms','301 ms'))
        p.evaluate("""window.spinFeedback(() => ({audio:{source:'MyRoom'},
          output:{protocol:'govee',frames_per_second:2,max_gap_ms:55555,send_state:'Holding colour'}}))""")
        q("#feedbackRefresh").click()
        message=q("#feedbackData").inner_text()
        assert '2 /s' in message and '55555' not in message and 'MyRoom' not in message
        topic("Get help").click()
        expect(q("#feedbackInclude")).not_to_be_checked()
        p.evaluate("window.refuse=true")
        q("#feedbackCopy").click()
        expect(q("#feedbackFallback")).to_be_visible()
        assert "Local text 4" in q("#feedbackFallback").input_value()
        q("#feedbackClear").click()
        expect(q("#feedbackFallback")).to_be_hidden()
        expect(q("#feedbackFallback")).to_have_value("")
        p.evaluate("window.spinFeedback(()=>null)")
        q("#feedbackInclude").click()
        expect(q("#feedbackStatus")).to_contain_text("Waiting for fresh")
        expect(q("#feedbackInclude")).not_to_be_checked()
        expect(q("#feedbackCopy")).to_be_disabled()
        q("#feedbackClose").click()
        p.reload()
        q(".card").first.wait_for()
        q("#feedbackOpen").click()
        for _,name in FORMS:
            topic(name).click()
            expect(q("#feedbackNote")).to_have_value("")
        assert not errors,errors
        assert not outside,outside
        assert original==(root/'studio.json').read_bytes()
        b.close()
        print(f"Feedback passed · five forms, six pages, {len(SIZES)} viewport sizes, no automatic external requests, isolated drafts, redacted timing, stale data and blocked clipboard.")


if __name__=="__main__":
    check()
