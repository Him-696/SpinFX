"""Studio controls, browser-only preferences and output isolation. No controller."""

from copy import deepcopy
import os

from playwright.sync_api import expect, sync_playwright

from isolated_studio import isolated_studio
from engine import BASE


def run():
    cfg = deepcopy(BASE)
    cfg["audio"]["sendspin"] = False
    original = cfg["outputs"][0]
    original.update(name="Fold 6", effect="energy", mode="rgbw", pixels=180)
    original["device"]["hold_ms"] = 10000
    cfg["outputs"].append(dict(deepcopy(original), id="second", name="Back", rows=10))
    with isolated_studio(cfg) as (url, _), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
        page = browser.new_page(viewport={"width": 794, "height": 1450}, has_touch=True)
        page.set_default_timeout(6500)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))

        def restrict(route):
            resource = route.request.url
            if resource.startswith((url, "data:", "blob:")):
                route.continue_()
            else:
                errors.append(f"Unexpected request: {resource}")
                route.abort()

        def check_response(response):
            if response.status >= 400:
                errors.append(f"HTTP {response.status} for {response.url}")

        page.route("**/*", restrict)
        page.on("response", check_response)
        page.goto(url)
        q, click = page.locator, page.click
        q(".card").first.wait_for()
        start = page.request.get(url + "api/state").json()

        def state():
            return page.request.get(url + "api/state").json()["config"]

        def choose(key, value):
            click("#choose-" + key)
            click(f'#choiceItems [data-value="{value}"]')
            expect(q("#" + key)).to_have_value(value)

        def swatches():
            return q("#swatches input").evaluate_all("(els) => els.map(el => el.value)")

        def apply():
            click("#apply")
            expect(q("#apply")).to_be_disabled()
            return state()["outputs"][0]

        # Every geometry, rendered from an idle source, must leave the device intact.
        for geometry, shape in (
            ("device", "180 LEDs"),
            ("strip", "180 LEDs"),
            ("panel", "32 × 16 matrix"),
            ("square", "16 × 16 matrix"),
            ("wide", "64 × 32 matrix"),
            ("tall", "16 × 32 matrix"),
            ("auto", "180 LEDs"),
        ):
            choose("geometry", geometry)
            expect(q("#shape")).to_contain_text(shape)
            expect(q("#screens [data-view]:visible")).to_have_count(
                0 if "matrix" in shape else 3
            )
            expect(q("#apply")).to_be_disabled()
        expect(q("#editTabs [data-tab=style]")).to_have_attribute("aria-pressed", "true")
        for view in ("trail", "ring", "pixels"):
            item = q(f"#screens [data-view={view}]")
            item.click()
            expect(item).to_have_attribute("aria-pressed", "true")
            expect(q("#screens [data-view][aria-pressed=true]")).to_have_count(1)
        click("#hold")
        expect(q("#monitorLabel")).to_have_text("Preview paused")
        click("#hold")
        expect(q("#awaiting")).to_be_visible()
        click("#listenInput")
        expect(q("#audio")).to_be_visible()
        click('[data-page="studio"]')
        click("#setup")
        expect(q("#lights")).to_be_visible()
        click('[data-page="studio"]')

        # Sort, keyboard shortcuts, empty state, wrapping, browser-local hearts.
        click("#browse")
        expect(q("#libraryTop")).to_be_focused()
        page.keyboard.press("/")
        expect(q("#search")).to_be_focused()
        page.fill("#search", "no results for anything")
        expect(q("#grid .empty")).to_be_visible()
        expect(q("#next")).to_be_disabled()
        expect(q("#prev")).to_be_disabled()
        page.fill("#search", "")
        choose("order", "az")
        assert q(".card > span").evaluate_all("""els => els.every((el, i) =>
            !i || els[i-1].textContent.localeCompare(el.textContent)<=0)""")
        first, last = [q(".card > span").nth(i).text_content() for i in (0, -1)]
        click(".card")
        click("#prev")
        expect(q("#name")).to_have_text(last)
        page.keyboard.press("ArrowRight")
        expect(q("#name")).to_have_text(first)
        choose("order", "recent")
        assert q(".card > span").all_text_contents()[:2] == [first, last]
        expect(q("#fav")).to_have_attribute("aria-pressed", "false")
        click("#fav")
        expect(q("#fav")).to_have_attribute("aria-pressed", "true")
        page.reload()
        click("#filters button:last-child")
        expect(q(".card")).to_have_count(1)
        expect(q(".card > span")).to_have_text(first)
        click(".tile .star")
        expect(q(".card")).to_have_count(0)
        click("#filters button:first-child")
        assert state() == cfg

        # The visible swatches and name must update for each chosen palette.
        names = q("#scheme option").evaluate_all(
            "els => els.map(e=>e.value).filter(v=>v!=='Custom')"
        )
        assert len(names) == len(set(names)) and len(names) >= 52
        seen = set()
        for name in names:
            choose("scheme", name)
            expect(q("#choose-scheme")).to_have_text(name)
            stops = tuple(swatches())
            assert len(stops) == 5 and stops not in seen, (name, stops)
            seen.add(stops)
        for i, value in enumerate(["#ab1277", "#0a128f", "#2be12a", "#552220", "#baac88"]):
            q("#swatches input").nth(i).fill(value)
        expect(q("#choose-scheme")).to_have_text("Custom")
        before = swatches()
        click("#invertPalette")
        assert swatches() == before[::-1]
        click("#shiftPalette")
        rotated = [before[0], *before[:0:-1]]
        assert swatches() == rotated
        click("#shufflePalette")
        shuffled = swatches()
        assert shuffled != rotated and sorted(shuffled) == sorted(before)
        for title, value in (
            ("Brightness", "0.79"),
            ("Speed", "0.31"),
            ("Intensity", "0.64"),
        ):
            page.get_by_role("slider", name=title, exact=True).fill(value)
        page.check("#mirror")
        page.check("#flip")
        page.uncheck("#sliders input[type=checkbox]")
        click("#bandJump")
        for i, value in enumerate(["0", "0.61", "1.48", "2.27"]):
            q("#mixers input").nth(i).fill(value)
        click('[aria-label="Solo Kick"]')
        expect(q("#mixGuide")).to_contain_text("zero")
        click('[data-mask="15"]')
        assert state() == cfg

        # Cancelling an output switch must preserve all pending edits.
        page.once("dialog", lambda dialog: dialog.dismiss())
        click("#choose-target")
        click('#choiceItems [data-value="second"]')
        expect(q("#target")).to_have_value("main")
        expect(q("#apply")).to_be_enabled()
        applied = apply()
        expected = {
            **original,
            "palette": shuffled,
            "brightness": 0.79,
            "speed": 0.31,
            "intensity": 0.64,
            "mirror": True,
            "flip": True,
            "additive": False,
            "gains": [0, 0.61, 1.48, 2.27],
        }
        assert applied == expected, {k: v for k, v in applied.items() if v != expected[k]}
        assert state()["outputs"][1] == cfg["outputs"][1]
        click("#filters button:nth-child(2)")
        click('[data-effect="equalizer2d"]')
        page.uncheck("#sliders input[type=checkbox]")
        assert apply()["peaks"] is False

        # Open every starter and verify the corresponding draft name and colours.
        saved = state()
        effect_names = {e["id"]: e["name"] for e in start["effects"]}
        assert len(start["starters"]) == 10
        for title, starter in start["starters"].items():
            click("[data-tab=saved]")
            q("#starterList button").filter(has_text=title).click()
            expect(q("#name")).to_have_text(effect_names[starter["effect"]])
            if not starter.get("stops"):
                assert swatches() == [v.lower() for v in starter["palette"]]
        assert state() == saved
        page.once("dialog", lambda dialog: dialog.accept())
        choose("target", "second")
        expect(q("#apply")).to_be_disabled()
        expect(q("#name")).to_have_text("Energy")
        expect(q("#shape")).to_contain_text("18 × 10 matrix")
        assert state() == saved

        # A Creator design uses a name-based browser key. Its heart and recent
        # position must move with a rename and not leak to a future namesake.
        def make_design():
            click("#filters button:first-child")
            click("[data-page=creator]")
            page.fill("#crName", "Starter")
            click("#crSave")
            q('[data-effect="custom:Starter"]').wait_for(state="attached")
            click("[data-page=studio]")
            click("#filters button:first-child")

        make_design()
        click('[data-effect="custom:Starter"]')
        click("#fav")
        click("#filters button:last-child")
        expect(q(".card > span")).to_have_text("Starter")
        click("[data-tab=saved]")
        click('[aria-label="Manage Starter"]')
        click('[aria-label="Rename Starter"]')
        page.fill("#renameField", "After")
        click("#acceptChoice")
        expect(q('[aria-label="Load After"]')).to_be_visible()
        expect(q(".card > span")).to_have_text("After")
        page.reload()
        click("#filters button:last-child")
        expect(q(".card > span")).to_have_text("After")
        click("#filters button:first-child")
        choose("order", "recent")
        expect(q(".card > span").first).to_have_text("After")
        click("[data-tab=saved]")
        click('[aria-label="Manage After"]')
        click('[aria-label="Delete After"]')
        click("#acceptChoice")
        expect(q('[aria-label="Load After"]')).to_have_count(0)
        make_design()
        expect(q('[data-effect="custom:Starter"] + .star')).to_have_attribute(
            "aria-pressed", "false"
        )
        page.fill("#search", "")
        click("[data-page=creator]")
        page.fill("#crName", "After")
        click("#crSave")
        q('[data-effect="custom:After"]').wait_for(state="attached")
        click("[data-page=studio]")
        expect(q('[data-effect="custom:After"] + .star')).to_have_attribute(
            "aria-pressed", "false"
        )
        assert state()["outputs"] == saved["outputs"] and not errors, errors
        browser.close()
        print(
            f"7 preview layouts, 3 sorts, search, favourites, {len(names)} palettes, "
            "colour transforms, sliders, flags, muted gain, both output switch paths, "
            "10 starters, isolated apply and Creator favourite rename/deletion passed."
        )


if __name__ == "__main__":
    run()
