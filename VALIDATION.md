# SpinFX 1.4.0 test report

**Release held.** The isolated Keyhole test exceeded its 350 ms timing limit and the direct Bluetooth simulation missed a performance check. No device was updated.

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

## Track changes with other test suites stopped

The receiver played three generated 44.1 kHz FLAC streams. Each trial included silent samples and source pauses of 2.8 and 6.6 seconds. A loopback WLED receiver collected DDP for 180 LEDs, with a 60 fps target and ten seconds of hold. The pass limit was below 350 ms. Energy figures are rounded to the nearest millisecond.

| Trial | Music timing | Received frames | Largest receive gap | Dropped blocks | Check |
|---|---|---:|---:|---:|---|
| Energy 1 | Off | 1,863 | 305 ms | 23 | Pass |
| Energy 2 | Off | 1,870 | 210 ms | 27 | Pass |
| Keyhole 1 | On | 1,479 | 673.6 ms | 213 | Fail |
| Keyhole 2 | On | 1,805 | 173.2 ms | 24 | Pass |
| Keyhole 3 | Off | 1,834 | 211.8 ms | 16 | Pass |

No test in the table reported a disconnect, red frame or decode error. A hold keeps sending black during a short silence. It cannot guarantee on-time delivery during a host stall. The first Keyhole trial measured 661.4 ms between sends and 673.6 ms at the receiver. A timer scheduled every 5 ms on the receiver's event loop also went 672.3 ms between observations. The second trial measured 150.0 ms and 173.2 ms respectively. These results do not establish a single cause.

The independent beat simulation delivered all six scheduled beats with two bar starts, six beats in the next run without bars and no invented beats in the unscheduled case. All eight simulated WLED controllers produced unique moving frames. A separate four-WLED and four-Govee run also passed. Eight RGBW ranges averaged 4.83 ms of CPU time per frame across 600 frames. Six exceeded the 16.67 ms budget. Every one of the 1,800 DDP packets reassembled into the expected pixels.

The first direct Bluetooth simulation in isolation failed its frame-count or frame-diversity assertion. With Studio closed, two separate ToothSpin trials delivered 1,686 and 1,553 frames over approximately 32 seconds. Even though these met the frame-count target, the longest gaps were 862.55 and 1,077.94 ms. In the traced run 2,219 frames were sent and received across the whole session. Garbage collection did not coincide with the longest gap.

A separate five-second hold test intentionally allowed WLED to take back control in the longer pause. This verified the difference between a timeout and a lost connection.

### Same direct Bluetooth fixture on two engine versions

The probe uses the same synthetic Bluetooth feed and packet receiver for both builds, without a radio or a music service. Each row is one run, including the first six seconds with Studio open. The check uses the 32-second period after closing Studio. The clock is an independent five-millisecond wake-up on the same machine.

| Engine | All received | Median dispatch | Worst dispatch | Worst receipt | Largest clock gap | Closed check |
|---|---:|---:|---:|---:|---:|---|
| 1.3.0 | 2,249 | 16.644 ms | 102.831 ms | 122.538 ms | 66.279 ms | Pass |
| 1.4.0 | 2,265 | 16.631 ms | 212.808 ms | 219.333 ms | 99.142 ms | Pass |

With Studio closed, 1.3.0 averaged 59.25 fps with a 76.23 ms maximum receive gap. The same test on 1.4.0 averaged 59.57 fps with a 106.10 ms maximum. The larger figures in the table include the start of playback with the monitor open. During the largest 1.4.0 dispatch interval the probe recorded 148.54 ms of wall time in two analyser calls, 49.03 ms of analyser thread CPU time and no overlapping garbage collection. Other tasks also ran during this interval. These values describe overlap and cannot establish causation.

One run per version cannot establish whether a change improved or regressed timing. Reproduce with `python tests/profile_delivery.py /path/to/extracted-1.3.0` followed by `python tests/profile_delivery.py`. Keep the two runs separate. The probe prints overlapping analysis, rendering, input and timer intervals even on a failed assertion.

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
