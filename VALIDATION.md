# SpinFX 1.5.0-beta.3 · Validation

The following checks ran locally during development of the community beta. They cover the lighting engine and interface before publication. Check the [repository workflows](https://github.com/Him-696/SpinFX/actions) separately for the status of a particular commit.

## Checks and limits

- Compared with 1.3.0, all 19,200 legacy frames matched across 100 effects, three profiles and two geometries. The ten starter looks also matched after migration.

- All 352 Python tests passed on a full rerun. All 33 browser scripts passed across runs and retries in Chromium. Two older checks needed updated expectations for the nine Creator inputs and the WLED guidance. The isolated mixer test now loads the shared slider code.
- The slider tests read the rendered pixels on both sides of the thumb at 360, 704 and 1360 CSS pixels. They also checked keyboard changes, touch input, zero blend, a paused preview and live activity bars. The wider layout checks covered 20 viewport widths.
- Switching between Kingfisher and Spectrum changed pixels in all 100 built-in effects, both with Dynamic palettes off and with Spectrum at 76%. Some differences can be subtle. Colours can change again in fixed-colour layers, finishing controls and hardware.
- In eight simulations, each of Glitter, Bass chase and Islands changed the rendered result. Each run produced 16 chases. The tests used eight seconds of synthetic pulses with Energy and Escapement, four or nine inputs, and 22 or 60 frames per second.
- A draft with Kingfisher, three overlays and a glide of 1,810 ms survived Apply look and a restart. Turning off Dynamic palettes kept all three layers and their blend values.
- Studio and an in-memory DDP capture matched for 936 frames across RGB and RGBW tests. The simulation uses the same clock for both paths. Under concurrent test load, the host clock had introduced artificial gaps and one audio queue test timed out. The queue test passed on rerun. These comparisons check pixel data and cannot establish real-time delivery.
- The first-cue tests checked 0, 100 and 500 ms of response delay. Long-strip tests checked isolated bright pixels in the Studio and transmitted-frame previews. The tests did not measure physical strips, speakers, wireless delivery or end-to-end sync.

## Reproduce the checks

Install the app dependencies in an isolated Python environment. For browser tests, install Pillow, Playwright and Chromium. Run the following from the repository root. Set `SPINFX_CHROME` to your Chromium executable if needed. Run timing checks separately from browser tests to reduce scheduling noise.

```sh
export PYTHONPATH="$PWD/spinfx:$PWD/tests" OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m unittest discover -s tests
python tests/look_audit.py
python tests/slider_tracks_ui.py
python tests/look_roundtrip_ui.py
python tests/palette_preview_ui.py
python tests/studio_touch_ui.py
```

## What to check on your equipment

1. After backing up and updating, compare the output list, saved presets, brightness, ranges and Sendspin group with your previous setup.
2. Choose **Studio → Look → Dynamic palettes → Off** and enable **Bass chase → Beat**. Play a familiar track. Compare **Live → Music signals** with what you hear. Check the source label on each meter. The estimated downbeat can fall on the wrong beat.
3. Start one direct WLED output at low brightness. Test a normal transition, a manual skip and a pause longer than your configured silence delay. Watch for unexpected scene changes. Compare **Diagnostics → Stream changes** with the timing on the strip.
4. For the optional bridge, check a compatible WLED native audio effect separately. A packet counter confirms sends only. End the bridge and release the reservation before returning to direct output.
5. End any Live show and confirm that the saved look returns. Stop the output when finished.

[Report a problem](https://github.com/Him-696/SpinFX/issues/new?template=01-bug.yml) with the exact version, audio source, controller model and reproduction steps. Remove network details, credentials and pairing information from screenshots. See the [app guide](spinfx/DOCS.md) for recovery steps.
