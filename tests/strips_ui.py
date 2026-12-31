"""Check per-output strip mapping on loopback. No active inputs or controllers."""
import os
from playwright.sync_api import sync_playwright, expect
from isolated_studio import isolated_studio


def check():
    with isolated_studio() as (url, _), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
        p = browser.new_page(viewport={"width": 375, "height": 800}, has_touch=True)
        p.set_default_timeout(5000)
        q, tap = p.locator, p.tap
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("response", lambda r: errors.append(r.url) if r.status>=400 else None)
        def outputs():
            return p.request.get(url+"api/state").json()["config"]["outputs"]
        def output():
            return outputs()[0]
        def save():
            tap("#saveOutput")
            expect(q("#studio")).to_be_visible()
        def form():
            tap("[data-page=lights]")
        def band(n,name):
            tap(f'button[aria-label="Strip {n} {name}"]')
        def field(n,key):
            return q(f'input[aria-label="Strip {n} {key}"]')
        p.goto(url)
        q(".card").first.wait_for()
        assert not output().get("strips")
        expect(q("#stripHint")).to_be_hidden()
        form()
        q("#pixels").fill("120")
        tap("#stripToggle")
        expect(q(".stripCard")).to_have_count(2)
        expect(field(2,"start")).to_have_value("61")
        tap("#choose-stripEffect2")
        q("#choiceFind").fill("energy")
        tap("#choiceItems [data-value=energy]")
        tap('[aria-label="Reverse strip 2"]')
        band(2,"Solo")
        band(2,"Treble")
        # The Studio range has a saved mix summary, never a local mix draft.
        expect(q(".stripMainCard .stripBank")).to_have_count(0)
        expect(q(".stripSources")).to_have_text("Kick + Bass + Mids + Treble")
        tap(".stripMixJump")
        expect(q("#bandSwitches")).to_be_focused()
        tap('button[aria-label="Solo Kick"]')
        tap('#bandSwitches [data-mask="2"]')
        tap("#apply")
        expect(q("#apply")).to_be_disabled()
        assert output()["react_bands"] == 3 and not output().get("strips")
        form()
        expect(q(".stripSources")).to_have_text("Kick + Bass")
        expect(field(2,"start")).to_have_value("120")
        expect(q("#stripEffect2")).to_have_value("energy")
        expect(q('button[aria-label="Strip 2 Treble"]')).to_have_attribute("aria-pressed","true")
        field(1,"end").fill("61")
        tap("#saveOutput")
        expect(q("#stripStatus")).to_contain_text("overlap")
        assert not output().get("strips")
        field(1,"end").fill("50")
        expect(q("#stripStatus")).to_contain_text("10 dark")
        q("#rows").fill("2")
        tap("#saveOutput")
        expect(q("#stripStatus")).to_contain_text("Rows")
        q("#rows").fill("1")
        tap("[data-protocol=govee]")
        expect(q("#stripStatus")).to_contain_text("Govee")
        tap("[data-protocol=wled]")
        tap("#lights .tuningSheet summary")
        q("#segments").fill("1-60")
        tap("#saveOutput")
        expect(q("#stripStatus")).to_contain_text("Clear Strip ranges")
        q("#segments").fill("")
        tap("#lights .tuningSheet summary")
        q("#pixels").fill("110")
        tap("#saveOutput")
        expect(q("#stripStatus")).to_contain_text("from 1 to 110")
        q("#pixels").fill("120")
        for w in [320,344,375,485,640,740,794,1024,1280,1600]:
            p.set_viewport_size({"width":w,"height":832})
            assert p.evaluate("""()=> {
                const row=document.getElementById('stripPanel');
                return row.scrollWidth<=row.clientWidth+1 && row.getBoundingClientRect().right<=innerWidth+1 &&
                [...row.querySelectorAll('button,input')].every(i=>i.scrollWidth<=i.clientWidth+2);
            }"""),w
        tap("#add")
        expect(q("#stripWorkspace")).to_be_hidden()
        second=outputs()[1]["id"]
        tap('.mxRow[data-output="main"] .mxIdentity')
        expect(field(2,"end")).to_have_value("61")
        save()
        expected=[dict(start=1,end=50,bands=3,effect="studio"),
                  dict(start=120,end=61,bands=8,effect="energy")]
        assert output()["strips"]==expected and output()["react_bands"]==3
        expect(q("#stripHint")).to_contain_text("LEDs 1 → 50")
        expect(q("#viewNote")).to_have_text("All strips")
        tap("#choose-geometry")
        tap('#choiceItems [data-value="panel"]')
        expect(q("#viewNote")).to_have_text("Virtual 2D")
        tap("#choose-geometry")
        tap('#choiceItems [data-value="auto"]')
        # Park the original split and change Studio's mask while it is hidden.
        # Restoring it must never bring back the saved Kick+Bass mask.
        tap("#stripEdit")
        tap("#stripToggle")
        expect(q("#stripWorkspace")).to_be_hidden()
        tap('[data-page="studio"]')
        tap('[data-tab="style"]')
        tap("#bandJump")
        tap("#bandSwitches [data-mask='15']")
        tap('button[aria-label="Solo Mids"]')
        tap("#apply")
        expect(q("#apply")).to_be_disabled()
        assert output()["strips"][0]["bands"]==4
        form()
        expect(q("#stripToggle")).to_have_text("Restore split")
        tap("#stripToggle")
        expect(q(".stripSources")).to_have_text("Mids")
        expect(q("#nativeToggle")).to_be_disabled()
        expect(q('.mxRow[data-output="main"]')).to_contain_text("strip 1")
        tap('.mxRow[data-output="main"] .mxBank button:first-child')
        tap(".mxApply")
        expect(q(".mxStatus")).to_contain_text("Mix saved")
        assert output()["strips"][0]["bands"]==5
        expect(q(".stripSources")).to_have_text("Kick + Mids")
        # Muting acts across all strips even when strip 1 has no gain.
        row = q('.mxRow[data-output="main"]')
        row.locator(".mxExpand").tap()
        for i in (0,2):
            row.locator(".mxAdjust input").nth(i).press("Home")
        expect(row).to_contain_text("Other strips can still respond")
        expect(row.locator(".mxMute")).to_have_text("Mute")
        row.locator(".mxMute").tap()
        expect(row.locator(".mxMute")).to_have_text("Unmute")
        row.locator(".mxMute").tap()
        expect(row.locator(".mxMute")).to_have_text("Mute")
        expect(row.locator(".mxAdjust input").first).to_have_value("0")
        tap(".mxDiscard")
        # Save geometry with a pending Studio edit. Keep the saved mask (5)
        # on the output and the unsaved one (2) in Studio until Apply look.
        tap(".stripMixJump")
        tap('button[aria-label="Solo Bass"]')
        form()
        expect(q(".stripSources")).to_have_text("Kick + Mids")
        save()
        assert output()["strips"][0]["bands"]==output()["react_bands"]==5
        assert output()["strips"][1]==expected[1]
        expect(q("#apply")).to_be_enabled()
        expect(q('#bandSwitches [data-mask="2"]')).to_have_attribute("aria-pressed","true")
        tap("#apply")
        expect(q("#apply")).to_be_disabled()
        assert output()["strips"][0]["bands"]==output()["react_bands"]==2
        assert output()["strips"][1]==expected[1]
        assert not outputs()[1].get("strips")
        p.reload()
        q(".card").first.wait_for()
        tap("#stripEdit")
        expect(q(".stripSources")).to_have_text("Bass")
        tap("#stripAdd")
        expect(field(3,"start")).to_have_value("51")
        expect(field(3,"end")).to_have_value("60")
        for _ in range(5):
            tap("#stripAdd")
        expect(q(".stripCard")).to_have_count(8)
        expect(q("#stripAdd")).to_be_disabled()
        tap("#stripEven")
        expect(field(8,"end")).to_have_value("120")
        tap('[aria-label="Remove strip 8"]')
        expect(q("#stripStatus")).to_contain_text("15 dark")
        tap("#stripToggle")
        tap("#stripToggle")
        expect(q(".stripCard")).to_have_count(7)
        save()
        assert len(output()["strips"])==7
        form()
        tap(f'.mxRow[data-output="{second}"] .mxIdentity')
        expect(q("#stripWorkspace")).to_be_hidden()
        tap('.mxRow[data-output="main"] .mxIdentity')
        tap("#stripToggle")
        save()
        expect(q("#stripHint")).to_be_hidden()
        assert not output().get("strips")
        assert not any(o["host"] or o["enabled"] for o in outputs())
        assert not errors, errors
        browser.close()
        print("Strips passed · two controllers, 10 viewport widths, 2–8 strips, independent bands, parked splits, pending Studio drafts, mixer, geometry conflicts and persistence.")


if __name__ == "__main__":
    check()
