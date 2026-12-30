"""Local Studio with simulated latency windows. No physical devices or external calls."""

import asyncio, sys, os, tempfile
from pathlib import Path
from copy import deepcopy
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from app import SpinFX, application
from latency import Evidence


async def check(folder):
    app = SpinFX(Path(folder))
    app.cfg["audio"]["sendspin"] = False
    app.audio = app.receiver(app.cfg)
    o = app.cfg["outputs"][0]
    o.update(
        host="127.0.0.7",
        enabled=True,
        pixels=180,
        name="North strip",
        mode="rgbw",
        effect="energy",
    )
    app.cfg["outputs"].append(
        dict(deepcopy(o), id="aux", name="Rear strip", host="127.0.0.8")
    )
    windows = {}

    def simulate(room, now):
        return (
            windows.get(room.o["id"], {"state": "idle"})
            if room.o["device"]["watch_latency"]
            else {"state": "off"}
        )

    app.latency.status = simulate
    await app.start()
    try:
        async with TestServer(
            application(app), host="127.0.0.1"
        ) as host, async_playwright() as pw:
            url = str(host.make_url("/"))
            b = await pw.chromium.launch(
                executable_path=os.environ.get("SPINFX_CHROME")
            )
            page = await b.new_page(viewport={"width": 1260, "height": 920})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.set_default_timeout(7000)
            await page.add_init_script(
                "Object.defineProperty(navigator, 'clipboard', {value:{writeText:async function(x){window.copied=x}}})"
            )
            await page.goto(url)
            e = Evidence()

            async def feed(values):
                for v in values:
                    e.record(1.6 + (e.last or 0), v)
                windows["main"] = e.snapshot(e.last)

            await page.locator(".card").first.wait_for()
            await feed([11] * 19 + [640])
            health = app.engine.rooms["main"].health
            import numpy as np
            frame = np.zeros((180, 4), dtype=np.uint8)
            health.sent(1., frame, False)
            health.sent(1.12, frame, False, 1.05, 1.115)
            await page.locator("[data-page=signal]").click()
            await expect(page.locator("#send")).to_contain_text("Before drawing")
            await expect(page.locator("#send")).to_contain_text("65 ms")
            panel = page.locator("#linkPanel")
            await expect(panel).to_have_attribute("data-state", "normal")
            await expect(page.locator("#linkAlert")).to_be_hidden()
            await feed([84] * 20)
            await expect(panel).to_have_attribute("data-state", "confirming")
            await page.locator("[data-page=studio]").click()
            await expect(page.locator("#linkAlert")).to_be_hidden()
            await feed([58, 118, 84, 67, 14] * 4)
            await expect(page.locator("#linkAlert")).to_be_visible()
            await expect(page.locator("#linkMessage")).to_contain_text("North strip")
            await page.locator("#linkFix").click()
            await expect(panel).to_have_attribute("data-state", "warning")
            await expect(page.locator("#linkGuide ol")).to_be_visible()
            await expect(page.locator("#linkSlow")).to_have_text("4 / 20")
            await expect(page.locator("#linkAlert")).to_be_hidden()
            await page.locator("#report").click()
            await page.wait_for_function(
                "window.copied && JSON.parse(window.copied).controller_latency.state==='warning'"
            )
            summary = await page.evaluate("JSON.parse(window.copied).output")
            assert summary["Before drawing"] == "50 ms"
            assert summary["Handing off to UDP"] == "5 ms"
            for w in (344, 360, 412, 768, 1024, 1440):
                await page.set_viewport_size({"width": w, "height": 930})
                assert await page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                ), w
                if os.getenv("SPINFX_SHOTS") and w in (360, 1024):
                    await panel.screenshot(
                        path=os.path.join(
                            os.environ["SPINFX_SHOTS"], "sample-" + str(w) + ".png"
                        )
                    )
            await feed([5] * 20)
            await expect(panel).to_have_attribute("data-state", "normal")
            await feed([None] * 3)
            await expect(panel).to_have_attribute("data-state", "unknown")
            windows["aux"] = dict(windows["main"], state="warning")
            await page.locator("#linkFix").click()
            await expect(page.locator("#target")).to_have_value("aux")
            await expect(panel).to_have_attribute("data-state", "warning")
            windows.clear()
            await expect(panel).to_have_attribute("data-state", "idle")
            await page.locator("[data-page=lights]").click()
            await page.locator("#lights .tuningSheet summary").click()
            await page.get_by_label(
                "Playback · Check controller latency", exact=True
            ).uncheck()
            await page.locator("#fps").fill("40")
            await page.locator("#saveOutput").click()
            await page.get_by_text(
                "Output saved · still running", exact=True
            ).wait_for()
            await page.locator("[data-page=signal]").click()
            await expect(panel).to_have_attribute("data-state", "off")
            assert (
                app.cfg["outputs"][1]["fps"] == 40 and app.cfg["outputs"][1]["enabled"]
            )
            assert app.cfg["outputs"][0]["device"]["watch_latency"]
            assert not app.cfg["outputs"][1]["device"]["watch_latency"]
            assert [c["sent_frames"] for c in app.engine.status()] == [2, 0]
            assert not errors, errors
            await b.close()
            print(
                "Passed warning, recovery, uncertain replies, guide, clipboard, six widths, multiple outputs and safe live controls."
            )
    finally:
        await app.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(check(folder))
