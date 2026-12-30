# SpinFX release notes

## 1.4.0

**Independent strip effects**

- Keep buffered audio and scheduled cues when a running Sendspin stream changes format. Short final blocks now have their own playback deadline.
- Ignore old transients on individual bands while keeping intentional effect delays. If a WLED send queue is briefly full, try a fresh frame at the next interval. Repeated failures back off independently for each output.
- Diagnostics splits long gaps into time before drawing, drawing the frame and handing it to UDP. The optional feedback summary includes those times and any intervening errors. The measurements end at the sender.
- Choose a separate look on up to eight controllers. Within a single WLED output, give two to eight runs their own effects, directions and sound bands. Leave unused pixels dark.
- SpinFX skips expired blocks after a delay and avoids replaying stale hits. Diagnostics separates late audio from queue overflow. Use the silence hold for track changes and watch the real controller during setup.
- Add the optional [SpinFX Companion](https://github.com/Him-696/SpinFX-Companion) for Home Assistant controls, per-output effects, presets, brightness and WLED latency warnings.
- Open **Feedback** on any screen to suggest an effect or feature, report a problem, share your experience or ask for help. Review the optional timing summary before posting.
- Fixed a mixer error after saving with no Studio draft. When several strips share a controller, mute now checks the other strips too.

## 1.3.0

**Community beta**

### New in Studio

- **Audio → Connection guide** walks through audio sources and light types. Some routes need separate Music Assistant plugins.
- **Sendspin music timing** can drive Creator layers from beats or bar starts when the server supplies those markers. The setting is optional. Changing it reconnects the player.
- **WLED inspector** can turn up to eight simple, separate segments into a Creator draft. Check the mapping before applying it.
- **WLED native effects** lets you reserve a controller for a separate audio sync setup. Releasing it leaves SpinFX output stopped until you start it again.
- **Live colour** can shift the palette with the music on each output.
- **Diagnostics → Stream changes** reports what the receiver sees around track changes. Speaker and queue delays can fall outside those measurements.

### Before trying the beta

- The repository app is a separate installation from a local copy. Back up your current app and stop it before starting this one. Saved looks and the Sendspin identity stay with their original installation.
- Lighting delivery can be uneven. A local Keyhole test recorded a 351.6 ms packet gap across a session that included pauses. The cause remains open. Check the timing with your own source, controller and network.
- Direct Bluetooth is a lights-only input. Speaker playback needs a separate route. There is no Spotify login or Spotify Connect target in SpinFX.
