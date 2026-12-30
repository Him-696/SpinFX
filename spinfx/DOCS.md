# SpinFX 1.3.0

Let the bass fill a strip behind the TV, send a beam down the wall on each kick and give a lamp the vocals. SpinFX turns one live audio feed into separate looks for up to eight outputs. Use WLED strips and matrices alongside compatible Govee LAN lamps.

## Community beta installation

On Home Assistant OS, go to **Settings → Apps → Install app**. In the top-right menu choose **Repositories**, add the GitHub repository's root address and find **SpinFX** under **SpinFX community beta**. Installation builds the image on the host and needs internet access. Choose **Start → Open Web UI** to set up SpinFX. Automatic start is off by default.

**If you have a local copy, read Switching installations below first.** The repository app has separate data. Only run one copy at a time.

SpinFX uses the host network to find players and reach lights, host audio for optional microphone capture and the system D-Bus for the optional Bluetooth receiver. Keep these on a trusted local network. For ToothSpin, use a Bluetooth Classic adapter on the host that supports media audio.

Timing can vary. In one local test the longest gap between received lighting packets was 351.6 ms across a session that included pauses. Use **Diagnostics** and check the physical lights during real track changes.

## Update notifications

Home Assistant checks the SpinFX app repository automatically. A newer app version appears in [Settings → System → Updates](https://my.home-assistant.io/redirect/updates/). To refresh now, open the menu there and select **Check for updates**. Keep your existing repository and branch to update in place. The test branch and the regular branch have separate installations. A ZIP copied into local apps does not track GitHub automatically.

**Want a message under Notifications too?** [Import the SpinFX update blueprint](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FHim-696%2FSpinFX%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fspinfx_updates.yaml) · [View the YAML](https://github.com/Him-696/SpinFX/blob/main/blueprints/automation/spinfx_updates.yaml)

1. Select **Import blueprint**. In **Settings → Automations & scenes → Blueprints**, select **SpinFX update notifications** to open the automation editor. If the import link does not open, paste the YAML page link into **Import blueprint** on that screen.
2. Search for **SpinFX** in the update picker. Select the app, the optional Marketplace Companion, or both. Save the automation. The app works without Companion.
3. To show an update that was already pending when you created the automation, open its menu and choose **Run actions**. If everything is current, it stays quiet.

The notice shows the installed and available versions and links to the updates page. A newer release replaces the older notice for that item. Installing or skipping clears it. Home Assistant checks pending updates again at startup. The automation never installs software, sends phone messages or contacts GitHub.

The app follows the version in its repository. Companion follows its own published Marketplace releases. If you added Companion by link, keep GitHub connected in Marketplace. Custom repositories check at startup and every 48 hours, so the two updates can appear at different times. [How Marketplace releases work](https://contributors.home-assistant.io/marketplace/guides/releases/).

## New in 1.3.0

- **Find the right input.** In **Audio → Connection guide**, choose your source or light. Three steps show what to do and where to check the signal. Some routes require a separate Music Assistant plugin. The guide never installs a plugin or changes an account.
- **Make one movement tell you where the bar starts.** In **Audio → Input routing**, enable **Sendspin music timing** and save. The player reconnects. Open **Creator → Designs → Barline express** for a strip or **Orbital bloom** for a matrix. In **Sound**, use **Stay dark** to require a real marker or **Follow local hits** for tracks without one. Existing looks and the timing switch keep their original behaviour until you opt in.
- **Use real sections of your strip.** Try **Outputs → WLED inspector** to check the live sender, overrides and segment layout. Confirm the mapping and select up to eight simple, separate segments to build an editable Creator draft. The inspector reads WLED once. It never changes controller settings.
- **Let WLED run its own effects.** In **Outputs → WLED native effects**, reserve a saved WLED controller to stop direct frames. Configure Music Assistant's experimental WLED Audio Sync plugin and WLED separately. Releasing the reservation leaves that output stopped. Other controllers can continue.
- **Move the colours with the music.** Open **Advanced → Motion & modulation → Live colour**, or search for **Colour follows sound**. Try Ratio with 60% blend and 200 ms glide. Turn on **Keep my colours** to stay within your gradient. Each output uses its own mix. Solid-colour layers can ignore changes to the gradient.
- **Check a slow track change.** Open **Diagnostics → Stream changes**. Compare the wait for the first decoded block with the wait for fresh audio after an end or clear event. These readings begin at the receiver. They cannot measure the entire time between tapping Next and hearing the speaker.

**Use audio you have permission to visualise.** SpinFX has no Spotify sign-in or Connect destination. Music Assistant can manage Spotify speaker playback separately. Choose a playback-only group for that purpose. The preview can still analyse incoming audio even with the LEDs stopped.

## First light

1. In **Audio**, connect an input and play music. For Music Assistant, enable Sendspin and add the SpinFX player to the group with your speakers. Check that the input levels move.
2. In **Studio → Effects → LED strip**, choose **Crossfire**. The preview uses live audio even with the output stopped. **Waiting for sound** means the preview needs a signal. Choose **Trail** to see movement over time or **Pixels** for the current frame.
3. In **Outputs**, select the controller type. Give each device a separate output and save its address and layout.
4. Return to Studio, check the selected output and start at modest brightness. Choose **Apply look** to save the draft to that output. Choose **Start output** when ready. Applying a look to an enabled output changes the lights immediately.

| Controller | Setup | When SpinFX stops sending |
| --- | --- | --- |
| **WLED · DDP** | Choose **Find** or enter a local IPv4 address and press **Check**. Confirm LED count, rows and channel profile. Keep WLED power limits enabled. | WLED returns to its own scene after its realtime timeout. |
| **Govee · LAN** | Switch on a compatible RGB light, enable **LAN Control** in Govee Home and set a comfortable brightness there. Enter its local IPv4 address manually. Try 180 virtual LEDs, one row and RGB. | The lamp can keep its last colour, including during silence or at zero output. Use Govee Home to turn it off or restore a scene. |

Govee receives one colour for the whole light, up to five changes per second. SpinFX sends RGB values only. Lamps may interpret brightness differently. Check the lamp itself, as the colour command has no delivery confirmation.

## Build a custom effect

**How to use Creator** opens at the bottom of the page. Choose **How to** beside the title to jump there. Follow the Twin rails example, check the five layer controls or open the tips for a dark preview and applying a look. **Back to editor** returns to your selected layer and keeps your draft.

1. Open **Creator** and choose a template. Try **Twin rails** for a strip or **Echo pool** for a matrix. Mute all but one layer, then bring each one back as you listen.
2. Combine up to **eight layers**. Give a beam **Kick → On hit** and a bar **Mids → Follow level**. Narrow the bar’s range to keep the beam visible. Use **Undo** to step back.
3. Name the design and choose **Save effect**. It appears in **LED strip** or **Matrix** and in **Presets**. Give a variation another name to keep both versions.
4. Choose **Open in Studio** and preview it against your music. **Apply look** updates the selected output. To change the design later, choose **Look → Edit layers in Creator**.

## Split the music across outputs

In **Outputs → Output mixer**, try **Split bands**. With two outputs, the first gets kick and bass and the second gets mids and treble. **Reverse split** swaps them. Adjust the band buttons, gains and brightness per row. If a movement loses its source, **Follow bands** assigns active roles or layers to the selected bands.

Review the changes and choose **Apply mix**. Enabled outputs update together. Stopped outputs stay stopped. **Discard** cancels pending mixer edits. A separate Studio draft can overwrite the mix if you apply that draft later.

## Tune one look

The built-in library has 86 strip and 14 matrix effects. Search for a movement such as `beam` or `glitter`, or tap a heart to collect **Favourites** in this browser.

- **Studio → Sound mix** selects the bands that reach this output. On 72 built-in designs, **Band roles** sets what each band moves. In **Crossfire**, assign **Return beam** to **Kick** to fire both beams together. **Restore roles** restores the original assignments. **Reset mix** also enables all bands and returns their gains to 100%.
- **Look → Palette** offers 52 palettes. Try **Cinema → Neon Noir** with Crossfire or **Nature → Amazon Rain** with Seed Bank. **Edit gradient** allows 2–24 colour stops.
- **Advanced → Lit sections & glitter** shapes the gaps. Try **Kick glitter** over Energy. Set **Lit width** to 35% and **Where to sparkle** to **In the gaps**. **Full width** clears the section and glitter settings.
- **Advanced → Reset all advanced settings** asks for confirmation. **Reset draft** restores effect controls, lit sections, glitter, sound and EQ, motion, finish, styling and gradient stops. It keeps band roles, mix, five palette colours, brightness, Creator layers, hardware and saved presets. Compare **Saved** and **Draft**. Choose **Undo reset** before applying to restore the previous controls.

## Save and reuse

Choose **Save preset**, enter a name and decide whether to **Include brightness**. Use **Studio → Presets** to find, rename, duplicate or delete saved looks. Opening a preset loads a draft for the selected output and leaves its address and wiring alone. Presets and Creator effects share 60 saved slots. Save any drafts you need before reloading. Back up the app and its data to protect the library.

## Bluetooth audio

In the Home Assistant app, open **Audio → ToothSpin**, enable **Bluetooth receiver** and choose **Pair a device**. Select the displayed receiver as your device’s Bluetooth media output. Confirm matching numbers on both screens. Pairing stays closed until requested.

Direct Bluetooth drives the lights without playing through a speaker. For speaker playback, pair **SpinFX Bluetooth** in Music Assistant 2.11+ if prompted. Select a speaker group that includes SpinFX, then **Live sources → SpinFX Bluetooth**. Leave **Silent player** off unless you want a separate lights-only destination.

## Playback checks

- If **nothing moves**, check the live meters in **Audio**, the selected output, its enabled state and the bands and gains in **Sound mix**. A preview can run while the output is stopped.
- If **WLED stutters**, play a track and open **Diagnostics → Controller latency**. A warning requires two consecutive sets of slow replies. Follow **How to fix uneven movement**. A ping measures network round-trip time. Missing replies are inconclusive.
- If **WLED changes scene between songs**, go to **Outputs → Advanced output settings → Playback** and try **Release after silence** at 5,000 ms. This also delays release after playback stops.
- **Closing Studio** leaves the engine running. Enabled outputs can resume after a restart. Use **Stop output** to leave a device stopped.

## Switching installations

Home Assistant gives the repository app its own identity and data. Installing it alongside a local app creates a new installation. The same applies if the repository address or branch changes. The optional Core integration from the local distribution is separate and is not installed here.

1. Save drafts, back up the existing app and data, and record controller settings, presets, offsets and group membership. Keep the old installation.
2. Stop the old copy and disable its automatic start. Both apps need local port 8876. Pause automations using the older optional Core integration because it connects to that same port.
3. Start the new copy, set up the outputs again and choose its new player in Music Assistant. Check one light before enabling other outputs.
4. To return to the previous installation, stop the new copy, disable its automatic start and restart the old one. Restore the original group, verify the lights, then restore your original startup and automation settings.

For later updates from this same repository, save drafts, back up the app and its data, update the existing installation and check playback afterwards.

## Music and speakers

The lights need audio samples. A media player's song title, volume and position alone cannot reveal drum hits. SpinFX receives Bluetooth media, timed audio from Music Assistant over Sendspin, local raw audio from one optional UDP sender, or the selected local microphone. The lighting analyser does not save recordings. Leave both optional inputs off unless you need them.

### Connect a Music Assistant group

1. If you have an existing Sendspin group after an in-place upgrade, start at step 5. When switching between separate installations, stop the old sender first.
2. Enable Sendspin and give the new player a recognisable name. If there is just one Music Assistant server, leave the address empty for local IPv4 discovery. Otherwise use the server's Sendspin address, usually `ws://<host>:8927/sendspin`. Avoid URLs containing passwords, query strings or tokens.
3. Check **Settings → Players** in Music Assistant. Fresh installations create a persistent receiver identity. An in-place update keeps the existing player. Identify the new player by its name and connection state. On a trusted home LAN, use **Connect unpaired** if prompted. This build supports guest playback and metadata. It does not provide a pairing-code UI or advertise the microphone to the server.
4. Choose a compatible group, or create one with your speakers and the SpinFX player. Remove any previous lighting receiver from that group. Start a track through the group. If two entries have similar names, temporarily rename the new one.
5. Look for active Sendspin audio and moving input levels. An idle connection is normal between tracks. Start the lights at modest brightness and compare them with a clear beat. Start visual offset at zero. Positive values delay the lights and negative values move them earlier. Try 10–20 ms steps. Excessively early offsets exhaust the audio buffer and can cause drops.

If you roll back, stop this build before restoring the old lighting player to the group. Keep the app's data volume when moving or updating it. The display name can change without losing its identity. A new profile or empty data directory creates a different player.

### Which route works?

| Playback | Route into SpinFX | Important limitation |
| --- | --- | --- |
| Spotify | Account access and Connect are separate speaker features in Music Assistant. Keep Spotify playback on a speaker-only destination. | SpinFX has no Spotify sign-in. Permission to synchronise recordings with lights has not been established. |
| [TIDAL](https://www.music-assistant.io/music-providers/tidal/) | Use the TIDAL subscription in Music Assistant and play through the group. | A separate TIDAL Connect session does not automatically feed this receiver. |
| [YouTube Music](https://www.music-assistant.io/music-providers/youtube-music/) | If you already use the Music Assistant provider, choose the group as its target. | Requires YouTube Music Premium. Music Assistant describes this provider as best effort. No Google sign-in or cookies belong in SpinFX. |
| YouTube video, TV, phone or separate speaker | Use the local microphone within earshot, or a permitted, real-time PCM feed from a device you control. | There is no YouTube playback tap. Mic and untimed network audio follow the sound as received. |
| [Sonos](https://www.music-assistant.io/player-support/sonos/) | For an AirPlay-capable model, enable the corresponding [Sendspin output](https://www.music-assistant.io/player-support/sendspin/) in Music Assistant if offered, then group it with SpinFX. Test sync on that speaker. | A native Sonos group or TV input does not forward its audio to this player. Supported bridges depend on model and Music Assistant version. A nearby microphone can follow speaker sound independently. |

No accounts are linked directly to SpinFX. Playback must be permitted by the source service. The Music Assistant provider and speaker routes above are documented integration paths. Availability depends on your provider, speaker model and server version.

### Share a browser tab

In the local Studio on a supported desktop browser, choose **Audio → Share tab audio**. Use a browser tab you have permission to share. Enable the chooser’s audio option. The browser requests screen permission because it couples tab sound and video. SpinFX reads only the sound analyser and sends sixteen level values to its local server. The visual stream stays in the browser. No tab pixels or raw audio are uploaded. This input temporarily takes priority over the other lighting sources. Existing Sendspin or enabled microphone sessions may remain open. Use **Stop sharing** or close the tab to end capture.

This is best effort. A direct localhost window or a secure context, an explicit user gesture and browser permission are required. A mobile browser or embedded Home Assistant view can disable capture. Services may block audio sharing. Background tab throttling can interrupt updates. If no levels arrive for about 220 ms the normal inputs take over. The mode has no audio waveform samples and no synchronized playback clock. [Browser tab capture](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getDisplayMedia) and [frequency analysis](https://developer.mozilla.org/en-US/docs/Web/API/AnalyserNode/getByteFrequencyData) describe the browser features.

### Alternative inputs

**Room microphone.** Select a physical input in the Home Assistant app's audio settings. The optional room input listens whenever active Sendspin and UDP audio are absent, including when playback has stopped. Disable the option to end capture. It uses the host's PulseAudio client and ignores monitor devices. Background noise and conversation can move the lights. Audio goes only to the local analyser. In a standalone container you must expose an authorised PulseAudio source to use this option.

**Local PCM bridge.** Enable UDP and enter the exact sender IPv4 address. Only one sender is accepted. Send unicast raw signed 16-bit little-endian PCM, mono, 48 kHz, with no header to port **4972** on the SpinFX machine. Recommended packet size is 960 bytes every 10 ms. The receiver accepts even payload lengths of 2 to 3840 bytes. Keep this local. IP filtering does not authenticate or encrypt UDP. Never expose this port to the internet.

For example, to test a local recording you own using FFmpeg on the approved sender, replace the destination IP with the SpinFX address.

```sh
ffmpeg -re -i room-test.wav -vn -ac 1 -ar 48000 -f s16le 'udp://192.0.2.10:4972?pkt_size=960'
```

The command only feeds the light analyser. Use a real-time PCM split from your playback system for live use. This input has no shared speaker clock, retransmission or metadata. WLED Audio Sync packets contain processed features, so they cannot be used as raw PCM.

### Timing and diagnostics

- A timed Sendspin stream has first priority. Direct Bluetooth follows those players when Music Assistant is not requesting it. A one-second guard after the last delivered block prevents microphone or UDP takeovers during short dropouts. UDP has the same priority over the microphone.
- The [Sendspin client](https://pypi.org/project/aiosendspin/14.0.2/) negotiates 16-bit mono FLAC or PCM at 48 or 44.1 kHz, combines partial frames and schedules 60 analysis blocks per second against the synchronised clock. Visual offset applies only to this input. The delay reported by the server is separate and retained on the player.
- Server audio is buffered in memory, up to 36 seconds. The receiver drops blocks older than their useful interval, clears invalidated data after seeks or stream changes, and retries lost connections. Metadata is optional. Audio callbacks carry mono float32 arrays plus the actual sample rate.
- Connected but silent usually means the group is idle, another player is selected, the client needs approval or the clocks are still converging. Rising drop counts suggest a late stream, a large negative offset or host scheduling stalls. Decode errors indicate damaged or unsupported audio packets. If discovery keeps failing, specify the address explicitly.
- The regular Sendspin player uses a receive-only guest connection. The Bluetooth source pairs separately. A guest session lacks verified pairing. Use the local server you trust. The persistent player identity and connection data stay inside the app's private data folder. Keep backups private.

## Feedback and licence

Report beta issues through the GitHub repository's Issues tab if available. Include the SpinFX version, host architecture, audio route, output type, effect and steps to reproduce. Remove private details from screenshots and logs. Keep backups and pairing codes private.

SpinFX is distributed under the GNU General Public License version 3. The repository includes LICENSE.txt and spinfx/NOTICE.md with project, ToothSpin and font credits.
