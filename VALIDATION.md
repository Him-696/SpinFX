# SpinFX 1.4.0 test report

**Release held.** The first isolated Keyhole test recorded a 673.6 ms gap against the 350 ms limit. The event loop also went 672.3 ms between samples of a 5 ms timer. The app stayed synchronised, with no red frames or early releases. A direct Bluetooth simulation also missed its minimum frame count. Further results will follow here.

## What changed in the timing path

SpinFX now schedules the next Sendspin block against its playback deadline. Appending a later block leaves the current timer in place. Seeking, clearing a queue or receiving an earlier block wakes the scheduler. Older blocks are dropped when the next block is already due. The separate late and queue counters show why a block was skipped.

The analyser reuses FFT band boundaries and avoids running a transform on an empty signal. After an interruption the renderer advances the audio delay by the elapsed wall time, limits the animation step and discards old attacks. A deterministic 351.6 ms stall test checks recovery at 44.1 and 48 kHz and three offset settings. That test still records the stall.

## Scope

All sources used generated samples, metadata, simulated instruments or local service fixtures. DDP and Govee receivers listened on the loopback interface. Host timing includes time spent waiting to run. These tests exercise the app and local delivery. Physical LED refresh, local radio congestion, music service response, real Bluetooth hardware and speaker synchronisation need checks on the target setup.

## Controls, effects and compatibility

- All 24 automated Chromium scripts passed. Split-strip editing covered ten widths, two controllers, reversing, muting, overlapping ranges and saved settings. Feedback tests covered 16 sizes across all six pages and verified no automatic external requests.
- 253 Python tests covered settings, compatibility with the previous local client, simultaneous edits, playback, Creator, routing, effects, output limits and diagnostics. An unchanged 1.3.0 project loaded without rewriting the file.
- All 100 looks matched 1.3.0 over 19,200 fixed input frames. The ten starter looks matched as well. Sparse and dense signals passed all 200 effect and geometry checks.
- The control sweep exercised 571 fields, 2,564 combinations of settings and layouts and 1,400 colour and geometry cases. The band tests exercised 12,000 cases. Role routing covered 576 band comparisons and 864 pairs.
- Eight different WLED effects ran together. One of those outputs combined four ranges. Tests verified a reversed bass range, a dark gap, independent bands, stored settings, the DDP sequence and release after silence. Separate tests exercised all 86 strip effects on one-pixel ranges, and eight 120-pixel ranges in a 960-pixel RGBW frame.
- The desktop source ZIP was extracted on Linux x86-64 with dependencies preinstalled. Six browser views, Creator, audio settings, saved profiles, local PCM to DDP, double startup and shutdown passed. Native Windows and macOS execution remains unverified.
- Home Assistant Core 2026.11.0 and 2026.12.4 each passed 15 companion tests and the integration lifecycle exercise. The latter version also controlled a temporary real SpinFX server. Its Marketplace loader extracted all 15 expected integration files. Local validation passed 25 Hassfest and six HACS checks. GitHub-hosted validation and catalogue review are separate processes.

## Concurrent load

A deliberate stress run combined the lighting simulations with other CPU-heavy processes, including an automated browser and catalogue tests. The 32-second closed-Studio trace received 1,161 frames against a minimum above 1,440. Its longest gap was 1,195.16 ms. A separate unscheduled input case delivered 89 audio blocks against a minimum of 100. Both failed. The three-output run also showed a 5 ms host clock probe stretching to 185.23 ms.

The Energy and Keyhole transition checks both exceeded the 350 ms limit during the concurrent run. Keyhole measured 1,342.6 ms at the receiver, 1,298.8 ms between dispatches and a 1,351.2 ms interval on the independent 5 ms event-loop probe. It reported 273 expired blocks, zero queue overflows, no red frames and no disconnects. The concurrent measurements show a timing problem under load. They cannot isolate the entire cause to one component.

## How to check your installation

1. In **Diagnostics** note the current counters. Run a familiar track for at least 75 seconds. Test an actual song change and a full stop. Check that the strip remains under SpinFX control between songs and gives control back to WLED after the configured hold.
2. If **Late blocks** and **Gaps ≥ 100 ms** rise together, stop other heavy work temporarily. Close extra previews, reduce preview rate and try one output. Compare the counters over the same length of playback. Try fewer ranges or reduce the sender target to 40 or 30 fps if the host struggles at 60.
3. If sender gaps stay short and **Controller latency** warns for several windows, check WLED signal and channel congestion. Test Ethernet if available. Avoid changing timing offsets until frame delivery is consistent.
4. If WLED resumes its own scene between tracks, check **Releases** and **Release after silence**. A ten-second hold covers the pauses in these simulations and also delays release after a genuine stop. A longer hold cannot repair missing packets or speed up Music Assistant.
5. Use **Feedback → Report a bug** to copy a short timing summary. Check it for private details before posting. Full diagnostic reports can include addresses and names.

## Repeat the simulations

Use an isolated disposable checkout on Linux with Python 3.12, the packages in `spinfx/requirements.txt`, PyYAML, Playwright and Chromium. Set `SPINFX_CHROME` to the Chromium executable. Extract the [previous release](https://github.com/Him-696/SpinFX/releases/tag/v1.3.0-beta.1) for the comparison. The scripts use loopback ports, including 4048, 4003 and 4972. Keep other senders and listeners off those ports while testing.

```sh
python tests/verify_release.py --previous /path/to/extracted-1.3.0
```

Run on an otherwise idle computer. The script records each exit code and duration, keeps the raw logs together and exits with a failure if a check fails. Review the timing numbers separately. Passing the 350 ms ceiling rules out a large gap in that trial. Even smaller gaps can be visible at 60 fps.
