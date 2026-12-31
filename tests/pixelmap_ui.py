"""Exercise the visual map on a disposable loopback Studio with outputs disabled."""
import os
from playwright.sync_api import sync_playwright, expect
from isolated_studio import isolated_studio


def check():
    with isolated_studio() as (url, _), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
        page = browser.new_page(viewport={"width": 360, "height": 830}, has_touch=True)
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        tap, q = page.tap, page.locator
        def stored():
            return page.request.get(url+"api/state").json()["config"]["outputs"][0]["device"]["segments"]
        def cell(pos):
            tap('#pxGrid button[data-pos="' + str(pos) + '"]')
        def current():
            return q("#segments").input_value()
        def check_map(s):
            assert current() == s, (current(),s)
        page.goto(url)
        q(".card").first.wait_for()
        tap("[data-page=lights]")
        q("#pixels").fill("6")
        q("#rows").fill("2")
        tap("#pxPanel > summary")
        expect(q("#pxGrid button")).to_have_count(6)
        cell(2)
        cell(5)
        check_map("map:1,5,3,4,2,6")
        tap('[data-pxtool="gap"]')
        cell(4)
        check_map("map:1,5,3,-,2,6")
        tap("#pxUndo")
        check_map("map:1,5,3,4,2,6")
        tap("#pxRedo")
        check_map("map:1,5,3,-,2,6")
        tap('[data-pxtool="wire"]')
        q("#pxAddress").fill("4")
        cell(4)
        cell(1)
        check_map("map:5,1,3,4,2,6")
        tap("#pxSnake")
        check_map("map:1,2,3,6,5,4")
        tap("#pxColumns")
        check_map("map:1,3,5,2,4,6")
        tap("#pxReverse")
        check_map("map:6,4,2,5,3,1")
        tap("#serpentine")
        expect(q("#pxSnake")).to_be_disabled()
        expect(q("#pxWarning")).to_contain_text("runs before")
        tap("#serpentine")
        assert not stored()
        tap("#pxText summary")
        for bad in ("1,1,3,4,5,6", "1,0,3,4,5,6", "-,-,-,-,-,-", "1,2", '{"map":[1,2,3,4,5,6]}',
                    '{"width":2,"map":[0,1,2,3,4,5]}', '{"map":[0,-1,-1,1.1,2,3]}', '[1,2]', '{}'):
            q("#pxPaste").fill(bad)
            tap("#pxUse")
            expect(q("#pxMsg")).to_have_class("pxError")
            check_map("map:6,4,2,5,3,1")
        q("#pxPaste").fill(' 4,3,2, -, 6,5 ')
        tap("#pxUse")
        check_map("map:4,3,2,-,6,5")
        q("#pxFile").set_input_files(dict(name="ledmap.json",mimeType="application/json",
            buffer=b'{"width":3,"height":2,"map":[3,1,-1,5,4,2]}'))
        expect(q("#pxMsg")).to_contain_text("File checked")
        check_map("map:4,3,2,-,6,5")
        tap("#pxUse")
        check_map("map:4,2,-,6,5,3")
        assert not stored()
        tap('[data-protocol="govee"]')
        expect(q("#pixelEditor")).to_be_hidden()
        check_map("")
        tap('[data-protocol="wled"]')
        expect(q("#pixelEditor")).to_be_visible()
        check_map("map:4,2,-,6,5,3")
        tap("#saveOutput")
        expect(q("#studio")).to_be_visible()
        assert stored() == "map:4,2,-,6,5,3"
        page.reload()
        q(".card").first.wait_for()
        tap("[data-page=lights]")
        tap("#pxPanel > summary")
        expect(q("#pxGrid button[data-pos='3']")).to_have_class("pxGap")
        tap("#pxClear")
        check_map("")
        q("#pixels").fill("4096")
        q("#rows").fill("64")
        tap("#pxSnake")
        assert current().startswith("map:1,2,") and current().endswith(",4034,4033")
        assert len(current()) < 21000
        q("#pxFind").fill("4096")
        tap("#pxGo")
        expect(q("#pxGrid button[data-pos='4096']")).to_be_focused()
        tap("#pxText summary")
        tap("#pxShow")
        expect(q("#pxPaste")).to_have_value(current())
        for w in (320,344,375,480,650,760,900,1024,1260,1600):
            page.set_viewport_size({"width":w,"height":845})
            assert page.evaluate("""() => {
              const p = document.querySelector('#pixelEditor');
              return p.clientWidth + 2 >= p.scrollWidth && p.getBoundingClientRect().right <= innerWidth+2;
            }"""),w
        tap("#pxClear")
        q("#rows").fill("1")
        q("#pixels").fill("180")
        tap('[data-pxtool="swap"]')
        cell(1)
        q("#pxFind").fill("180")
        q("#pxFind").press("Enter")
        cell(180)
        assert current().startswith("map:180,2,") and current().endswith(",179,1")
        assert stored() == "map:4,2,-,6,5,3"
        before = current()
        tap("#add")
        expect(q("#pxBadge")).to_have_text("Regular wiring")
        check_map("")
        tap("#pxReverse")
        second_map = current()
        assert second_map.startswith("map:240,239,")
        tap('.mxRow[data-output="main"] .mxIdentity')
        expect(q("#pxBadge")).to_have_text("180 / 180 mapped")
        check_map(before)
        tap("#pxClear")
        tap("#stripToggle")
        expect(q("#pxWarning")).to_contain_text("Strip effects")
        expect(q("#pxWork")).to_be_hidden()
        assert not errors,errors
        browser.close()
        print("Pixel map passed · 3 tools, undo/redo, WLED and text imports, validation, draft isolation, "
              "persistence, Govee, split strips, 4096 pixels and 10 widths")


if __name__ == "__main__":
    check()
