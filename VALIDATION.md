# SpinFX 1.5.0-beta.2 · Validation

The following checks ran locally during development of the community beta. They cover the lighting engine and interface before publication. Check the [repository workflows](https://github.com/Him-696/SpinFX/actions) separately for the status of a particular commit.

## Checks and limits

- The isolated Python suite passed all 346 tests. It covered the nine inputs, preset migration, gain limits, signal isolation, timing, layer triggers, output routing and other existing controls.
- For both Studio and Creator, the engine tests fed each individual input to all 511 non-empty selections. The Creator tests also checked separate zones, mute, shared gains, strict timing, repeated markers and delays.
- Comparing 3,500 pairs of rendered sequences across all 100 built-in effects showed a visible pixel change for each new input. Nine comparisons showed a faint contribution from an original band when all nine inputs were on. Pixel differences measure a response. Perceived clarity depends on the music, settings and lights.
- All 15,396 rendered frames matched beta.1 in a separate comparison using identical deterministic inputs. This covered 15 original band selections per effect plus 11 Creator templates.
- Chromium checks covered all 511 Studio selections, independent outputs and strip routing, layer editing, save and recall, mute and solo, keyboard navigation, responsive layouts and all 18 connection guides. Tests used a temporary project with outputs stopped.
- In a local Sendspin FLAC test, a full stream delivered six beats, two bar starts, six transients, 16-bin spectra and loudness. Further trials omitted bar markers and then both beat and bar markers. Across the three trials all 12 scheduled beat windows were observed. The receiver reported 19 late audio blocks out of 399. This is a measurement from one test host. It cannot establish speaker sync, wireless delivery or the frame rate at a controller.
- Physical strips, speakers and Hue hardware were outside these software checks. Keep the original app and data backup for rollback.

## Home Assistant release checks

The [published tag check](https://github.com/Him-696/SpinFX/actions/runs/52896433835) verified matching app trees on both branches. On Home Assistant 2026.11.0 and 2026.12.4, the simulated update appeared for 1.3.0, 1.4.0 and 1.5.0-beta.1. Each version showed the expected notes, generated one optional notification and cleared it on update. Whether a specific household sees the update depends on its installation method and refresh cycle.

The five [hosted playback jobs](https://github.com/Him-696/SpinFX/actions/runs/52896033756) passed. The hosted FLAC test reported zero late blocks across three trials. The different outcome in the local test above is a reason to check timings on your own equipment.

The additional 1.3.0 comparison checked 19,200 frames from 100 effects across three configurations and verified all ten starter looks after applying the new default settings. Use the current branch’s `tests/check_existing.py` for this comparison. The original tagged test compared the older preset format directly, so it could fail despite matching frames.

## Reproduce the input checks

Install the app dependencies in an isolated Python environment. For browser tests, install Playwright and Chromium. Run the following from the repository root. Set `SPINFX_CHROME` to your Chromium executable if needed.

```sh
export PYTHONPATH="$PWD/spinfx:$PWD/tests" OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m unittest discover -s tests
python tests/mix_audit.py
python tests/sound_mix_ui.py
python tests/creator_ui.py
python tests/mix_routes_ui.py
python tests/connections_ui.py
python tests/timing_loopback.py
```

## What to check on your equipment

1. After backing up and updating, compare the output list, saved presets, brightness, ranges and Sendspin group with your previous setup.
2. Play a familiar track. Compare **Live → Music signals** with what you hear. Check the source label on each meter. The estimated downbeat can fall on the wrong beat.
3. Start one direct WLED output at low brightness. Test a normal transition, a manual skip and a pause longer than your configured silence delay. Watch for unexpected scene changes. Compare **Diagnostics → Stream changes** with the timing on the strip.
4. For the optional bridge, check a compatible WLED native audio effect separately. A packet counter confirms sends only. End the bridge and release the reservation before returning to direct output.
5. End any Live show and confirm that the saved look returns. Stop the output when finished.

[Report a problem](https://github.com/Him-696/SpinFX/issues/new?template=01-bug.yml) with the exact version, audio source, controller model and reproduction steps. Remove network details, credentials and pairing information from screenshots. See the [app guide](spinfx/DOCS.md) for recovery steps.
