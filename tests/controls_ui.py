"""Exercise generated controls in the production UI using a temporary Studio.

Use DOM events for the exhaustive sweep. Separate touch and keyboard tests cover
the visible picker, navigation and persistence. No controllers or live inputs.
"""

import json
import os

from playwright.sync_api import sync_playwright
from isolated_studio import isolated_studio

# Check all public form fields for the selected panel, change each one to a
# legal alternative, and verify that its own Reset button restores the value.
EXERCISE = r"""(selector) => {
    const boxes = [...document.querySelectorAll(selector + ' .parameter')];
    return boxes.map(box => {
        const el = box.querySelector('select, input:not([type=number])');
        const reset = box.querySelector('button.tiny');
        const name = el.getAttribute('aria-label');
        const value = () => el.type === 'checkbox' ? el.checked : el.value;
        const initial = value();
        const assert = (ok, why) => { if (!ok) throw new Error(name + ' / ' + why); };
        assert(box.getClientRects().length && !box.hidden, 'control is hidden');
        assert(reset.disabled, 'not at default');
        if (el.type === 'checkbox') el.click();
        else if (el.type === 'color') {
            el.value = initial === '#010203' ? '#789abc' : '#010203';
            el.dispatchEvent(new Event('input'));
        } else if (el.tagName === 'SELECT') {
            const next = [...el.options].find(o => !o.disabled && o.value !== initial);
            assert(next, 'no alternative');
            el.value = next.value;
            el.dispatchEvent(new Event('change'));
        } else {
            assert(el.type === 'range', 'unknown kind');
            const step = Number(el.step);
            const target = Number(initial) + (Number(initial)+step <= +el.max ? step : -step);
            el.value = target.toFixed(5);
            el.dispatchEvent(new Event('input'));
            const num = box.querySelector('input[type=number]');
            assert(num.valueAsNumber === el.valueAsNumber, 'range mismatch');
        }
        assert(value() !== initial && !reset.disabled, 'no response');
        reset.click();
        assert(value() === initial && reset.disabled, 'could not restore');
        return name;
    });
}"""


def labels(spec):
    return sorted(f"{s['group']} · {s['label']}" for s in spec)


def check():
    with isolated_studio() as (url, root), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("SPINFX_CHROME"))
        page = browser.new_page(viewport=dict(width=794, height=1420))
        page.set_default_timeout(7000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        page.wait_for_selector(".card")
        meta = page.request.get(url + "api/state").json()
        tuning = meta["tuning"]
        project = (root / "studio.json").read_bytes()
        assert not any(o["enabled"] or o["host"] for o in meta["config"]["outputs"])
        shared = []
        fields = sum(
            (tuning[group] for group in ("sound", "finish", "motion", "style", "focus")),
            [],
        )
        # Layers and dynamic palettes have a dedicated editor in Studio.
        owned = [s for s in tuning["focus"] if s["group"] != "Lit sections"]
        owned += [s for s in tuning["motion"] if s["group"] == "Live colour"]
        assert len(owned) == 24, owned
        fields = [s for s in fields if s not in owned]
        effect_fields = 0
        effects = sorted(meta["effects"], key=lambda e: e["layout"])
        prior = None
        for effect in effects:
            # Switching through Studio resets the active group to the current
            # effect where one exists. Otherwise Lit sections appears first.
            page.evaluate("document.querySelector('[data-page=studio]').click()")
            layout = effect["layout"]
            if prior != layout:
                caption = "Matrix" if layout == "matrix" else "LED strip"
                page.locator("#filters").get_by_text(caption, exact=True).click()
                prior = layout
            page.locator(f'.card[data-effect="{effect["id"]}"]').evaluate("el=>el.click()")
            page.evaluate("document.querySelector('[data-page=advanced]').click()")
            assert page.text_content("#tuneName") == effect["name"], effect["id"]
            spec = [
                s for s in tuning["details"].get(effect["id"], [])
                if s["key"] != "order" or not effect.get("roles")
            ]
            sections = page.locator("#sectionPicker option").all_text_contents()
            assert len(sections) == 9 + bool(spec), (effect["id"], sections)
            if spec:
                names = page.evaluate(EXERCISE, "#pages")
                assert sorted(names) == labels(spec), (effect["id"], names)
                effect_fields += len(names)
            if not shared:
                for section in sections[int(bool(spec)):]:
                    page.locator("#sectionPicker").evaluate(
                        "(e, choice) => {e.value=choice;e.dispatchEvent(new Event('change'))}",
                        section,
                    )
                    shared.extend(page.evaluate(EXERCISE, "#pages"))
                assert sorted(shared) == labels(fields), shared
        for key, tab, container in [
            ("analysis", "audio", "#analyserSettings"),
            ("device", "lights", "#deviceSettings"),
        ]:
            page.click(f'[data-page="{tab}"]')
            page.click(f"#{tab} .tuningSheet > summary")
            names = page.evaluate(EXERCISE, container)
            assert sorted(names) == labels(tuning[key]), names
        assert not errors, errors
        assert (root / "studio.json").read_bytes() == project
        assert page.request.get(url + "api/state").json()["config"] == json.loads(project)
        browser.close()
        print(
            f"Changed and reset {effect_fields} effect fields across {len(effects)} effects, "
            f"{len(shared)} shared fields, {len(tuning['analysis'])} analysis fields and "
            f"{len(tuning['device'])} device fields. No project changes."
        )


if __name__ == "__main__":
    check()
