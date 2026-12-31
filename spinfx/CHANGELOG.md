# SpinFX release notes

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
