# SpinFX 1.4.0 test report

**1.4.0 remains a test build.** All five [hosted playback jobs](https://github.com/Him-696/SpinFX/actions/runs/52817741018) passed for [7a5c927](https://github.com/Him-696/SpinFX/commit/7a5c927c4f59133e2d7a0424bdf99fd8b4dc367e). A separate local test still had a visible pause. No physical controller or speaker took part in these simulations. The [regular app](https://github.com/Him-696/SpinFX) remains on 1.3.0.

## Playback fixes and retest on 30 December 2026

A format update used to discard already decoded audio. A 44.1 to 48 kHz test kept only 6 of 66 blocks and lost a scheduled cue without counting a drop. Now it plays all 66 blocks and the cue. A seek still cancels the requested portion of the queue, and ending playback cancels its remaining audio. The tests cover a partial FLAC block, independent player and visualizer streams, and a change in the types of cues advertised. See [Sendspin §12.4 and §19.3](https://www.sendspin-audio.com/spec/1.0.0-rc3/).

A controller listening to one band could turn a stale spectrum into a new beat. The same 80 ms freshness check now applies to individual bands and custom detectors before any intentional effect delay. The 200 ms delay test still plays the intended beat once.

A temporary full UDP send queue used to pause an output for one second. One injected failure at 60 fps now leaves 33.33 ms between completed frames in the simulated clock test. A fresh frame starts at the first pixel. Repeated failures increase the wait for that controller up to one second. Other outputs continue. This only helps when the operating system reports a failure. A successful UDP send cannot confirm reception.

### Results on separate hosted Linux runners

| Check | Result |
|---|---|
| Automated tests | 277 passed, including format changes, late transients, output pressure, and gap accounting |
| 48 kHz FLAC and visualizer | Three modes, each matching all 105,984 samples. Each ended with 384 samples after 132 full blocks. No late drops or missing scheduled beats. |
| 44.1 kHz FLAC, two sets of three track-change trials | All six passed the unchanged 350 ms limit. Both Energy runs averaged 60 fps. Keyhole received 1,881 frames per run with maximum gaps of 17.3 and 18.0 ms. |
| Keyhole with a separate player process, included above | Maximum receive intervals of 17.16 and 17.25 ms, zero audio drops in both runs |
| Other hold checks | With timing markers disabled, the longest received gap was 17.2 ms. A five-second hold correctly handed back control once during a 6.6-second pause. |
| Simulated Bluetooth and ToothSpin | Three 32-second trials, each 1,920 frames. Largest interval across the trials was 17.18 ms. |
| Other tests | Cadence, CPU, eight outputs, mixed WLED and Govee, and continuous playback passed. Separate local Linux checks covered the desktop ZIP, Diagnostics and feedback forms. |

The [earlier hosted run](https://github.com/Him-696/SpinFX/actions/runs/52815636520) also passed the standard track-change trials. Those trials cannot demonstrate that the transition fixes caused the low gaps. A separate local run at [853e3b4](https://github.com/Him-696/SpinFX/commit/853e3b47d31c6d6b710fc9c20e10f014b0351e57) received all 1,778 frames but recorded 28 expired audio blocks, 257.28 ms between sends and 288.73 ms between receives at worst. One earlier test assumed every block was full. Its replacement checks every delivered sample at the scheduled position, accepts only the calculated final partial block and accounts for expired blocks. The source of long scheduling pauses on some hosts remains open.

### How to isolate a pause at home

1. Play a known section twice on one output. Keep the effect, brightness, source and hold unchanged. Open Diagnostics during playback. Check late blocks, releases and output errors. Gaps cover successful sends from SpinFX. For the last gap of at least 100 ms, compare the wait before drawing, drawing time and UDP handoff time. The first figure includes failed attempts and time spent on other work.
2. If those intervals stay steady but the LEDs freeze, check the controller's own status and connection. Compare 60 and 40 fps in SpinFX. If possible, repeat on Ethernet with the same controller. Ping measures a round trip. It cannot tell when the controller displayed the frame.
3. An intentional silence release or a slow source restart can look like a connection problem. Check stream changes and time since the last block. A scene returning on the controller does not by itself identify the cause.

[Offline WLED timing model](docs/wled161_sensitivity.py) · Run `python docs/wled161_sensitivity.py --repeat`. Based on [WLED 16.1.0 UDP handling](https://github.com/wled/WLED/blob/v16.1.0/wled00/udp.cpp#L529-L541) and [DDP handling](https://github.com/wled/WLED/blob/v16.1.0/wled00/e131.cpp#L78-L93). Twenty simulated minutes per case used 180 RGBW pixels, a 16 ms display interval and ±2 ms arrival jitter. The model combined no frames from jitter alone. When one in four controller service opportunities was randomly skipped, it combined 50–60 frames per minute at 62 fps, 0–1 at 60 fps and none at 40 fps. A 120 ms delivery stall still produced 131–143 ms display gaps at all three rates. These are assumed loads in a simple model of display scheduling, not a measurement of WLED, Wi-Fi or the LEDs.

## Previous test environment

Three of six track-change trials on the revised code failed the timing checks. The longest pause at the receiver was 1.361 seconds. All six stayed connected and reported zero red frames. The [regular app](https://github.com/Him-696/SpinFX) remains on 1.3.0. These tests used no live installations.

### Earlier run on 30 December 2026

[Code under test](https://github.com/Him-696/SpinFX/commit/848caeeb37256e1d78c122c4dada5ed38e5a8116) · [Test installation](README.md#install-on-home-assistant-os) · [Companion requirements](https://github.com/Him-696/SpinFX-Companion#start-with-the-app)

Previously a kick could arrive late at the last controller and look like a new hit. SpinFX now checks the age of a detected attack from the time the samples reached the analyser. A test with four output times accepts a beat at 25 and 79 ms and drops it at 81 and 500 ms. The analyser skips the extra peak search for all-band effects, shares the result when several outputs select bands and avoids carrying FFT data in lighting delay buffers.

### Track changes

Each test played three synthetic 44.1 kHz FLAC streams over Sendspin with silent samples and pauses of 2.8 and 6.6 seconds. Output targeted 60 fps with a 10-second hold. The tests ran one at a time before the browser and effect sweeps. The same limit of less than 350 ms between received packets applied throughout. Keyhole also checks dispatch intervals.

| Trial | Music timing | Frames received | Longest receive gap | Dropped audio blocks | Result |
|---|---|---:|---:|---:|---|
| Keyhole, separate player process | On | 1,796 | 193.84 ms | 42 | Pass |
| Keyhole 1 | On | 1,830 | 176.3 ms | 14 | Pass |
| Energy 1 | Off | 1,894 | 176 ms | 10 | Pass |
| Keyhole 2 | On | 1,633 | 464.1 ms | 110 | Fail |
| Energy 2 | Off | 1,432 | 1,276.56 ms | 220 | Fail |
| Keyhole without timing markers | Off | 1,428 | 1,361 ms | 258 | Fail |

The separate player test ran the SpinFX receiver and lighting engine in their own process. A simulated music source and a packet receiver ran in another. A third process sampled the clock every 5 ms. All 1,796 frames arrived. The longest interval between sends was 189.87 ms. The 42 expired blocks were dropped before rendering. The sender released the controller 10.54 seconds after the final stop. This single trial cannot establish reliable playback.

In the second Keyhole trial, the sender paused for 464.3 ms. The largest interval recorded by the independent clock during the receive gap was 45.1 ms. The receiver's own event loop went 246.9 ms between checks. With timing markers off, a send gap reached 881.3 ms. These observations show delays before packets reached the network, even with a local destination. The cause of the intermittent stalls remains open.

No trial with the ten-second hold recorded an early release, a red frame, a disconnect or a decoding error. A separate five-second hold test correctly released once during the longer pause. A real WLED controller can still resume its own scene if packets stop arriving long enough.

### Bluetooth and frame delivery

The simulated direct Bluetooth input passed its frame-count and diversity checks with 1,788 frames and 1,485 distinct images. The 95th percentile interval was 20.95 ms, but the longest was **603.86 ms**. The test can pass with a visible pause.

With the ToothSpin fixture and Studio closed, one trial averaged 59.63 fps and reached 142.69 ms between frames. A second, traced trial averaged 55.87 fps and reached 666.98 ms. Its worst dispatch gap was 662.68 ms. No recorded garbage collection longer than 2 ms overlapped that gap.

### Engine and controls

All 260 automated Python tests passed. All 19,200 comparison frames across 100 effects matched the 1.3.0 reference, as did ten starter looks. The eight-controller test passed with different effects, four ranges on one controller, independent band routing, a reversed bass range and a dark gap. A separate test combined four WLED and four Govee outputs.

All 24 Chromium scripts passed. Two controllers and two to eight strips were tested across ten viewport widths. Tests covered preset recall after restart, Creator, the Advanced reset, 72 role maps, all 52 palettes and five feedback forms at 16 sizes. The provider guide passed separate checks at 344, 794 and 1,440 pixels without contacting a provider. The extracted desktop source passed the Linux checks with the dependencies preinstalled. Windows and macOS remain untested.

Both sparse and dense audio passed all 200 effect and layout checks. The control tests covered 571 fields, 2,564 settings and layout combinations, 1,400 colour and geometry cases and 12,000 band cases. The role tests covered 576 band comparisons and 864 pairs.

For eight 120-pixel RGBW ranges, mean rendering CPU time was 3.32 ms per frame. One of 600 frames needed more than the 16.67 ms budget. The test reassembled all 1,800 packets in memory and compared the pixels byte for byte. This measures the work inside a frame. The playback tests above also include the wait between frames.

### Earlier trial during optimisation

Before correcting the age of a queued hit, two Keyhole trials reached 913.9 and 1,270.5 ms. With markers off the maximum was 795.5 ms. Both Energy trials and the short-hold check failed. The direct Bluetooth check passed with an 842.48 ms maximum gap, while a traced ToothSpin run missed its frame-count target with 1,381 frames. The varying results make a single before-and-after comparison unreliable.

## Earlier 1.4.0 test history

The following results describe the previous candidate, before this retest. The first Keyhole run and a direct Bluetooth performance check failed.

### What changed in the timing path

SpinFX now schedules the next Sendspin block against its playback deadline. Appending a later block leaves the current timer in place. Seeking, clearing a queue or receiving an earlier block wakes the scheduler. Older blocks are dropped when the next block is already due. The separate late and queue counters show why a block was skipped.

The analyser reuses FFT band boundaries and avoids running a transform on an empty signal. After an interruption the renderer advances the audio delay by the elapsed wall time, limits the animation step and discards old attacks. A deterministic 351.6 ms stall test checks recovery at 44.1 and 48 kHz and three offset settings. That test still records the stall.

### Scope

All sources used generated samples, metadata, simulated instruments or local service fixtures. DDP and Govee receivers listened on the loopback interface. Host timing includes time spent waiting to run. These tests exercise the app and local delivery. Physical LED refresh, local radio congestion, music service response, real Bluetooth hardware and speaker synchronisation need checks on the target setup.

### Controls, effects and compatibility

- All 24 automated Chromium scripts passed. Split-strip editing covered ten widths, two controllers, reversing, muting, overlapping ranges and saved settings. Feedback tests covered 16 sizes across all six pages and verified no automatic external requests.
- 253 Python tests covered settings, compatibility with the previous local client, simultaneous edits, playback, Creator, routing, effects, output limits and diagnostics. An unchanged 1.3.0 project loaded without rewriting the file.
- All 100 looks matched 1.3.0 over 19,200 fixed input frames. The ten starter looks matched as well. Sparse and dense signals passed all 200 effect and geometry checks.
- The control sweep exercised 571 fields, 2,564 combinations of settings and layouts and 1,400 colour and geometry cases. The band tests exercised 12,000 cases. Role routing covered 576 band comparisons and 864 pairs.
- Eight different WLED effects ran together. One of those outputs combined four ranges. Tests verified a reversed bass range, a dark gap, independent bands, stored settings, the DDP sequence and release after silence. Separate tests exercised all 86 strip effects on one-pixel ranges, and eight 120-pixel ranges in a 960-pixel RGBW frame.
- The desktop source ZIP was extracted on Linux x86-64 with dependencies preinstalled. Six browser views, Creator, audio settings, saved profiles, local PCM to DDP, double startup and shutdown passed. Native Windows and macOS execution remains unverified.
- Home Assistant Core 2026.11.0 and 2026.12.4 each passed 15 companion tests and the integration lifecycle exercise. The latter version also controlled a temporary real SpinFX server. Its Marketplace loader extracted all 15 expected integration files. Local validation passed 25 Hassfest and six HACS checks. GitHub-hosted validation and catalogue review are separate processes.

### Track changes with other test suites stopped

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

### Concurrent load

A deliberate stress run combined the lighting simulations with other CPU-heavy processes, including an automated browser and catalogue tests. The 32-second closed-Studio trace received 1,161 frames against a minimum above 1,440. Its longest gap was 1,195.16 ms. A separate unscheduled input case delivered 89 audio blocks against a minimum of 100. Both failed. The three-output run also showed a 5 ms host clock probe stretching to 185.23 ms.

The Energy and Keyhole transition checks both exceeded the 350 ms limit during the concurrent run. Keyhole measured 1,342.6 ms at the receiver, 1,298.8 ms between dispatches and a 1,351.2 ms interval on the independent 5 ms event-loop probe. It reported 273 expired blocks, zero queue overflows, no red frames and no disconnects. The concurrent measurements show a timing problem under load. They cannot isolate the entire cause to one component.

## How to check your installation

1. In **Diagnostics** note the current counters. Run a familiar track for at least 75 seconds. Test an actual song change and a full stop. Check that the strip remains under SpinFX control between songs and gives control back to WLED after the configured hold.
2. If **Late blocks** and **Gaps ≥ 100 ms** rise together, stop other heavy work temporarily. Close extra previews, reduce preview rate and try one output. Compare the counters over the same length of playback. Try fewer ranges or reduce the sender target to 40 or 30 fps if the host struggles at 60.
3. If sender gaps stay short and **Controller latency** warns for several windows, check WLED signal and channel congestion. Test Ethernet if available. Avoid changing timing offsets until frame delivery is consistent.
4. If WLED resumes its own scene between tracks, check **Releases** and **Release after silence**. A ten-second hold covers the pauses in these simulations and also delays release after a genuine stop. A longer hold cannot repair missing packets or speed up Music Assistant.
5. Use **Feedback → Report a bug** to copy a short timing summary. Check it for private details before posting. Full diagnostic reports can include addresses and names.

## Why the clocks matter

- The [Sendspin protocol](https://www.sendspin-audio.com/spec/) recommends discarding late audio. A rising **Late blocks** count can indicate missed playback deadlines even when a connection remains healthy.
- The [WLED realtime settings](https://kno.wled.ge/features/settings/) describe the controller timeout. SpinFX's **Release after silence** determines how long it sends frames during quiet audio. The timeout on WLED determines how long the controller waits **after frames stop arriving**.
- The [Python timing reference](https://docs.python.org/3/library/time.html) explains the difference between elapsed time and CPU time. An effect can draw quickly once the thread starts working and still appear late at the strip.

## Repeat the simulations

Use an isolated disposable checkout on Linux with Python 3.12, the packages in `spinfx/requirements.txt`, PyYAML, Playwright and Chromium. Set `SPINFX_CHROME` to the Chromium executable. Extract the [previous release](https://github.com/Him-696/SpinFX/releases/tag/v1.3.0-beta.1) for the comparison. The scripts use loopback ports, including 4048, 4003 and 4972. Keep other senders and listeners off those ports while testing.

```sh
python tests/verify_release.py --previous /path/to/extracted-1.3.0
```

Run on an otherwise idle computer. The script records each exit code and duration, keeps the raw logs together and exits with a failure if a check fails. Review the timing numbers separately. Passing the 350 ms ceiling rules out a large gap in that trial. Even smaller gaps can be visible at 60 fps.
