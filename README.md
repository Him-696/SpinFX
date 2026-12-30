# SpinFX 1.4.0 · Release candidate

**Test build for SpinFX Companion.** All five hosted playback jobs passed after the transition fixes. Another computer still showed a noticeable pause in a local test. Real controller testing is outstanding. See the [timing results](VALIDATION.md). The [regular app](https://github.com/Him-696/SpinFX) remains on 1.3.0. The installation button on this page adds the **1.4.0 test branch** as a separate app.

![SpinFX Studio showing Keyhole with a simulated audio input](docs/hero.png)

Send a beam along a strip on each kick. Give the bass a second strip and let the vocals change the colour of a lamp. SpinFX listens to one audio feed and lets you choose what each light follows.

[Read the full manual here](docs/README.md) · [Illustrated PDF](docs/SpinFX-1.4.0-Manual.pdf) · [Offline manual (HTML)](docs/SpinFX-1.4.0-Manual.html) · [Desktop source (ZIP)](desktop/SpinFX-Desktop-1.4.0-Source.zip) · [Release notes](spinfx/CHANGELOG.md)

Download the HTML file and open it in a browser to use the offline manual. The desktop download contains source code for a separate installation. Home Assistant users can install the app directly from this repository.

## One controller, three different effects

Say your Dig-Quad drives three 60-LED runs. Choose **Outputs → Strip effects → Split into strips**, add a third strip and select **Divide evenly**. Now try this.

| LEDs | Effect | Listen for |
|---|---|---|
| 1–60 | Crossfire in Studio | Kick |
| 61–120 | Energy | Bass |
| 121–180 | Wet Ink | Mids and treble |

Reverse the middle strip if the wiring runs the other way. Gaps stay dark. Strip 1 follows Studio and Creator. Up to seven more strips can each use a built-in strip effect. They share the controller’s palette, gains and brightness. For separate palettes, pick a different controller at the top of Studio and apply a look there.

## What you can make

- **One strip.** Choose Crossfire, then assign both beams to Kick. Each hit sends a pair of lights towards one another. Leave the gaps dark or use the treble for sparks.
- **A matrix.** Try Night Harbour. Different frequencies raise the buildings and cymbals break up the reflection underneath.
- **Several lights.** Give up to eight outputs their own effects, brightness and band mix. WLED receives individual pixel data over DDP. Compatible Govee LAN lights receive a single colour for the whole lamp, up to five times a second.

Studio includes 86 strip effects and 14 matrix effects. Creator lets you combine up to eight layers, assign a sound and a zone to each, then save the result as a custom effect.

## Try it on a computer

The [desktop source preview](desktop/SpinFX-Desktop-1.4.0-Source.zip) uses the same Studio and lighting engine. Extract it and read its README before launching. It requires 64-bit Python 3.12. Linux x86-64 passed local tests with the dependencies already installed. Windows and macOS still need native testing. The Home Assistant edition is the route for ToothSpin hosting and mobile control.

## Before installing

This is an **experimental community app** for Home Assistant OS on 64-bit x86 or ARM. Home Assistant builds it locally, so the first installation needs internet access. SpinFX uses host networking for local devices and audio services, host audio for the optional microphone and the system D-Bus for the optional ToothSpin Bluetooth receiver. Use a trusted home network.

**Already running a local SpinFX app?** This repository installs a **separate app** with its own data and Sendspin player. The local app's presets and settings do not transfer automatically. Read [Switching installations](#switching-installations) before you start either copy.

**Timing in 1.4.0.** SpinFX keeps queued audio through a format change and skips expired blocks after a pause. For a gap of at least 100 ms, Diagnostics shows the wait before drawing, time spent drawing and time spent handing the frame to UDP. Ping and send speed cannot confirm when the LEDs changed. The [test report](VALIDATION.md) includes track changes and frame gaps. Check your own lights before a show.

## Install on Home Assistant OS

[![Add the SpinFX 1.4.0 test branch to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FHim-696%2FSpinFX%23candidate-1.4.0)

The button opens the repository dialogue. For manual setup, copy `https://github.com/Him-696/SpinFX#candidate-1.4.0` including the branch suffix. Check the version before installing.

1. Back up your existing SpinFX app and its data. Stop that copy and disable **Start on boot** for the test. Both copies need port 8876.
2. Use the button above or open **Settings → Apps → Install app**. In the top-right menu choose **Repositories**, paste the address above and select **Add**.
3. Find **SpinFX** under **SpinFX community beta**. Choose the copy marked **1.4.0**, select **Install** and wait for the build to finish. If you see only 1.3.0, check that the repository address ends in `#candidate-1.4.0`.
4. Choose **Start**, then **Open Web UI**. Set up a test input and output. Leave **Start on boot** off. To roll back, stop the test copy, start the original and restore its previous startup setting. Companion requires 1.4.0 or newer.

The repository installs the app only. You can use Studio without installing a Home Assistant Core integration. See the [Home Assistant repository guide](https://contributors.home-assistant.io/apps/guides/repository/) for how the app store handles repository addresses.

## Add dashboard controls

[![Add SpinFX Companion to Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Him-696&repository=SpinFX-Companion&category=integration)

Run the app first. On Home Assistant 2026.11 or later, add the separate [SpinFX Companion](https://github.com/Him-696/SpinFX-Companion) as a custom Marketplace repository. Choose **Devices & services → Add integration → SpinFX Companion**. Keep the local address. Add a preset selector, brightness slider and output switch for each room. See the companion guide for automations and controller latency alerts.

## Update notifications

Home Assistant checks the SpinFX app repository automatically. A newer app version appears in [Settings → System → Updates](https://my.home-assistant.io/redirect/updates/). To refresh now, open the menu there and select **Check for updates**. Keep your existing repository and branch to update in place. The test branch and the regular branch have separate installations. A ZIP copied into local apps does not track GitHub automatically.

**Want a message under Notifications too?** [Import the SpinFX update blueprint](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FHim-696%2FSpinFX%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fspinfx_updates.yaml) · [View the YAML](https://github.com/Him-696/SpinFX/blob/main/blueprints/automation/spinfx_updates.yaml)

1. Select **Import blueprint**. In **Settings → Automations & scenes → Blueprints**, select **SpinFX update notifications** to open the automation editor. If the import link does not open, paste the YAML page link into **Import blueprint** on that screen.
2. Search for **SpinFX** in the update picker. Select the app, the optional Marketplace Companion, or both. Save the automation. The app works without Companion.
3. To show an update that was already pending when you created the automation, open its menu and choose **Run actions**. If everything is current, it stays quiet.

The notice shows the installed and available versions and links to the updates page. A newer release replaces the older notice for that item. Installing or skipping clears it. Home Assistant checks pending updates again at startup. The automation never installs software, sends phone messages or contacts GitHub.

The app follows the version in its repository. Companion follows its own published Marketplace releases. If you added Companion by link, keep GitHub connected in Marketplace. Custom repositories check at startup and every 48 hours, so the two updates can appear at different times. [How Marketplace releases work](https://contributors.home-assistant.io/marketplace/guides/releases/).

## Try one track

1. Open **Audio → Connection guide** and choose a source. For Music Assistant, enable **Sendspin receiver** under **Input routing**, save the settings and include the SpinFX player in your speaker group. Play a track on that group and check the input meters.
2. Open **Studio → Effects → LED strip → Crossfire**. Leave output stopped while you check the preview. Song titles and playback controls alone cannot drive the effect.
3. In **Outputs**, add one controller and check its layout. Return to Studio, choose modest brightness, select **Apply look**, then **Start output**. Choose **Stop output** to release the controller. Closing the page leaves the engine running.

Use audio you have permission to visualise. SpinFX has no Spotify sign-in or Spotify Connect destination. Bluetooth needs a compatible Bluetooth Classic adapter on the host. Direct Bluetooth lights the LEDs without playing through a speaker. See [Setup and troubleshooting](spinfx/DOCS.md) for other audio routes, speaker playback and controller settings.

## Switching installations

The address and branch of a repository affect how Home Assistant identifies the app. For routine updates, keep using the same repository address and update the existing app after backing it up.

If you are moving from a local install or another repository, first save your drafts, back up the existing app and its data, and record your controller settings, presets, offsets and group membership. Keep the previous installation for rollback.

1. Stop the existing app and turn off its automatic start before starting the new one. Both copies need local port 8876. If you use the older optional Core integration, pause its automations during testing because it connects to that same port.
2. Start the new app, configure one output and identify the new Sendspin player by name. Use only one SpinFX player in the group and one sender for each controller.
3. To go back, stop the new app and turn off its automatic start. Restart the previous copy, restore the original player in your group and check the lights before restoring your previous startup and automation settings.

## Beta feedback

[Report a bug](https://github.com/Him-696/SpinFX/issues/new?template=01-bug.yml) · [Request an effect](https://github.com/Him-696/SpinFX/issues/new?template=02-effect.yml) · [Suggest a feature](https://github.com/Him-696/SpinFX/issues/new?template=03-feature.yml) · [Share feedback](https://github.com/Him-696/SpinFX/issues/new?template=04-feedback.yml) · [Get help](https://github.com/Him-696/SpinFX/issues/new?template=05-support.yml)

Open **Feedback** in the app to prepare a draft with an optional timing summary. Copy it, review it and submit it yourself on GitHub. Issues are public. Please keep full diagnostic reports, network addresses and pairing details private.

## Licence and credits

[LedFx](https://github.com/LedFx/LedFx) inspired SpinFX. Thank you to A. Hodges and the LedFx community for showing how much music you can bring out of a strip of lights. SpinFX has its own lighting engine and runs independently.

The Bluetooth input in the Home Assistant app uses [ToothSpin](https://github.com/eknoes/toothspin). Thanks to [eknoes](https://github.com/eknoes) and the ToothSpin contributors for making it possible to send audio from a phone, tablet or TV box to SpinFX over Bluetooth. See the [source credits and changes](spinfx/NOTICE.md#embedded-toothspin-080).

SpinFX is distributed under the [GNU General Public License v3](LICENSE.txt). See [Notices](spinfx/NOTICE.md) for the embedded ToothSpin code, fonts and project credits.
