# SpinFX 1.5.0-beta.3 · Community beta

SpinFX turns one audio feed into independent looks for WLED strips, matrices and compatible Govee LAN lights. Start with one controller and a familiar track. Leave the output stopped while you preview.

**New in 1.5.0-beta.3** · Check **Studio → Look** for colour warnings, an effect palette and activity bars for each enabled after-effect. See [Check your colours and overlays](#check-your-colours-and-overlays).

**In 1.5.0-beta.2** · Start in **Studio → Sound mix** for the nine inputs or **Creator → select a layer → Sound** for a separate mix on each layer. Under **Audio → Connection guide**, choose an app or device to see its steps. For timing and source labels open **Live**.

## Community beta installation

On Home Assistant OS, open **Settings → Apps → Install app → ⋮ → Repositories**. Add `https://github.com/Him-696/SpinFX` and select **SpinFX** under **SpinFX community beta**. Choose **Install**, then **Start → Open Web UI**. The host builds the image locally and needs internet access. Automatic start is off by default.

Already running SpinFX? Update the existing app as described below. If moving from a local installation, see **Switching installations** first. Two copies will compete for the same port.

## Update an existing app

1. Save any open drafts and end live shows. Create a Home Assistant backup that includes **SpinFX and its data**. Keep a copy outside the host. Record your output layout, player group and timing offsets. Stop the outputs if you want them to stay off when the app restarts.
2. **Keep your current repository and branch.** Update the app you already have, whether you installed 1.3.0 from `main`, 1.4.0 from `candidate-1.4.0` or a previous 1.5.0 beta on either branch. Adding a second repository or switching branches creates a separate installation with its own data.
3. Open [Settings → System → Updates](https://my.home-assistant.io/redirect/updates/). Use **Check for updates** if needed. Confirm that the existing SpinFX app offers **1.5.0-beta.3**, then choose **Update**. Allow time for a local build and a brief interruption while the player reconnects.
4. Open the app and check the version beside the logo. Confirm the selected audio input, player group, presets, strip ranges, brightness and enabled outputs. Test one output at low brightness, including a track change.

**Marketplace users.** The slider and preview fixes are part of the **SpinFX** lighting app. **SpinFX Companion** adds Home Assistant entities and has its own update. You can recall a saved mix through the Companion preset selector. If you installed the app manually as a local ZIP, update that installation manually.

**Rollback.** Stop the beta and restore the pre-update Home Assistant backup including app data. Older versions may be unable to read settings saved by the beta.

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

## Where the music goes

Start with the strip stopped. Choose a source in **Audio**, then open **Live**. The five meters above the mixer tell you what the input is actually delivering. The numbers on the first three meters count events. The colour bars show the latest pulse fading. Each meter names its own source, so Sendspin beat markers and a locally calculated spectrum can appear together.

| Signal | What it measures | Try all five in Studio |
| --- | --- | --- |
| Beat | A regular musical pulse. A bass note can last several beats. | Launch a beam, alternating ends on successive beats. |
| Downbeat | The first beat of a bar. A four-beat estimate can land on the wrong beat, especially after a break or in other time signatures. | Light the next island. |
| Transient | A sudden attack such as a clap. It can fall between beats. | Scatter glitter. |
| Spectrum | Sixteen frequency bands from low to high. The spectrum centre is a single control that rises as sound shifts towards the high bands. | Shift the colours along a gradient. |
| Loudness | The overall sound level. Local audio uses a level estimate. Browser-tab input uses the supplied bands. | Vary intensity through modulation slot 1. |

**Live → Try all five in Studio → Build preview** edits only the selected draft. It sets three layer triggers, selects **Spectrum** with **Colour blend** at **76%** and assigns Loudness to the first modulation slot. Save any previous draft you want to keep. For a clear test use **Energy**, a gradient and all sound bands. Fixed-colour shapes may ignore the palette. Check the preview before pressing **Apply look**. With an output already running, Apply changes that output. **Save preset** keeps the design for later. No demo music plays.

For server markers use **Live → Sendspin settings** or **Audio → Input routing**. Enable **Sendspin receiver** and **Sendspin music timing**, then save. This reconnects the player. Play audio to a Sendspin group that includes SpinFX. The server may supply only some signals. A downbeat arrives as a flag on a beat. The local detector needs several regular beats before it can estimate a four-beat bar. Waiting means there is no usable signal yet. A high tempo confidence indicates a regular beat. Bar alignment can still be wrong. Strict Creator triggers can wait for real server events instead.

### Choose the sound for one effect

Open **Studio → Sound mix**. All 100 built-in effects accept any non-empty combination of the nine inputs. Tap the names in **Frequency bands** and **Music signals**. The small bars show incoming levels even when an input is off. **Mix peak** shows the strongest resulting lane. Your music playback volume stays the same.

- **Solo** lets you hear a track while watching what one input does to the lights. Tap Solo again to go back. To build a two-input mix, tap Solo next to Bass and then tap Beat. The selection becomes Bass + Beat.
- **4 bands** selects Kick, Bass, Mids and Treble. In that starting mode, tapping one of those four isolates it. Tapping a music signal adds it to the four. **All 9** includes every input. Tap names to remove or add individual inputs.
- **Gain** sets the visual response from 0× to 3×. A value of 0× silences that input. Lower sustained signals such as Loudness if they hide the pulses. At high levels simultaneous signals are softened to leave some headroom. With all nine on, small changes in a single band can still be hard to see.
- **Beat** emphasises a regular pulse, **Downbeat** the start of a bar and **Transient** sharp attacks. **Spectrum** uses the distribution of energy over 16 bins. **Loudness** follows overall level. The last two are broadband and can respond to sounds outside any selected frequency ranges. To isolate a kick, choose just Kick.
- **Reset mix** restores the four original bands, all nine gains to 1× and the original band roles on effects with role controls. Previous presets open with their existing band choices, gains and layer routing. Choose **Apply look** to update the selected output. Use **Save preset** to keep different combinations for the same effect.

For a quick test on Energy, solo Downbeat. Check **Live → Music signals** for incoming or estimated bar starts. If no bar has been identified, the meter can stay still. Try Beat and then add Bass at 0.6×. For a matrix, try Spectrum and Transient. After-effects and modulation slots have separate trigger settings.

### Check your colours and overlays

1. Choose the output you intend to edit. In **Studio → Look**, select a palette and switch **Dynamic palettes → Off** to see the original colours. **Spectrum** in the palette picker is a colour set. **Spectrum** under Dynamic palettes changes colours in response to 16 frequency bands. Switching off this mode leaves the five after-effects alone.
2. For colour movement inside your gradient, enable a dynamic mode and tick **Keep my colours**. With this unticked the mode can introduce other hues. **Colour blend** sets the maximum influence. **Glide** smooths changes over time. The **Effect palette** strip shows the colours passed to the effect. Fixed-colour layers, white-only output, saturation and finishing settings can still change the result.
3. **Live → Try all five in Studio** prepares a draft with Spectrum at 76%, three triggered layers and Loudness modulation. If you only want the layers, turn off Dynamic palettes and remove the first modulation in Advanced if you do not need it.
4. Play audio, resume a paused preview and enable one layer at a time. Try **Bass chase → Beat** at 60%. Check **Live → Music signals** if the trigger stays quiet. Each layer’s short bar shows how much light it adds before blending. A bright base effect can hide an active layer. Try reducing the effect’s **Intensity**. A zero blend mutes a layer, and glitter in gaps needs a mask with gaps. On split outputs the meters follow the first strip.
5. Choose **Apply look** to update the selected output. **Save preset** stores a reusable copy. A stopped output stays stopped. Start it when ready to test the physical lights. Save open edits before reloading.

### Build your own response

- In **Studio → Look → After-effects**, toggle Glitter, Bass chase, Voice trail, Islands or Full-width pulse. Choose the trigger for each active layer and move its own blend slider. Stack them or switch one off without losing the other four. Start with the beam on Beat at 55% and glitter on Transient at 30%. A bright white effect leaves little space for overlays. Reduce the base intensity first.
- **Voice trail** defaults to mids. Guitars and pianos can move it too. **Full-width pulse** adds a temporary wash. To restore the full base strip permanently, use **Layer timing & masks → Reset mask**. This leaves the five overlays alone.
- **Studio → Look → Dynamic palettes** changes colour with the balance between bass and treble, the strongest frequency, the spectrum or low-end energy. Set **Colour blend** to control the amount and **Glide** to soften jumps. **Keep my colours** limits the shift to your own gradient. Band restrictions use the local filtered mix so muted bands stay muted.
- **Advanced** shows up to ten groups, depending on the effect. Use the visible grid on a phone or tablet and the side menu on a wide screen. Each number counts controls, or colour stops in the gradient editor. Search across groups, jump straight to **Live colour** or **Musical modulation**, or tap **↑ Groups** to come back. The section called **Lit sections & glitter** contains the detailed controls for every overlay.
- In **Creator**, select a layer and open **Sound**. Tap any combination of the same nine inputs to control the layer’s response. Each layer can have a different selection. **All nine** selects every input. **Studio mix** follows the main mix. **Spectrum centre** follows how high or low the sound is, while **Spectrum** follows energy across the bins.
- **Trigger** sets when movement starts. **On hit** checks each selected source for a sudden rise. A beat can start another beam over a sustained bass note. **Follow level** tracks continuous changes. **Beat**, **Downbeat** and **Transient** launch the animation when the selected sound also clears the threshold. **Stay dark** requires the matching server marker. Local bar estimates need a steady pulse and can mistake the first beat of a bar.
- Start with **Twin rails**. Select the bass beam and tap **Beat**. Select the treble glitter and tap **Transient**. Solo each layer with **S**. Try a third layer on **Downbeat** alone by choosing **Studio mix**, then **Downbeat**. Choose **Save effect** and **Open in Studio**.
- A layer with its own input selection can respond even when its inputs are deselected in Studio. Studio gains still apply. Turn down the matching gain or mute the layer with **M**. For a change confined to one layer, use its **Sensitivity** and **Threshold**. Older named layers retain their Studio routing until you pick an independent selection.

### Perform with saved looks

Open **Live** and select a WLED direct output. Preview works while the output is stopped. Choose **A / B** to crossfade the current saved look, starter designs or saved presets. The queue uses saved versions. Save edits in Studio before loading them. Split outputs mix only the first Studio strip. Other strips keep playing their own looks.

**Playlist** runs two to twelve looks in order. Set a length in seconds, beats or bars and a fade up to five seconds. Silence pauses the clock and a missing beat or bar holds the look. **Automatic DJ** changes the lighting only. After the chosen minimum number of beats, it looks for a downbeat or a rise or drop in energy on a beat. After eight additional beats it can move on without a strong change. This does not change songs or analyse a whole track in advance.

Use the colour rule to keep the current palette, let each design choose its own or shift with the audio. Intensity scales the designs. Brightness and wiring stay with the selected output. Optional adaptive performance can lower a target above 30 fps to 30 during sustained render load. It returns to the target after a sustained recovery. Network delays can still cause stutter.

**Save set** stores up to 20 set definitions per output in this browser. Presets remain in SpinFX. Deleting one can break a set referencing it. **Run on output** needs an enabled WLED direct output. The show runs on the host when you close the tab. **End show** returns to the saved look. Stopping the output or restarting SpinFX ends the live session. Govee LAN lamps do not run the Live mixer.

### Mapping and other devices

**Connect → LED mapping** opens **Outputs → Pixel map**. For a single WLED strip or matrix, use Swap to exchange addresses, Wire in order to trace wiring or Gap to leave a logical cell dark. Import a WLED JSON map or paste a one-based sequence. For example, `3,2,-,1` corresponds to WLED JSON `{"map":[2,1,-1,0]}`. Undo and redo affect the draft. Check the addresses before saving the output. Apply a custom map in one place only. Split strips have their own range editor.

**Connect → WLED audio bridge** sends sound analysis for a native WLED effect. Choose one controller and save its address. Enable AudioReactive receive on port 11988 in a compatible WLED build and select a native audio effect at low brightness. Reserve the controller under WLED native effects. Stop any other Audio Sync sender to this device before you start the bridge. SpinFX sends AudioSync v2 packets directly to that address using Sendspin spectrum when available, or local analysis. WLED controls brightness and colours. A packet count only confirms sends. Stop the bridge and release the reservation to return to direct mode, then start the output when ready. This is experimental. No separate bridge daemon is installed.

**Connect → Hue Entertainment** explains the separate Music Assistant route. Hue renders separately and cannot display SpinFX designs in this build. **Connect → Sendspin Python CLI** prepares example commands for a computer with a supported audio input. Check the selected device and destination first. The helper cannot install software or execute commands remotely. AriaCast, the Music Assistant plugins and the CLI remain external.

SpinFX uses the host network to find players and reach lights, host audio for optional microphone capture and the system D-Bus for the optional Bluetooth receiver. Keep these on a trusted local network. For ToothSpin, use a Bluetooth Classic adapter on the host that supports media audio.

Check **Diagnostics** and watch the lights during real track changes. A high average frame rate can hide occasional long gaps.

## Different effects on different lights

### One look per controller

Use **Outputs → Add output** for each separate controller, up to eight in total. Use each address once. Select the controller at the top of Studio, choose an effect or preset, then apply it. Repeat for each controller. Each output keeps its own look, input selection and brightness. **Start output** controls only the selected controller.

### Several strips on one WLED controller

Use one output for the whole controller. Look up the LED count and order in WLED first. SpinFX counts from 1 across all the controller’s LEDs. A strip can be a physical run or just part of a longer run.

1. In **Outputs**, select the WLED controller. Enter its total LED count and set **Rows** to 1. Release any WLED native reservation. Leave **Advanced output settings → Strip ranges** empty.
2. Under **Strip effects**, select **Split into strips**. This starts with two equal runs. **Add strip** fills the largest gap or splits the longest run. **Divide evenly** redistributes all LEDs across the current strips and keeps each direction. You can use two to eight strips.
3. Set **Start LED** and **End LED** for each run. Both endpoints count. **Reverse** swaps them. The diagram shows numbered runs and direction. Gaps stay dark. Overlaps or endpoints beyond the LED count prevent saving.
4. Strip 1 follows Studio, including presets and Creator designs. For each other strip, search the built-in LED strip effects. Choose any of the nine inputs for each strip. Tap **Solo** followed by an input to isolate it, or **All 9** for the full set. Each strip keeps its own selection.
5. Select **Save output**. A layout change stops this controller. Review **Studio → Auto** or **Output layout** to see the assembled strip before starting it again. A virtual preview layout shows only the Studio look.

For example, on a 180-LED controller try this arrangement.

| Strip | Start LED | End LED | Effect | Bands |
|---|---:|---:|---|---|
| 1 | 1 | 60 | Energy in Studio | Kick and Bass |
| 2 | 120 | 61 | Aftershock | Mids |
| 3 | 121 | 180 | Wet Ink | Treble |

Strip 2 runs backwards. The three effects share the controller’s palette, brightness, gains and common styling. Studio’s input switches and the output mixer’s input buttons change strip 1. Its effect roles and preview band meters also refer to strip 1. A gain of zero silences that input on every strip sharing the controller. Use **Edit strips** in Studio to adjust the remaining strips.

**Remove** on an extra strip leaves a dark gap. Use **Divide evenly** to fill it. **Use one effect** returns to a single look after saving. Before saving, **Restore split** recovers the draft. Save a single look before reserving WLED native mode. Strip effects require a single row of WLED pixels. Govee LAN controls the whole light in one colour.

## Connect Home Assistant controls

Install the [optional Companion](https://github.com/Him-696/SpinFX-Companion) on Home Assistant 2026.11.0 or later after the SpinFX app is running. Add **SpinFX Companion** in **Settings → Devices & services**. Keep the default local address. Check the **Running app version** sensor in Companion 1.5.0 or later to see the lighting app version.

To trigger a custom mix from a dashboard, choose the inputs in SpinFX and save a preset. Then choose that preset using the output’s **Preset** selector in Home Assistant. For split strips, the selector changes the look on strip 1 and preserves each strip’s assigned inputs. Gains, palette and brightness are shared by the controller. For separate switches, create separate controller outputs.

## Connections and music timing

- **Find the right input.** Choose **Audio → Connection guide → Audio in**. Tap a button under **Apps & speakers**, **Devices** or **Audio inputs**. Spotify, TIDAL, YouTube, Sonos, Shield, Phone, PC / Mac and Local PCM each open their own instructions in place. These buttons show setup steps and checks. They do not sign you in or start playback. Choose **Lights** for the four controller routes. Open **Live** for the music signals. Some routes require a separate Music Assistant plugin. The guide never installs a plugin or changes an account.
- **Make one movement tell you where the bar starts.** In **Audio → Input routing**, enable **Sendspin music timing** and save. The player reconnects. Open **Creator → Designs → Barline express** for a strip or **Orbital bloom** for a matrix. In **Sound**, use **Stay dark** to require a real marker or **Follow local hits** for tracks without one. Existing strict layers still require the server. Local estimates are available when fallback is allowed.
- **Use real sections of your strip.** Try **Outputs → WLED inspector** to check the live sender, overrides and segment layout. Confirm the mapping and select up to eight simple, separate segments to build an editable Creator draft. The inspector reads WLED once. It never changes controller settings.
- **Let WLED run its own effects.** In **Outputs → WLED native effects**, reserve a saved WLED controller to stop direct frames. Choose the experimental SpinFX bridge or a separate sender such as the Music Assistant plugin. Releasing the reservation leaves that output stopped. Other controllers can continue.
- **Move the colours with the music.** Open **Advanced → Motion & modulation → Live colour**, or search for **Colour follows sound**. Try Ratio with 60% blend and 200 ms glide. Turn on **Keep my colours** to stay within your gradient. Each output uses its own mix. Solid-colour layers can ignore changes to the gradient.
- **Check a slow track change.** Open **Diagnostics → Stream changes**. Compare the wait for the first decoded block with the wait for fresh audio after an end or clear event. These readings begin at the receiver. They cannot measure the entire time between tapping Next and hearing the speaker.

**Use audio you have permission to visualise.** SpinFX has no Spotify sign-in or Connect destination. Music Assistant can manage Spotify speaker playback separately. Choose a playback-only group for that purpose. The preview can still analyse incoming audio even with the LEDs stopped.

## Build a custom effect

**How to use Creator** opens at the bottom of the page. Choose **How to** beside the title to jump there. Follow the Twin rails example, check the five layer controls or open the tips for a dark preview and applying a look. **Back to editor** returns to your selected layer and keeps your draft.

1. Open **Creator** and choose a template. Try **Twin rails** for a strip or **Echo pool** for a matrix. Mute all but one layer, then bring each one back as you listen.
2. Combine up to **eight layers**. Give a beam **Kick → On hit** and a bar **Mids → Follow level**. Narrow the bar’s range to keep the beam visible. Use **Undo** to step back.
3. Name the design and choose **Save effect**. It appears in **LED strip** or **Matrix** and in **Presets**. Give a variation another name to keep both versions.
4. Choose **Open in Studio** and preview it against your music. **Apply look** updates the selected output. To change the design later, choose **Look → Edit layers in Creator**.

## Split the music across outputs

In **Outputs → Output mixer**, try **Split bands**. With two outputs, the first gets kick and bass and the second gets mids and treble. **Reverse split** swaps them. In each row, select any of the nine inputs. For a single input, tap **Solo**, then its name. Adjust gains and brightness per row. If a movement loses its source, **Follow bands** assigns active roles or linked layers to the selected bands. Layers with their own nine-input choices keep those choices.

Review the changes and choose **Apply mix**. Enabled outputs update together. Stopped outputs stay stopped. **Discard** cancels pending mixer edits. A separate Studio draft can overwrite the mix if you apply that draft later.

## Tune one look

The built-in library has 86 strip and 14 matrix effects. Search for a movement such as `beam` or `glitter`, or tap a heart to collect **Favourites** in this browser.

- **Studio → Sound mix** selects the inputs that reach this effect. On 72 built-in designs, **Band roles** sets what each band moves. In **Crossfire**, assign **Return beam** to **Kick** to fire both beams together. **Restore roles** restores the original assignments. **Reset mix** restores the four bands and returns all nine gains to 100%.
- **Look → Palette** offers 52 palettes. Try **Cinema → Neon Noir** with Crossfire or **Nature → Amazon Rain** with Seed Bank. **Edit gradient** allows 2–24 colour stops.
- **Advanced → Lit sections & glitter** shapes the gaps. Try Glitter over Energy. Set **Lit width** to 35% and **Where to sparkle** to **In the gaps**. **Reset mask** restores the full base width.
- **Advanced → Reset all advanced settings** asks for confirmation. **Reset draft** restores effect controls, lit sections, all five after-effects, sound and EQ, motion, finish, styling and gradient stops. It keeps band roles, mix, five palette colours, brightness, Creator layers, hardware and saved presets. Compare **Saved** and **Draft**. Choose **Undo reset** before applying to restore the previous controls.

## Save and reuse

Choose **Save preset**, enter a name and decide whether to **Include brightness**. Use **Studio → Presets** to find, rename, duplicate or delete saved looks. Opening a preset loads a draft for the selected output and leaves its address and wiring alone. Presets and Creator effects share 60 saved slots. The preset keeps the input choices, gains and Creator layer settings. A split-strip layout keeps its own routing, so check each strip after recalling a look. Save any drafts you need before reloading. Back up the app and its data to protect the library.

## Bluetooth audio

In the Home Assistant app, open **Audio → ToothSpin**, enable **Bluetooth receiver** and choose **Pair a device**. Select the displayed receiver as your device’s Bluetooth media output. Confirm matching numbers on both screens. Pairing stays closed until requested.

Direct Bluetooth drives the lights without playing through a speaker. For speaker playback, pair **SpinFX Bluetooth** in Music Assistant 2.11+ if prompted. Select a speaker group that includes SpinFX, then **Live sources → SpinFX Bluetooth**. Leave **Silent player** off unless you want a separate lights-only destination.

## Playback checks

- If **nothing moves**, check the live meters in **Audio**, the selected output, its enabled state and the bands and gains in **Sound mix**. A preview can run while the output is stopped.
- If **WLED stutters**, play a track and open **Diagnostics → Controller latency**. A warning requires two consecutive sets of slow replies. Follow **How to fix uneven movement**. A ping measures network round-trip time. Missing replies are inconclusive.
- If **WLED changes scene between songs**, go to **Outputs → Advanced output settings → Playback** and try **Release after silence** at 5,000 ms. This also delays release after playback stops.
- **Closing Studio** leaves the engine running. Enabled outputs can resume after a restart. Use **Stop output** to leave a device stopped.

## Update notifications

Home Assistant checks the SpinFX app repository automatically. A newer app version appears in [Settings → System → Updates](https://my.home-assistant.io/redirect/updates/). To refresh now, open the menu there and select **Check for updates**. Keep your existing repository and branch to update in place. The test branch and the regular branch have separate installations. A ZIP copied into local apps does not track GitHub automatically.

**Want a message under Notifications too?** [Import the SpinFX update blueprint](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FHim-696%2FSpinFX%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fspinfx_updates.yaml) · [View the YAML](https://github.com/Him-696/SpinFX/blob/main/blueprints/automation/spinfx_updates.yaml)

1. Select **Import blueprint**. In **Settings → Automations & scenes → Blueprints**, select **SpinFX update notifications** to open the automation editor. If the import link does not open, paste the YAML page link into **Import blueprint** on that screen.
2. Search for **SpinFX** in the update picker. Select the app, the optional Marketplace Companion, or both. Save the automation. The app works without Companion.
3. To show an update that was already pending when you created the automation, open its menu and choose **Run actions**. If everything is current, it stays quiet.

The notice shows the installed and available versions and links to the updates page. A newer release replaces the older notice for that item. Installing or skipping clears it. Home Assistant checks pending updates again at startup. The automation never installs software, sends phone messages or contacts GitHub.

## Switching installations

Home Assistant gives the repository app its own identity and data. Installing it alongside a local app creates a new installation. The same applies if the repository address or branch changes. Companion is a separate optional integration.

1. Save drafts, back up the existing app and data, and record controller settings, presets, offsets and group membership. Keep the old installation.
2. Stop the old copy and disable its automatic start. Both apps need local port 8876. Pause automations using SpinFX Companion because it connects to that same port.
3. Start the new copy, set up the outputs again and choose its new player in Music Assistant. Check one light before enabling other outputs.
4. To return to the previous installation, stop the new copy, disable its automatic start and restart the old one. Restore the original group, verify the lights, then restore your original startup and automation settings.

For later updates from this same repository, save drafts, back up the app and its data, update the existing installation and check playback afterwards.

## Music and speakers

The lights need audio samples. A media player's song title, volume and position alone cannot reveal drum hits. SpinFX receives Bluetooth media, timed audio from Music Assistant over Sendspin, local raw audio from one optional UDP sender, or the selected local microphone. The lighting analyser does not save recordings. Leave both optional inputs off unless you need them.

### Connect a Music Assistant group

1. If you have an existing Sendspin group after an in-place upgrade, start at step 5. When switching between separate installations, stop the old sender first.
2. Enable Sendspin and give the new player a recognisable name. If there is just one Music Assistant server, leave the address empty for local IPv4 discovery. Otherwise use the server's Sendspin address, usually `ws://<host>:8927/sendspin`. Avoid URLs containing passwords, query strings or tokens.
3. Check **Settings → Players** in Music Assistant. Fresh installations create a persistent receiver identity. An in-place update keeps the existing player. Identify the new player by its name and connection state. On a trusted home LAN, use **Connect unpaired** if prompted. The player accepts guest playback and optional timing signals. It does not provide a pairing-code UI or advertise the microphone to the server.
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

Select **Feedback** in SpinFX or [open a GitHub issue](https://github.com/Him-696/SpinFX/issues/new/choose). Include the SpinFX version, host architecture, audio route, output type, effect and steps to reproduce. Remove private details from screenshots and logs. Keep backups and pairing codes private.

SpinFX is distributed under the GNU General Public License version 3. See the [licence](https://github.com/Him-696/SpinFX/blob/main/LICENSE.txt) and [credits](https://github.com/Him-696/SpinFX/blob/main/spinfx/NOTICE.md) for LedFx, ToothSpin, WLED and the bundled fonts.
