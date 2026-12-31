"""Check compact Studio controls and helper panels in a disposable project."""
import os
from playwright.sync_api import sync_playwright
from isolated_studio import isolated_studio


def check():
    with isolated_studio() as (url, root), sync_playwright() as pw:
        original = (root / "studio.json").read_bytes()
        b = pw.chromium.launch(executable_path=os.getenv("SPINFX_CHROME"))
        p = b.new_page(has_touch=True, reduced_motion="reduce")
        p.set_default_timeout(4000)
        p.goto(url)
        q = p.locator
        q(".card").first.wait_for()
        p.evaluate("document.fonts.ready")
        failures = []
        sizes = (320, 344, 360, 375, 398, 412, 486, 540, 541, 575, 600, 653, 682, 795, 871, 961, 1030, 1152, 1280, 1440)

        def check_layout(tab, selector, minimum, shot):
            for w in sizes:
                p.set_viewport_size({"width": w, "height": 800})
                result = q(selector).evaluate_all("""(items, minimum) => {
                    const check = items.filter(e=>e.getBoundingClientRect().width>0)
                    const bad = check.filter(e=>{
                        const b=e.getBoundingClientRect()
                        return b.width<minimum || b.height<minimum || e.scrollWidth>e.clientWidth+1 ||
                            b.left < -1 || b.right > innerWidth+1
                    }).map(e=>[e.id || e.className, e.clientWidth, e.scrollWidth, e.offsetHeight])
                    if (!check.length || document.documentElement.scrollWidth>innerWidth+1)bad.push('page')
                    return bad.slice(0,4)
                }""", minimum)
                if result:
                    failures.append((tab, w, result))
                if os.getenv("FX_SHOTS") and w in [320,575,682,961]:
                    q(shot).first.screenshot(path=f"{os.environ['FX_SHOTS']}/{tab}-{w}.png")

        q("#dynamicPanel summary").tap()
        check_layout("studio", ".paletteTools .icon, .tile .star, #dynamicModes button", 40, "#style")
        for tab in ("lights", "audio"):
            q("[data-page=" + tab + "]").tap()
            q("#" + tab + " .tuningSheet>summary").tap()
            check_layout(tab, "#" + tab + " .tuningSheet .parameter .tiny", 40,
                         "#" + tab + " .tuningSheet .parameter")
        q("[data-page=signal]").tap()
        check_layout("feedback", "#feedbackBug", 40, "#feedbackStrip")
        q("[data-page=creator]").tap()
        q("#crLayout [data-value=matrix]").tap()
        q("#crTabs [data-value=Sound]").tap()
        p.get_by_role("button", name="All nine", exact=True).tap()
        check_layout("lanes", "#crLanes, #crLanes button, #crLanes small", 0, "#crLanes")
        q("#crGuide>summary").tap()
        check_layout("guide", "#crGuide .cr-score li", 0, "#crGuide .cr-score")
        assert not failures, failures
        assert (root / "studio.json").read_bytes() == original
        b.close()
        print("Studio, advanced resets, report button and Creator layers and guide fit", len(sizes), "widths.")


if __name__ == "__main__":
    check()
