# SpinFX 1.3.0 · Community beta

**[Install on Home Assistant OS](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FHim-696%2FSpinFX)** · **[Download the 1.3.0 beta ZIP](https://github.com/Him-696/SpinFX/releases/download/v1.3.0-beta.1/SpinFX-1.3.0-Community-Beta.zip)** · [All downloads and checksums](https://github.com/Him-696/SpinFX/releases/tag/v1.3.0-beta.1)

On Home Assistant OS, use the install link to add the repository, then select **SpinFX → Install** in Apps. The ZIP contains the source and documentation for manual download. For a computer, get the [desktop source ZIP](https://github.com/Him-696/SpinFX/releases/download/v1.3.0-beta.1/SpinFX-Desktop-1.3.0-Source.zip) and follow its README.

[GitHub Packages](https://github.com/Him-696/SpinFX/pkgs/container/spinfx-downloads) lists the **1.4.0 test build** as its newest bundle. The regular Home Assistant app is still **1.3.0**. [Download the 1.4.0 test ZIP](https://github.com/Him-696/SpinFX/archive/40f3f66a09f3682815d97458e5f7f02a785a68fa.zip) · [Bundle contents](#downloads-in-github-packages)

![SpinFX Studio showing Keyhole with a simulated audio input](docs/hero.png)

Send a beam along a strip on each kick. Give the bass a second strip and let the vocals change the colour of a lamp. SpinFX listens to one audio feed and lets you choose what each light follows.

[Read the full manual here](docs/README.md) · [Illustrated PDF](docs/SpinFX-1.3.0-Manual.pdf) · [Offline manual (HTML)](docs/SpinFX-1.3.0-Manual.html) · [Desktop source (ZIP)](desktop/SpinFX-Desktop-1.3.0-Source.zip) · [Release notes](spinfx/CHANGELOG.md)

Download the HTML file and open it in a browser to use the offline manual.

## Try SpinFX Companion in Home Assistant Marketplace

Give each room its own output switch, preset selector and brightness slider. Companion needs Home Assistant 2026.11 or newer and the **SpinFX 1.4.0 app** on the same host. It cannot connect to the 1.3.0 app on this page.

**Optional test build.** All five [playback jobs](https://github.com/Him-696/SpinFX/actions/runs/52817741018) passed on hosted runners. A separate local simulation still showed a visible pause. Check the [timing report](https://github.com/Him-696/SpinFX/blob/candidate-1.4.0/VALIDATION.md) before testing. Existing installations can stay on 1.3.0.

1. Follow the [test app instructions](https://github.com/Him-696/SpinFX-Companion#start-with-the-app) to back up the current app and start only the [1.4.0 candidate](https://github.com/Him-696/SpinFX/tree/candidate-1.4.0). Each copy has separate data and both use port 8876.
2. [Open SpinFX Companion in Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Him-696&repository=SpinFX-Companion&category=integration). This link adds a custom repository and requires an administrator with GitHub connected. Choose **Install** and follow the restart prompt.
3. In **Settings → Devices & services → Add integration**, choose **SpinFX Companion**. Keep the local address and check that your outputs appear.

## What you can make

- **One strip.** Choose Crossfire, then assign both beams to Kick. Each hit sends a pair of lights towards one another. Leave the gaps dark or use the treble for sparks.
- **A matrix.** Try Night Harbour. Different frequencies raise the buildings and cymbals break up the reflection underneath.
- **Several lights.** Give up to eight outputs their own effects, brightness and band mix. WLED receives individual pixel data over DDP. Compatible Govee LAN lights receive a single colour for the whole lamp, up to five times a second.

Studio includes 86 strip effects and 14 matrix effects. Creator lets you combine up to eight layers, assign a sound and a zone to each, then save the result as a custom effect.

## Try it on a computer

The [desktop source preview](desktop/SpinFX-Desktop-1.3.0-Source.zip) uses the same Studio and lighting engine. Extract it and read its README before launching. It requires 64-bit Python 3.12. Linux x86-64 passed local tests with the dependencies already installed. Windows and macOS still need native testing. The Home Assistant edition is the route for ToothSpin hosting and mobile control.

## Before installing

This is an **experimental community app** for Home Assistant OS on 64-bit x86 or ARM. Home Assistant builds it locally, so the first installation needs internet access. SpinFX uses host networking for local devices and audio services, host audio for the optional microphone and the system D-Bus for the optional ToothSpin Bluetooth receiver. Use a trusted home network.

**Already running a local SpinFX app?** This repository installs a **separate app** with its own data and Sendspin player. The local app's presets and settings do not transfer automatically. Read [Switching installations](#switching-installations) before you start either copy.

**Timing is still under test.** A local test recorded a 351.6 ms gap between received lighting packets during a session that included pauses. That measures traffic at the receiver. It cannot tell you the delay at a physical strip. Test your own track changes before relying on this build for a show.

## Install on Home Assistant OS

[![Add the SpinFX community repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FHim-696%2FSpinFX)

The button opens the repository dialogue. You can also add it manually with `https://github.com/Him-696/SpinFX`.

1. Copy the HTTPS address of this GitHub repository's main page. Use the repository root, leaving off any folder, file or release path.
2. In Home Assistant, open **Settings → Apps → Install app**. Open the top-right menu, choose **Repositories**, paste the address and select **Add**.
3. Find **SpinFX** under **SpinFX community beta**. Choose **Install** and wait for the build to finish.
4. Choose **Start**, then **Open Web UI**. Set up audio and lights inside SpinFX. **Start on boot** is off by default.

The repository installs the app only. You can use Studio without installing a Home Assistant Core integration. See the [Home Assistant repository guide](https://contributors.home-assistant.io/apps/guides/repository/) for how the app store handles repository addresses.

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

## Downloads in GitHub Packages

[Open the SpinFX download bundles](https://github.com/Him-696/SpinFX/pkgs/container/spinfx-downloads) · [Community beta ZIP](https://github.com/Him-696/SpinFX/releases/download/v1.3.0-beta.1/SpinFX-1.3.0-Community-Beta.zip) · [1.4.0 test ZIP](https://github.com/Him-696/SpinFX/archive/40f3f66a09f3682815d97458e5f7f02a785a68fa.zip)

On a phone, use the ZIP links. For Home Assistant OS, follow the repository instructions above. GitHub Packages holds the same downloads in data-only container images. There is no app to run inside them.

| Version tag | Contents |
|---|---|
| `1.3.0-beta.1` | Community beta ZIP, desktop source, PDF, offline HTML and SHA-256 checksums |
| `1.4.0-rc.7a5c927` | Test app, optional Companion, desktop source, PDF, offline HTML, test report, setup note and SHA-256 checksums |

With Docker BuildKit you can extract the files without running a container. Replace the tag to choose the other version.

```sh
echo 'FROM ghcr.io/him-696/spinfx-downloads:1.3.0-beta.1' | docker build --output type=local,dest=./spinfx-files -
```

Open `spinfx-files/downloads`. The two versions have separate settings, so back up any existing app data before switching.

## Beta feedback

[Report a bug](https://github.com/Him-696/SpinFX/issues/new?template=01-bug.yml) · [Request an effect](https://github.com/Him-696/SpinFX/issues/new?template=02-effect.yml) · [Suggest a feature](https://github.com/Him-696/SpinFX/issues/new?template=03-feature.yml) · [Share feedback](https://github.com/Him-696/SpinFX/issues/new?template=04-feedback.yml) · [Get help](https://github.com/Him-696/SpinFX/issues/new?template=05-support.yml)

Use the form that best fits your idea or question. For timing issues include the effect, controller type, audio route and steps that reproduce the problem. Issues are public. Please keep full diagnostic reports, network addresses and pairing details private.

## Licence and credits

[LedFx](https://github.com/LedFx/LedFx) inspired SpinFX. Thank you to A. Hodges and the LedFx community for showing how much music you can bring out of a strip of lights. SpinFX has its own lighting engine and runs independently.

The Bluetooth input in the Home Assistant app uses [ToothSpin](https://github.com/eknoes/toothspin). Thanks to [eknoes](https://github.com/eknoes) and the ToothSpin contributors for making it possible to send audio from a phone, tablet or TV box to SpinFX over Bluetooth. See the [source credits and changes](spinfx/NOTICE.md#embedded-toothspin-080).

SpinFX is distributed under the [GNU General Public License v3](LICENSE.txt). See [Notices](spinfx/NOTICE.md) for the embedded ToothSpin code, fonts and project credits.
