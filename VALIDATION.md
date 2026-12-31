# SpinFX 1.5.0-beta.1 · Validation

The following checks ran locally during development of the community beta. They cover the lighting engine and interface before publication. Check the [repository workflows](https://github.com/Him-696/SpinFX/actions) separately for the status of a particular commit.

## Checks and limits

- All 333 Python tests passed in the final isolated run. One earlier timing test timed out under concurrent load. Direct rechecks and two subsequent full runs passed. The final suite includes buffered-audio reset and longer delay tests.
- Chromium covered eight tabs at thirteen viewport widths, Creator sound sources and timing fallback, ten Advanced groups, preset retention, overlays and reset, WLED reservation, pixel maps, the Live controls, connection guides and feedback. 
- A Sendspin SDK server and receiver exchanged FLAC and visualizer frames over loopback. Both full-signal trials observed six beats, two bar starts, six transients, 16-bin spectrum and loudness. Partial trials omitted bar markers, then omitted both beat and bar. Across the two three-case runs all 24 scheduled beat windows were observed. The test host discarded 14 of 798 analysis blocks after their deadlines. This measures local scheduling, not speaker latency or wireless delivery.
- Native WLED bridge tests cover packet bytes and routing with simulated senders. These simulations used no physical WLED, Hue Bridge, speaker or CLI input device. A real music and track change test is still needed. No guaranteed sync, arrival rate or native Hue support is claimed.

- Isolated upgrade tests from 1.3.0 and 1.4.0 preserved the saved audio and analysis settings, three test outputs, twelve presets and all existing effect IDs. Mapping and reverse-strip tests passed. Older readers rejected projects saved with the new defaults. Keep the original data backup for rollback.

## What to check on your equipment

1. After backing up and updating, compare the output list, saved presets, brightness, ranges and Sendspin group with your previous setup.
2. Play a familiar track. Compare **Live → Music signals** with what you hear. Check the source label on each meter. The estimated downbeat can fall on the wrong beat.
3. Start one direct WLED output at low brightness. Test a normal transition, a manual skip and a pause longer than your configured silence delay. Watch for unexpected scene changes. Compare **Diagnostics → Stream changes** with the timing on the strip.
4. For the optional bridge, check a compatible WLED native audio effect separately. A packet counter confirms sends only. End the bridge and release the reservation before returning to direct output.
5. End any Live show and confirm that the saved look returns. Stop the output when finished.

[Report a problem](https://github.com/Him-696/SpinFX/issues/new?template=01-bug.yml) with the exact version, audio source, controller model and reproduction steps. Remove network details, credentials and pairing information from screenshots. See the [app guide](spinfx/DOCS.md) for recovery steps.
