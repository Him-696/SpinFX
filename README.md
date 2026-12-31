# SpinFX 1.5.0-beta.5 · Community beta

Send a beam along a strip on every beat. Let the first beat of each bar light a different part of the room. Add a few sparks for the cymbals. SpinFX listens to one audio feed and lets you choose which parts of the music move each light.

**[Install on Home Assistant OS](#install-on-home-assistant-os)** · **[Update an existing app](#update-an-existing-app)** · [App guide](spinfx/DOCS.md) · **[Releases & downloads](https://github.com/Him-696/SpinFX/releases)** · [Testing and limits](VALIDATION.md)

![Live mixer showing five music meters, an estimated downbeat and the A/B crossfader](docs/live-mixer.png)

*Live mixer from beta.1 with simulated input and the strip stopped. For the input controls, open Studio → Sound mix.*

## What changed in beta.5?

The four-column Band roles grid is gone. All 100 effects use one nine-source **Sound mix**. If you want to drive individual movements, 72 effects also offer **Movement inputs** in Advanced. Existing presets retain their assignments.

| I want to… | Where to go |
| --- | --- |
| Choose which sounds drive the lights | Use **Studio → Sound mix**. Tap a source to toggle it or use **Solo** to isolate it. |
| Make a movement follow a specific sound | In **Advanced**, choose your effect and expand **Movement inputs**. Try Beat on Film advance and Downbeat on Shutter in [Silver Screen](spinfx/DOCS.md#choose-what-moves). |
| Put a beam on each beat | In **Studio → Look → After-effects**, switch **Bass chase** on. Set **Trigger** to **Beat** and **Blend** to **55%**. Expand **Beam settings** for direction and crossing time. |
| Leave gaps for sparks | In **Advanced → Pattern → Lit sections**, try **35%** width and **4** sections. Choose **After-effects** to return to Studio. Turn on Glitter and set **Spark settings → Where to sparkle** to **In the gaps**. |
| Keep my own colours | In **Studio → Look → Dynamic palettes**, choose **Off** for the original gradient or **Keep my colours** for movement within it. Check **Effect palette** for the colours going into the effect. |
| Connect a phone | Choose **Connect → Connection guide → Audio in → Bluetooth** for the steps. Open **Audio → ToothSpin** for the receiver and pairing controls. |

Each layer has one switch, an activity bar and its own settings in Studio. The **Advanced** reset leaves those layers and Dynamic palettes alone. A layer marked **On** can still be muted at zero blend.

[Layer controls](spinfx/DOCS.md#build-your-own-response) · [All Advanced groups and resets](spinfx/DOCS.md#advanced-groups) · [Connection guide](spinfx/DOCS.md#connections-and-music-timing) · [Change log](spinfx/CHANGELOG.md)

## Mix nine inputs in Studio and Creator

The five signals on the Live page can be selected alongside Kick, Bass, Mids and Treble. Start a track and leave the lights stopped while you try these combinations.

| What you want to see | Where to set it |
| --- | --- |
| A bass meter that also pulses on the beat | Open **Studio → Energy → Sound mix**. Tap **Solo** next to Bass, then tap **Beat**. Lower Bass to 0.6× if the beat gets lost. |
| A beam and glitter that move independently | Open **Creator → Designs → Twin rails**. On the bass beam, open **Sound** and add Beat. On the treble glitter layer add Transient. Tap **S** on either layer to preview it alone. |
| A different response on each controller or strip | Use **Outputs → Output mixer** for separate controllers or **Outputs → Strip effects** for separate runs on one WLED controller. Each can have its own selection. |

**Layer inputs** decide what moves a Creator layer. **Trigger** decides when it fires. Pick **Studio mix** to follow the main effect, or give that layer its own inputs. The gains in Studio still apply. Existing presets keep their previous selection.

Use **Connect → Connection guide → Audio in** to find the setup steps for your app, speaker or input. The buttons open instructions and signal checks. To inspect beat timing and signal sources, use **Live**.

[How to use the nine inputs](spinfx/DOCS.md#choose-the-sound-for-one-effect) · [Save and recall a preset](spinfx/DOCS.md#save-and-reuse) · [Set up Home Assistant controls](#optional-spinfx-companion)

## Try the five music signals

Start with the output stopped. In **Audio**, select an input. If you use Music Assistant, include the SpinFX Sendspin player in the group you play to. Choose **Energy** in Studio and play a track with a clear rhythm.

Open **Live → Signals**. Each meter shows where its data comes from. Enable **Sendspin music timing** under **Audio → Sendspin** to request server cues. Some servers supply only part of the data. A local four-beat estimate can miss the first beat of a bar.

Save your draft first. Choose **Try all five in Studio → Build preview** and watch the same track again. This sets **Dynamic palettes** to **Spectrum** with **Colour blend** at **76%**. Switch it off if you only want to try the layers and Loudness modulation.

| Signal | What to watch for |
| --- | --- |
| Beat | A beam sets off from alternating ends. |
| Downbeat | The next island lights up. |
| Transient | Sharp attacks scatter glitter. |
| Spectrum | The changing frequency mix shifts the gradient. |
| Loudness | The sound level drives intensity through the first modulation slot. |

In **Studio → Look → After-effects**, turn the layers off one by one to see which sound each movement follows. Choose **Apply look** to save the result to the selected output. Applying changes a running output immediately.

## What else can I do?

- **Build a look.** Pick one of 86 strip or 14 matrix effects, or combine up to eight layers in Creator. Use **Advanced → Colour & movement → Motion & modulation** to link a sound to brightness, speed, position or colour.
- **Mix a show.** Crossfade A/B looks, queue presets or let Automatic DJ change lighting on musical cues. It leaves the music queue alone. The Live mixer uses a direct WLED output.
- **Split the room.** Give up to eight outputs their own looks. Divide one WLED strip into up to eight runs with separate directions, effects and input choices. Use the pixel map editor for an irregular layout. Compatible Govee LAN lights receive one colour per lamp.
- **Use a native WLED effect.** The experimental audio bridge sends analysis to a reserved WLED controller. WLED renders its own effect. Direct pixel streaming stays off for that controller.
- **Explore other inputs and lights.** Connect offers setup help for the external Sendspin Python CLI and a separate Hue Entertainment route. SpinFX cannot render its designs on Hue in this release.

## Install on Home Assistant OS

[![Add the SpinFX community repository to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FHim-696%2FSpinFX)

For a first installation, use the button or add `https://github.com/Him-696/SpinFX` in **Settings → Apps → Install app → ⋮ → Repositories**. Find **SpinFX** under **SpinFX community beta**, select **Install**, then **Start → Open Web UI**. Enable **Start on boot** if you want the app to start automatically.

This experimental community app builds locally on 64-bit x86 or ARM and needs internet access for installation. It uses host networking, host audio for the optional microphone and system D-Bus for the optional ToothSpin Bluetooth receiver. Use a trusted home network. Direct Bluetooth drives the lights silently. For speaker playback see [Music and speakers](spinfx/DOCS.md#music-and-speakers). Use audio you have permission to visualise. SpinFX has no Spotify login or Spotify Connect destination.

## Update an existing app

1. Save any open drafts and end live shows. Create a Home Assistant backup that includes **SpinFX and its data**. Keep a copy outside the host. Record your output layout, player group and timing offsets. Stop the outputs if you want them to stay off when the app restarts.
2. **Keep your current repository and branch.** Update the app you already have, whether you installed 1.3.0 from `main`, 1.4.0 from `candidate-1.4.0` or a previous 1.5.0 beta on either branch. Adding a second repository or switching branches creates a separate installation with its own data.
3. Open [Settings → System → Updates](https://my.home-assistant.io/redirect/updates/). Use **Check for updates** if needed. Check the offered version against the [published releases](https://github.com/Him-696/SpinFX/releases), then choose **Update**. Allow time for a local build and a brief interruption while the player reconnects.
4. Open the app and check the version beside the logo. Confirm the selected audio input, player group, presets, strip ranges, brightness and enabled outputs. Test one output at low brightness, including a track change.

**Rollback.** Stop the beta and restore the pre-update Home Assistant backup including app data. Older versions cannot read new direct movement assignments. Restore the app and its data together.

**Already have Companion from Marketplace?** Select **SpinFX** in Updates for the lighting app. The **SpinFX Companion** entry is for the dashboard integration, which updates separately. A local ZIP installation requires a manual update.

## Update notifications

**Want a message under Notifications too?** [Import the SpinFX update blueprint](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FHim-696%2FSpinFX%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fspinfx_updates.yaml) · [View the YAML](https://github.com/Him-696/SpinFX/blob/main/blueprints/automation/spinfx_updates.yaml)

Import the blueprint and create an automation with your existing SpinFX update entity. Pick the optional Companion entity too if you use it. Choose **Run actions** to check a pending update. The notice links to the updates page. You decide when to install.

## Switching installations

A local source copy or a different repository branch has separate settings and its own Sendspin player. A local ZIP installation does not follow this repository automatically. Back up the existing app, stop it and disable its automatic start before running another copy. Both use port 8876. [Switching installations](spinfx/DOCS.md#switching-installations) covers rollback and player selection.

## Optional SpinFX Companion

[SpinFX Companion](https://github.com/Him-696/SpinFX-Companion) adds Home Assistant dashboard controls and automation entities. It requires Home Assistant 2026.11.0 or newer and the SpinFX app 1.4.0 or newer running on the same host. [Open the custom Marketplace repository](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Him-696&repository=SpinFX-Companion&category=integration) and follow the Companion setup instructions. The two components update separately.

## Releases and downloads

[Browse all releases](https://github.com/Him-696/SpinFX/releases) for new features, changes, fixes and known issues. For automatic update checks, [install through Home Assistant](#install-on-home-assistant-os). Use the versioned ZIPs for manual setups or to reproduce an earlier build.

| Version | Downloads and notes |
| --- | --- |
| [1.5.0-beta.5](https://github.com/Him-696/SpinFX/releases/tag/v1.5.0-beta.5) | Individual movement inputs, a single after-effects editor, reorganised Advanced and guided connections. |
| [1.5.0-beta.3](https://github.com/Him-696/SpinFX/releases/tag/v1.5.0-beta.3) | Restored slider tracks, colour warnings, after-effect meters and fixes for preview and cue timing. |
| [1.5.0-beta.2](https://github.com/Him-696/SpinFX/releases/tag/v1.5.0-beta.2) | Nine inputs per effect and Creator layer, separate controller and strip mixes, and new Connection guide buttons. |
| [1.5.0-beta.1](https://github.com/Him-696/SpinFX/releases/tag/v1.5.0-beta.1) | Home Assistant source ZIP, offline guide and checksums. Includes the Live mixer and Automatic DJ. |
| [1.4.0 candidate](https://github.com/Him-696/SpinFX/releases/tag/v1.4.0-rc.7a5c927) | Independent strip effects, Companion, desktop source, illustrated manuals, checksums and test report. |
| [1.3.0 beta 1](https://github.com/Him-696/SpinFX/releases/tag/v1.3.0-beta.1) | First community beta, desktop source, PDF and offline HTML manuals, and checksums. |

[Full app changelog](spinfx/CHANGELOG.md) · [Read the current guide](spinfx/DOCS.md) · [Archived 1.3.0 manuals](https://github.com/Him-696/SpinFX/releases/tag/v1.3.0-beta.1)

## Beta feedback

[Report a bug](https://github.com/Him-696/SpinFX/issues/new?template=01-bug.yml) · [Request an effect](https://github.com/Him-696/SpinFX/issues/new?template=02-effect.yml) · [Suggest a feature](https://github.com/Him-696/SpinFX/issues/new?template=03-feature.yml) · [Share feedback](https://github.com/Him-696/SpinFX/issues/new?template=04-feedback.yml) · [Get help](https://github.com/Him-696/SpinFX/issues/new?template=05-support.yml)

Use the form that best fits your idea or question. For timing issues include the effect, controller type, audio route and steps that reproduce the problem. Issues are public. Please keep full diagnostic reports, network addresses and pairing details private.

## Licence and credits

[LedFx](https://github.com/LedFx/LedFx) inspired SpinFX. Thank you to A. Hodges and the LedFx community for showing how much music you can bring out of a strip of lights. SpinFX has its own lighting engine and runs independently.

The Bluetooth input in the Home Assistant app uses [ToothSpin](https://github.com/eknoes/toothspin). Thanks to [eknoes](https://github.com/eknoes) and the ToothSpin contributors for making it possible to send audio from a phone, tablet or TV box to SpinFX over Bluetooth. See the [source credits and changes](spinfx/NOTICE.md#embedded-toothspin-080).

SpinFX is distributed under the [GNU General Public License v3](LICENSE.txt). See [Notices](spinfx/NOTICE.md) for the embedded ToothSpin code, fonts and project credits.
