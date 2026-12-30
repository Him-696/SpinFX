# SpinFX release notes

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
