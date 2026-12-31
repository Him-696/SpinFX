# SpinFX release notes

## 1.5.0-beta.3

**Visible sliders and clearer colour and layer previews** · [Downloads and release notes](https://github.com/Him-696/SpinFX/releases/tag/v1.5.0-beta.3)

### Fixed

- Restored slider tracks on Colour blend, Glide, all five after-effects and Live intensity. The controls now show their position when a look loads, when you move a slider and after you reset it.
- Editing a palette now refreshes the colours even when the preview is paused or the device requests reduced motion.
- Studio and Live output previews now retain isolated bright LEDs on long strips. Matrices retain their normal resolution.
- The first music cue now respects the selected response delay. Previously a delayed beat could fire early and then repeat.
- Improved touch targets in Studio and corrected narrow-screen layouts in Creator and Diagnostics.

### Added

- Studio shows the palette supplied to the effect and flags settings that can override selected colours. The five-signal shortcut now explains its colour change before you build a preview.
- Activity bars show the contribution of each enabled after-effect before blending. Hints explain a paused preview, missing audio, zero blend and glitter restricted to nonexistent gaps.

Back up SpinFX and its data before updating. This update keeps the existing project format. No Companion update is required.

## 1.5.0-beta.2

**Nine inputs per effect and Creator layer** · [Downloads and release notes](https://github.com/Him-696/SpinFX/releases/tag/v1.5.0-beta.2)

Save drafts, end your show and back up SpinFX with its data. Update the existing **SpinFX** app on its current branch. **SpinFX Companion** in Marketplace updates separately. Older versions may reject a project saved with the new input settings.

### Added

- **Studio → Sound mix** lets you combine Kick, Bass, Mids, Treble, Beat, Downbeat, Transient, Spectrum and Loudness in all 100 built-in effects. Solo one input, watch its meter and adjust its gain. Save combinations as presets.
- **Creator → Sound** gives each layer its own inputs. Use Bass + Beat on a beam and Treble + Transient on glitter. Set the trigger separately to decide when each movement starts.
- Set independent input combinations for controllers in **Outputs → Output mixer** and for individual runs in **Outputs → Strip effects**.

### Changed

- **Audio → Connection guide** puts 14 app, speaker, device and input buttons in one place. Tap a button for the setup steps and checks. **Lights** has four controller guides.
- The long timing shortcut, **Other apps** link and duplicate list are gone. **Live → Music signals** still shows the signal sources and timing.
- Studio flags Creator layers that listen to their own inputs. **Follow bands** keeps those layer choices intact. Previous presets retain their four-band settings.

### Fixed

- Creator designs show the selected input names in Studio. When a layer uses a separate input, its Studio gain stays available even if that input is off in the main mix.

### Known limitations

- A local downbeat estimate can land on the wrong beat. Some audio blocks arrived late in software tests. Check the timing and a track change on your own setup.
- A strong continuous signal can hide a quieter pulse. Lower Loudness or Spectrum or use **Solo** to see what each input contributes.

## 1.5.0-beta.1

**Live mixer, Automatic DJ and five music signals** · [Downloads and release notes](https://github.com/Him-696/SpinFX/releases/tag/v1.5.0-beta.1)

Save drafts, end your show and back up SpinFX with its data. Update the existing app on its current branch. Upgrading from 1.3.0 also brings the 1.4.0 strip controls and timing fixes.

### Added

- See beat, downbeat, transient, spectrum and loudness in **Live → Music signals**. Each meter identifies its source. Try all five in a Studio preview.
- Crossfade two looks, queue lighting presets or let Automatic DJ change looks with the music on a direct WLED output. Save sets in your browser.
- Use dynamic palettes, a pixel map editor and the experimental WLED AudioSync v2 bridge.
- Trigger Creator layers with Loudness or Spectrum centre.

### Changed

- Advanced keeps the group list visible on every screen size. Search settings or jump to Live colour and Musical modulation.
- Stack Glitter, Bass chase, Voice trail, Islands and Full-width pulse. Each has its own trigger and blend control.
- Connect includes guides for the external Sendspin Python CLI and Hue Entertainment routes.

### Fixed

- Ending a show clears delayed sound from the suspended effect so old hits do not replay when the saved look returns.

### Known issues

- A locally estimated downbeat can land on the wrong beat. Some analysis blocks arrived late in testing. Try a track change at low brightness and check real speaker sync.
- Hue needs a separate setup. SpinFX cannot render designs directly on Hue.

## 1.4.0

**Independent strip effects** · [Archived release candidate](https://github.com/Him-696/SpinFX/releases/tag/v1.4.0-rc.7a5c927)

### Added

- Choose a separate look for up to eight controllers. Give two to eight runs on a WLED output their own effects, directions and bands. Leave unused pixels dark.
- Add the optional [SpinFX Companion](https://github.com/Him-696/SpinFX-Companion) for Home Assistant controls, per-output effects, presets, brightness and WLED latency warnings.
- Open Feedback on any screen to suggest a feature, report a problem or ask for help. Review the optional timing summary before posting.

### Changed

- Diagnostics separates late audio from overflow and splits long gaps into time spent waiting, drawing and sending. Measurements end at the sender.
- When a WLED queue fills, SpinFX tries a fresh frame next time. Repeated failures slow retries independently for each output.

### Fixed

- Sendspin keeps buffered audio and scheduled cues across stream format changes. Short final blocks get their own playback deadline.
- Skip expired blocks and ignore stale band transients while keeping intentional effect delays.
- Fixed a mixer error after saving without a Studio draft. Mute now checks other strips on the same controller.

### Known issues

- A local playback test still showed a pause. Check the real controller during track changes and adjust the silence hold as needed.

## 1.3.0

**First community beta** · [Downloads and illustrated manuals](https://github.com/Him-696/SpinFX/releases/tag/v1.3.0-beta.1)

### Added

- Choose among 86 strip and 14 matrix effects, or build up to eight layers in Creator. Live colour can shift the palette on each output.
- Audio → Connection guide covers sources and light types. Some routes need separate Music Assistant plugins.
- Sendspin music timing can drive Creator layers from beats or bar starts when the server supplies markers. Changing the setting reconnects the player.
- WLED inspector turns up to eight simple, separate segments into a Creator draft. Check the mapping before applying it.
- WLED native effects lets you reserve a controller for a separate audio sync setup. Releasing it leaves output stopped until you start it again.
- Diagnostics → Stream changes reports what the receiver sees around track changes.

### Installation

The repository app has a separate profile and Sendspin identity. Back up any local copy and stop it before starting the repository app. Presets stay with the original installation.

### Known issues

- A local Keyhole test recorded a 351.6 ms packet gap in a session that included pauses. The cause remains open.
- Direct Bluetooth drives lights only. Speaker playback needs a separate route. SpinFX has no Spotify login or Spotify Connect destination.
