# SpinFX 1.5.0-beta.5 · Validation

The lighting engine and interface were tested during development with temporary projects, generated audio, local Chromium sessions and simulated devices. These checks cover software behaviour. They cannot establish Bluetooth pairing, radio performance, network delivery, physical LED timing or end-to-end sync on your equipment. See [repository workflows](https://github.com/Him-696/SpinFX/actions) for checks on individual commits.

## What changed for existing users

Studio has one nine-source **Sound mix**. Leave the optional **Movement inputs** on Auto for the original effect behaviour. Older saved assignments still use the original mixed bands. A new direct assignment follows only its chosen source. Switching that source off or setting its gain to zero silences the movement. **Reset mix** and **Reset movements** each affect their own controls.

Before updating, back up SpinFX with its app data. Earlier versions cannot interpret the new direct assignments. To roll back, restore the matching backup.

## Test results

| Area | Result |
| --- | --- |
| Core and interface | 362 Python tests and 35 Chromium interface scripts passed across runs. |
| Source selection | The preview accepted all 511 non-empty mixes. Tests covered Solo, keyboard and touch, presets, master selection, muted sources, gains, gating, delay and strip overrides. |
| Individual movements | All nine inputs drove each of the 72 supported effects in isolation, giving 648 cases. A separate validation test accepted all 28,561 four-slot combinations of old and new codes on a representative effect. |
| Silver Screen | The four selections Beat, Downbeat, Loudness and Transient persisted after Apply look and reload. No physical output was enabled. |
| Existing looks | 16,032 frames for previous assignments matched the beta.4 development build. A separate comparison with 1.3.0 matched 19,200 frames across 100 effects, three profiles and two geometries. All ten starter presets matched after migration. These comparisons cover the tested fixtures. |
| Saving | Checked strip geometry with a newer saved mix and a separate unsaved draft. General audio saves and ToothSpin offset edits were exercised separately. |
| Studio and Advanced | The browser changed and reset 422 individual effect fields across 100 effects, 102 shared controls, ten analysis controls and eight device fields. The renderer sweep covered 585 fields, 2,762 settings and layout cases and 1,400 colour profile and layout cases. |
| Palettes and layers | Switching palettes changed pixels on all 100 effects with dynamic colour off and with Spectrum on. Removing each of five layers changed the rendered result in eight synthetic runs. The Kingfisher setup with three layers survived a restart. |
| Other pages | Tests covered 18 connection guides, Creator, Live, the output mixer, multiple strips, Diagnostics and feedback. Checks included simulated pairing and idle states, retention of drafts and navigation without starting a device. |
| Layout | An offline sweep of 152 view and width combinations found no horizontal page overflow or measured control overflow beyond a two-pixel tolerance. Widths ranged from 320 to 1440 CSS pixels. |

## Repeat the local checks

Use the [tagged repository](https://github.com/Him-696/SpinFX/tree/v1.5.0-beta.5) with its `tests/` directory. The Home Assistant release ZIP contains the app for manual installation. The commands below use a separate Linux environment with Python 3.12. Keep real outputs stopped. Chromium requires its usual system libraries. If using an existing browser binary, set `SPINFX_CHROME` to its path and skip the browser download.

```sh
git clone --depth 1 --branch v1.5.0-beta.5 https://github.com/Him-696/SpinFX.git
cd SpinFX
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r spinfx/requirements.txt Pillow playwright
python -m playwright install chromium
export PYTHONPATH="$PWD/spinfx:$PWD/tests" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m unittest discover -s tests
python tests/look_audit.py
python tests/control_sweep.py
python tests/browser_smoke.py
for check in tests/*_ui.py
do
  python "$check" || exit 1
done
```

For the 1.3.0 comparison, use `python tests/check_existing.py /path/to/extracted-1.3.0` with a clean release tree. The beta.4 comparison, Silver Screen persistence check and offline layout sweep ran separately during development.

## Check on your own setup

1. Confirm the output list, brightness, presets, strip ranges and Sendspin group match your backup.
2. In **Studio → Sound mix**, select **All 9**. In **Advanced → Silver Screen → Movement inputs**, assign Film advance to Beat and Shutter to Downbeat. Leave the other movements on Auto.
3. Switch off Downbeat in Sound mix. Check that Shutter is marked as muted. Turn Downbeat back on. Use **Apply look** when ready to send the change. The downbeat is an estimate and may land on a different beat than expected.
4. Test at low brightness through normal playback, a track skip and a pause longer than the configured silence delay. Compare **Diagnostics → Stream changes** with the actual strip. Check the app inside the Home Assistant WebView as well.
5. Use **Reset movements** and confirm the Sound mix selection remains intact. Restore the original preset when finished.

[Report a problem](https://github.com/Him-696/SpinFX/issues/new?template=01-bug.yml) with your version, audio route, controller model and steps to reproduce. Remove personal details, network addresses and pairing information from screenshots and logs. Keep your backups private.
