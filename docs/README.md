# SpinFX 1.4.0 user manual

[Illustrated PDF](SpinFX-1.4.0-Manual.pdf) · [Downloadable offline HTML](SpinFX-1.4.0-Manual.html) · [Back to SpinFX](../README.md)

The offline edition includes live search, the full gallery and palette swatches. This text edition opens directly on GitHub.

1. [Your first light](#chapter-1)
2. [Installation & updates](#chapter-2)
3. [Studio](#chapter-3)
4. [Effect Creator](#chapter-4)
5. [Audio](#chapter-5)
6. [Advanced](#chapter-6)
7. [Outputs](#chapter-7)
8. [Diagnostics](#chapter-8)
9. [Control reference](#chapter-9)
10. [Effects index](#chapter-10)
11. [LED strip effects](#chapter-11)
12. [Matrix effects](#chapter-12)
13. [Palette book](#chapter-13)
14. [Glossary & credits](#chapter-14)

<a id="chapter-1"></a>

# Your first light

## What do you want the room to do?

Imagine a kick drum throwing a beam from one end of a strip to the other. As it fades, the vocal opens a second patch of light in the middle. A cymbal scatters a few bright pixels into the gaps. SpinFX lets you decide which sounds move which lights, then save the result for the next track.

You need three things for the full experience. A computer or Home Assistant host runs SpinFX. An input supplies audio you have permission to visualise. A compatible controller drives the lights. You can start with the first two and preview a design on screen.

| Your goal | Start here |
|---|---|
| See an effect before connecting lights | Open **Audio**, get the four meters moving and choose **Studio → Effects → Crossfire**. |
| Put a beam on every kick | Try **Crossfire** and its **Band roles**. For a single beam open **Creator**, choose **Light beam** and set **Kick** with **On hit**. |
| Leave space between movements | Choose **Advanced → Lit sections & glitter → Islands**. Set the **Background level** to zero. |
| Use several rooms | In **Outputs**, add one destination per controller. Use the mixer to give each one a different band or look. |
| Run two looks on one controller | In **Outputs → Strip effects**, choose **Split into strips**. Put the kick on the first run and choose a second effect for the vocals. |
| Use a scene from Home Assistant | Install **SpinFX Companion** and add a preset selector for each controller. See the installation chapter. |
| Follow the music with a panel | Set total pixels and rows in **Outputs**. Try a **Matrix** effect. Check the direction of the second row before tuning the effect. |
| Stop a scene appearing between songs | Read **Track changes** in this chapter, then check **Diagnostics → Stream changes**. |
| Look up one control | Use the manual’s search, your PDF reader’s Find command or the **Find a control** box inside Advanced. |

## First light in five steps

1. Choose a short piece of audio you can use. Include a quiet moment and a clear beat. Start with comfortable room lighting and modest brightness. Avoid rapid, high-contrast flashes around people sensitive to them.
2. Choose one input. With Music Assistant, put the SpinFX player into the same compatible group as the intended speakers. Play the audio and check the meters in **Audio**. If they stay still, work on the input first.
3. Keep physical output stopped. In **Studio**, choose **Crossfire** on a strip or **Equalizer** on a panel. Compare **Trail** with **Pixels**. The preview uses the incoming sound. Artwork in this book shows the design, not a measurement from your LEDs.
4. In **Outputs**, save the real controller, layout and channel profile. With WLED check the LED count against the controller. Leave its electrical limits enabled. For Govee use a supported device with LAN Control and expect a single colour across the light.
5. In **Studio**, check the output name, set a low brightness and choose **Apply look**. Choose **Start output**. If the output was already running, applying changes takes effect immediately. Save the look as a preset before experimenting further.

## Know what you are changing

| Action | What it affects | How to go back |
|---|---|---|
| Preview a draft | Current editor and its meters | Discard the draft, or compare it with Saved in Advanced. |
| Save a preset or design | Library on this SpinFX installation | Keep the old version under a different name before replacing it. |
| Apply a look | Selected output, including a running strip | Load a previous preset and apply it again. |
| Save Audio | Shared input and analysis on this host | Record previous values first. Recheck every active output after changing them. |
| Save controller settings | The selected destination | Check whether it has stopped. Restore its address, profile and mapping before restarting. |
| Stop output | Delivery to that controller | WLED can return to its own scene. Govee can hold the last colour. Use the device controls if you want it off. |
| Stop SpinFX | All its streams, inputs and hosting | Reopen the app and check saved output states. Stopping a light alone leaves the analyser running. |

## Track changes

Three separate clocks matter. The music provider supplies the next track, SpinFX receives fresh audio and WLED waits for incoming frames. A healthy frame rate during playback says little about the silence between two tracks.

1. Open **Diagnostics → Stream changes**. Compare several transitions with the same source and speaker group. Note whether the wait is before the first block or after the previous end or clear event.
2. Check **Outputs → Advanced output settings → Playback → Release after silence**. The new-output default is **1,150 ms**. For a player that regularly takes several seconds, try **5,000 ms**. If the gap is longer, test **10,000 ms**. Save and restart that output if needed.
3. Repeat the same transition. A longer hold keeps the sender active while the pattern may fade to black. It also delays WLED taking over after a deliberate stop in the music. It cannot accelerate the next track. Use the shortest hold that covers your typical gaps.
4. If a bright scene appears while blocks are still arriving, look for a second sender or unexpectedly long frame gaps. Check WLED’s live source and override state. Adjust timing only after the stream is stable.

**A useful test** is to leave the look unchanged, repeat the same passage and change one setting at a time. Note the track position, input source and controller. This makes a 50 ms delay easier to distinguish from a long visual trail.


<a id="chapter-2"></a>

# Installation & updates

## Choose the host

**Home Assistant OS** is the main edition. It runs the lighting engine where it can keep receiving music even when a phone locks. Use the desktop preview to run a separate instance on a computer. A desktop profile has its own player identity, presets and output settings. Pick one sender for each controller.

| Platform | What runs there | What to expect |
|---|---|---|
| Home Assistant OS on amd64 or aarch64 | Community app with Studio inside Home Assistant | Primary beta. Music Assistant is separate. Bluetooth hosting depends on the host adapter and audio services. |
| Linux x86-64 | Local server and browser | Source preview. Tested with the runtime already installed. Optional host microphone needs compatible audio utilities. |
| Windows x64 | Local server and browser | Source preview with a command launcher. Native validation is pending. |
| macOS | Local server and browser | Experimental source preview. Hardware, OS and Python must have compatible dependency packages. Native validation is pending. |
| iPhone, iPad or Android | Control the Home Assistant edition from its web interface | No always-on mobile capture app. For a phone as a source, see **Audio**. Audio from a shared browser tab depends on the sharing session. |

## Install the community app

Use Home Assistant OS with **Settings → Apps** available. Installation through a community repository adds the app to that installation’s catalogue. A ZIP downloaded from GitHub is useful for inspection, but the repository field expects the web address of the repository. Community repositories are maintained independently.

1. Open the SpinFX project on GitHub. Copy the address of its main repository page. Omit file paths, release downloads, branch paths and query strings.
2. In Home Assistant go to **Settings → Apps → Install app**. Open the three-dot menu and select **Repositories**. Paste the address, choose **Add**, then close the dialogue.
3. Find **SpinFX**. Confirm the publisher and version, then select **Install**. This beta builds on the host. It needs internet access to fetch the base image and packages. Consult the app log if the build stops.
4. Choose **Start** and **Open Web UI**. Use **Show in sidebar** if you want a shortcut. Automatic startup is an opt-in choice. Enable it after testing a restart with your intended output states.
5. On a new Home Assistant installation the main **Sendspin receiver** is enabled. The player is called **SpinFX**. The server address is initially blank for discovery. Optional Bluetooth, microphone, UDP and lights-only routes start off. Rename your player if there is already a SpinFX on the network.

### What the app can access

The Home Assistant package requests the host network, system D-Bus and audio. The local network supports discovery and delivery to players and controllers. Audio services and D-Bus support sources such as the host microphone and optional ToothSpin. Leaving an input off stops that route. It does not remove the app’s declared permissions. Review the package and the permission prompts before installing.

Enter Studio through Home Assistant’s authenticated interface. Keep the local service on the host. Do not forward its ports to the internet. Close pairing after use. A speaker-only music group should omit SpinFX if you do not want the app to receive or analyse that audio.

### Moving from a local Home Assistant build

A local app and a GitHub repository app have separate identities and private data. Even if both display **1.4.0**, adding the repository does not migrate the local installation’s presets. The two copies also use the same local port.

1. Save unfinished work. Record the selected player, names, output profiles, LED counts, zones, offsets, brightness limits and hold times. Back up the current app **including its data** and verify that the backup finished.
2. For an established system, staying on the working local copy is a valid choice. If testing the repository edition, stop the local app and prevent it from starting automatically while the other copy is in use. Leave the previous copy installed.
3. Open the repository edition. Recreate the required setup and check the new player in Music Assistant. Start with a single low-brightness strip. Check any automation that sends commands to SpinFX before enabling it again.
4. To revert, stop the repository build and restore the old startup preferences. Restart the local copy. Check your original player, preset and controller before enabling outputs. Use the matching backup if you need to restore older app data.

If you use an earlier local integration, review the upgrade notes under **Control SpinFX from Home Assistant** before starting the repository app.

## Control SpinFX from Home Assistant

The optional [SpinFX Companion](https://github.com/Him-696/SpinFX-Companion) adds a device to Home Assistant. The device gives you a switch, a brightness slider, an effect picker and a preset picker for each configured output. You can use it in a dashboard, scene, script or automation. The SpinFX app still draws every frame. You can leave Studio closed.

### Install and connect

1. Use Home Assistant 2026.11.0 or later and start SpinFX 1.4.0 or later on the same host. Test one controller in Studio and save your changes first.
2. As a Home Assistant administrator, open the [companion in Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Him-696&repository=SpinFX-Companion&category=integration). If you prefer to use **Add from link**, enter `https://github.com/Him-696/SpinFX-Companion`. Connect GitHub if asked. Add the repository as an integration, install it and follow the restart prompt.
3. In **Settings → Devices & services**, select **Add integration → SpinFX Companion**. Keep `http://127.0.0.1:8876`. This is the local address on the Home Assistant machine even if you are holding a phone. The companion cannot connect to a desktop installation on a different computer.
4. Open the SpinFX device. With output stopped, set a modest brightness and reopen Studio to check the saved value. Start music and use the output switch to let SpinFX take over. A controller reserved for **WLED native effects** must be released in the app first.

### Put a different look in every room

In Studio, select a controller and save a preset. Choose whether to include brightness. Repeat with another controller. In the Home Assistant dashboard editor, add the preset selectors for both controllers, then add their switches. Changing the lounge preset leaves the bedroom alone. To recall both at once, add one **Select option** action per controller to a script. Enter each preset name exactly as shown and keep the activation switches separate if you want the choice to take effect only the next time someone starts the lights.

The effect selector offers compatible built-ins. Choosing one replaces a Creator design on the selected output. The preset selector can also recall a saved Creator design. With **Split into strips**, both selectors choose the look for strip 1. Strip assignments and extra effects stay in **Outputs**. A preset can still change settings shared across that controller, including the palette, gain and optional brightness.

### Read the state before making an automation

| Control or reading | How to use it |
|---|---|
| Output switch | Pauses or starts sending to this controller. WLED can resume a scene after a stop. Use the light’s own power control when it must stay dark. |
| Brightness | Sets 0–100% without toggling the output. Device ceilings and the master level still apply. |
| Effect, preset and current look | A custom design can leave **Effect** unknown. An edited look may have no matching preset. **Current look** still names the design. |
| Sender state and outgoing rate | Check whether the engine is sending, waiting or holding. The gap attribute measures packet dispatch. Measure the LEDs themselves to confirm physical refresh. |
| Controller latency and latency warning | WLED only. A warning requires two sustained windows. Wait for valid readings after startup. A missing sample does not prove a good connection. |
| Input source, connection, audio received and synchronisation | Use **Audio received** to follow playback. A player can stay connected and synchronised between tracks. |
| Enabled outputs | Shows how many controllers can send, including those waiting for music. Check the app itself if the entities go unavailable. |

For a practical warning, make an automation with the WLED **Latency warning** turning on for 30 seconds as its trigger. Choose your phone notification as the action. If it fires, compare the controller’s signal and radio channel with **Diagnostics → Longest gap**. A delayed response from the controller and a late frame leaving the host call for different fixes. Find two complete automation examples in the [companion guide](https://github.com/Him-696/SpinFX-Companion#automations).

### Updating an earlier local integration

Back up Home Assistant and save your Studio drafts. An earlier local integration uses the same `spinfx` domain. Keep a single copy and review its automations before switching. Update the app and companion separately. Reuse the existing entry if it connects. If Studio reports a changed project after a dashboard edit, copy any unsaved adjustments, reload and reapply them. This protects changes made by someone else.

## Install the desktop source preview

Extract **SpinFX-Desktop-1.4.0-Source.zip** into a writable folder. Keep the files together. Install 64-bit CPython 3.12 with pip and venv. Use a normal user account. The first launch needs internet access and a compatible prebuilt package for each dependency. The first run creates a private Python environment beside the launcher.

| Platform | Start from the extracted folder |
|---|---|
| Windows | Double-click `Start-SpinFX.cmd`. The launcher tries Python 3.12 through the Windows Python launcher, then checks Python on the path. |
| Linux | Run `sh start.sh` in a terminal. If the OS separates venv from Python, install the matching venv package first. |
| macOS | In Terminal run `sh Start-SpinFX.command`. Review the source and any OS warnings before running. Check the included README for the target macOS versions. |

1. Keep the terminal open. If no tab opens, use `http://127.0.0.1:8876/` on **that computer**. This loopback address on a phone leads back to the phone itself.
2. A new desktop profile starts with inputs and outputs off. In **Audio**, choose the source, name this player and save. Check the incoming meters before starting a light.
3. Keep the computer awake. Close a browser tab to leave a server-based receiver running. A shared tab is a separate case and must stay active. To stop completely, stop the outputs and use **Ctrl+C** in the terminal.

### Profiles, updates and recovery

The default profile is `.spinfx` under the user’s home directory. Close SpinFX before copying that folder for a backup. Keep it private. For another test profile use the launcher’s `--data-dir` option with a separate directory. The `--check` option verifies the runtime. Use `--no-browser` for a manual browser launch. `--use-current` is for an existing Python environment with all dependencies installed.

Keep the old application folder and a matching profile backup before switching versions. Put the new build in a separate folder and let it create its own environment. If setup reports a missing wheel, check 64-bit Python, OS and processor compatibility. If port 8876 is already occupied, check whether your first copy is still running. Avoid launching multiple senders.

### Updates and support

Save drafts and make a fresh backup before Home Assistant updates too. **Check for updates** refreshes the app catalogue. Review the changelog before installation and verify the player group, lights, timings and saved looks afterwards. When reverting from 1.4.0 to 1.2.0 restore the matching previous data. The older version cannot read all the newer saved fields. A copy of the source code alone cannot restore presets.


<a id="chapter-3"></a>

# Studio

## Start with one output

An **output** is one destination for the lights. A **look** is the effect and its settings. A **draft** is your working copy of the look. Use the output selector above Studio to choose which destination you are editing. The small settings icon beside it opens **Outputs** for that device.

For a first test, leave the lights stopped. Feed SpinFX a recording you have permission to use with a clear beat and quieter passages. Look for movement in the input meter. If you see **Waiting for sound**, open **Audio settings** and check the active source. Studio needs an actual input even when you are previewing.

1. Open **Effects → LED strip → Crossfire**. Watch the two beams move in opposite directions.
2. Open **Sound mix**. Leave **All sound** selected. In **Band roles**, set **Return beam** to **Kick**. The two beams now respond to the same low hits. Leave **Split lasers** on **Mids** and **Spark trails** on **Treble**.
3. Under **Look**, choose a palette with distinct colours and set **Brightness** low for the first physical test. Try **Pixels** to check how much of the strip stays dark between hits.
4. Choose **Save preset**, enter a name such as *Crossfire paired kicks*, then **Save**. This gives you a copy to come back to.
5. Check the output name again. Choose **Apply look**. If it was already running, the change goes live immediately. If it was stopped, choose **Start output** when ready. A controller address must be saved in **Outputs** first.

### Which button changes the lights?

| Control | What happens |
|---|---|
| **Discard draft** | Restores the selected output’s last applied look in the editor. You lose all changes since then, including Advanced edits. |
| **Save preset** | Opens the naming controls in Presets. Saving stores a reusable copy. The output keeps its current look. |
| **Apply look** | Saves the draft to the selected output. Other outputs keep their own settings. |
| **Start output** | Enables the saved look. If there is an outstanding draft, apply or discard it first. Enabled lights can still be dark while waiting for input. |
| **Stop output** | Stops sending to this controller. WLED can return to its own scene after its timeout. A Govee lamp can retain its last colour. Music continues. |
| **WLED native** | WLED has control of this destination. Use Outputs to release that reservation before starting SpinFX here. |

The server runs the lighting. Closing Studio usually leaves a running output active. If this browser is supplying shared audio, closing the sharing page ends that input. Before changing outputs, save any experiment you want to keep. If another screen edits the configuration, **Reload** fetches its changes and discards this tab’s drafts. Record any unsaved values first.

An **Effect library updated** message after an upgrade deserves a look before restarting lights. Check the affected outputs, replacement effects and any backup details in the notice. **Dismiss** closes the message. Verify the replacement in Preview before enabling a paused output.

## Read the preview

**Trail** shows successive frames, with the newest at the bottom. A moving point draws a diagonal. A wide solid block means many neighbouring LEDs stay on. **Pixels** shows the current arrangement. **Ring** bends a strip into a circle on screen. Look at the join between the first and last pixel before installing a loop. **Pause preview** freezes the view while audio and the physical output continue. Use **Expand preview** for a closer look.

| Preview layout | Use it for |
|---|---|
| **Auto** | Follows the destination. When a Matrix design meets a single row, Auto can show it on a virtual 32 × 16 panel. |
| **Output layout** | Checks the effect on the configured geometry. A panel effect on one row can look very different. |
| **Strip · 180** | Tries the same look across 180 virtual pixels. |
| **2D · 32 × 16**, **16 × 16**, **64 × 32**, **16 × 32** | Compares a landscape, square, wide or portrait arrangement without changing device settings. |

Virtual layouts leave the hardware configuration alone. They remove device mapping, rotation and alternate-row wiring from the simulation. The screen also compensates for dim light so you can see the pattern. Use the actual lights to judge brightness and wiring. For a Govee destination, the **whole-light preview** swatch is the useful guide to what the lamp can reproduce.

## Find an effect and shape its look

Choose **LED strip**, **Matrix** or **Favourites**. The built-in collection has 86 strip effects and 14 matrix effects. Saved Creator designs join the relevant collection. Tap the heart on a card or beside the current name to keep it in Favourites. Hearts and recent choices belong to this browser. Presets live on the SpinFX server.

Search by name or movement. Try *beam* or *glitter*. Clear the search if an effect appears to be missing. **Featured** uses the curated order, **A–Z** sorts by name and **Recent** brings recent choices forward. The previous and next arrows step through the filtered results and wrap at the ends. On a keyboard, use **/** for search and the left and right arrows to browse when focus is outside a control.

Selecting a different built-in effect resets its individual effect controls and role assignments. Shared controls such as colour and sound mix can carry over. A saved design opens its stored look. For a layered design, **Edit layers in Creator** lets you change the construction itself.

### Look controls

| Control | Starting point and practical use |
|---|---|
| **Reacts to** | Opens Sound mix. Check this first if an effect responds to only one part of a track. |
| **Palette** | Choose from the colour collections or edit the five swatches individually. Try a dark-to-light sequence to make a moving head easier to follow. Selecting a named palette replaces custom gradient stops. |
| **Reverse palette** | Reverses the colour sequence. A custom gradient is reflected along its length. |
| **Rotate colours** | Moves the last colour to the front. Useful when one part of the effect needs a different lead colour. |
| **Shuffle colours** | Rearranges the current colours. Save the result if you like it. |
| **Edit gradient** | Opens the detailed editor for 2–24 stops. Use uneven spacing to hold one colour for longer. An existing gradient shows a ramp and a stop count. |
| **Lit sections & glitter** | Opens the Advanced controls for limiting lit areas and adding small highlights. Try reducing **Lit width** before raising brightness on a busy strip. |
| **Brightness** | 0–100%, initially 35% on a new output. Scales the final light level. Zero can leave a healthy signal invisible. |
| **Speed** | 0–100%, initially 54%. Changes movement or the rate of change according to the selected effect. It does not adjust audio delay. |
| **Intensity** | 0–100%, initially 65%. Changes the strength or extent of the effect. Lower it if every note fills the strip. |
| **Mirror** | Off initially. Folds the picture into matching halves across each row. Watch the centre to see where the two sides meet. |
| **Reverse** | Off initially. Flips each row left to right. A mirrored look can appear unchanged. |
| **Add overlapping colours** | Energy only, on initially. Overlaps can become brighter as colours add together. Turn it off to compare the separation. |
| **Peak markers** | Equalizer only, on initially. Shows recent high points above falling bars. Turn off for a cleaner panel. |

## Decide which sounds move which parts

There are three separate decisions. **React to** admits bands, the gains set their strength, and **Band roles** assigns them to movements. A band is a frequency range. A kick drum, bass instrument and voice can share frequencies, so selecting a band cannot isolate an instrument perfectly.

| Button | Range | Listen for |
|---|---|---|
| **Kick** | 28–100 Hz | Deep thumps and sustained sub-bass. Its gain slider is labelled **Sub & kick**. |
| **Bass** | 100–315 Hz | Bass notes, lower voices and the body of drums. |
| **Mids** | 315–2,500 Hz | Much of a voice or melody, also snare and guitar. |
| **Treble** | 2,500–16,500 Hz | Cymbals, consonants and sharp attacks. |

Start from **All sound**. Tap one band to hear its contribution in the lights. Tap another to combine them. Tap an active band to remove it. Tapping the last remaining band returns to All sound. A subset recalculates the level and beat from those ranges and disables full-waveform and pitch tracking. If a pitch-sensitive effect loses detail, try All sound again.

Each gain starts at **1.00×** and runs from **0.00×** to **3.00×**. Zero mutes the band. A grey slider belongs to an excluded band. Watch **After mix** in Kick, Bass, Mids, Treble order. If the first value stays near 100% for an entire passage, lower Sub & kick before increasing the other gains. If the beat detector expects a muted band, try **Advanced → Sound & beats → Automatic** for the detector.

**Band roles** appears for 72 built-in effects. Read down the left for movements and across for the sound to drive each one. Choose one button per row. The same sound can drive several rows. **All rows** assigns one sound to all four movements at once. This differs from **All sound**, which makes all four bands available. A row marked **off** needs its assigned band enabled and its gain above zero.

**Restore roles** puts just the movements back on their original bands. **Reset mix** restores All sound, all four gains to 1.00× and the original roles. For a Creator design, change the sound of individual layers in Creator. To distribute bands across physical controllers, use the Output mixer.

## Keep and recall a look

Open **Presets**. Expand **Starter looks** to try one of ten examples or use **Effect Creator** to build a design. Opening any saved look prepares a draft. Check the preview and choose **Apply look** separately.

- Give a new preset a name of 1–48 characters. If the name already exists, **Replace** overwrites that copy. Choose a new name to keep both.
- **Include brightness** starts ticked. Untick it for a look you will use on lights of different strengths. Loading that preset leaves the destination’s brightness in place.
- A preset carries the creative settings, including the mix, roles, gradient, lit sections and any layers. The controller address and wiring stay with the destination.
- Under **Your presets**, search by preset name, effect or layout. Rename a look for clarity, duplicate it before experimenting, or delete an unwanted copy. The running output has its own copy.
- Presets and Creator designs share 60 places. A saved design visible in several views uses one place. If space runs out, check the names and remove an unused copy before saving again.

For a practical recall test, save two variations with different palettes. Load each in turn while the lights are stopped. Confirm that the swatches and roles change and the destination name stays the same. Apply only the one you want to run.


<a id="chapter-4"></a>

# Effect Creator

## Build a scene one movement at a time

A layer answers five questions. What shape appears? What sound drives it? How does it move? Where is it allowed to light up? How does it combine with the colours already there? These correspond to **Shape**, **Sound**, **Motion**, **Zone** and **Colour**. Start with one movement that you can pick out easily in the audio. Add the next only when the first is clear.

Open **Creator → Designs**. **Your effects** holds saved layered designs. **Starting points** opens editable examples. **Start from scratch** gives you one full-width Light beam triggered by Kick, using the current strip or matrix layout. The first time you open Creator it can pick up the layered look from Studio. If there is none, it starts with Twin rails. The **How to** link opens the guide at the bottom of the editor. Use **Back to editor** to continue.

### Pick a starting point

| Design | Layout | What to watch or change first |
|---|---|---|
| **Twin rails** | Strip | Opposing Kick and Bass beams. Solo them in turn, then add Mids lasers and Treble glitter. |
| **Gold dust** | Strip | A continuous Bass bar with low-hit glitter. Lower the glitter density to expose the bar. |
| **Bandstand** | Strip | Bounce, Level bar, Bloom and Stepping stones occupy separate areas. Useful for learning the four bands. |
| **Vocal ribbons** | Strip | A Mids wave with Bass shutters cutting gaps. Mute the shutters to see what they remove. |
| **Afterburner** | Strip | Bass comets under Kick sparks, Mids lasers and Treble steps. Shorten the comet trail if notes run together. |
| **Echo pool** | Matrix | Kick + bass rings around a Mids orbit with Treble highlights. |
| **Night skyline** | Matrix | Bass pillars with Treble rain, a Kick beam and Mids lasers. Change the top boundary of the pillars. |
| **Radar rain** | Matrix | A Mids sweep, Treble rain, Kick rings and Bass bloom. Watch the sweep during sustained notes. |
| **Binary suns** | Matrix | Two separate orbits, one on Kick and one on Bass. Compare their zones. |
| **Barline express** | Strip | Beat beams, Bar start ripples and Transient glitter over a Bass meter. |
| **Orbital bloom** | Matrix | Beat orbit, Bar start rings and Transient rain over a Mids bloom. |

Choose **LED strip** for one row or **Matrix** for a panel. A strip design repeats across panel rows. A matrix on a strip has a one-row interpretation. When the chosen hardware has the other geometry, Creator can preview a virtual 180-pixel strip or 32 × 16 matrix. Its canvas shows the design before the physical wiring map. Check the real layout again in Studio.

## Work with layers without losing the original

Select a numbered layer to edit it. The coloured line indicates the band and the horizontal zone it can reach. The actual LED colour comes from **Colour**. The four meters below **Input preview** show levels after mixing. Choose **Audio settings** if you see **Waiting for sound**. Changing pages within SpinFX keeps the working design. Save before reloading or closing the page.

| Control | Result |
|---|---|
| **M** | Mutes this layer. Mute is stored in the design. Tap again to restore it. |
| **S** | Solos the layer for preview, even if muted. Tap again to hear the effect of the full mix in the lights. Solo is temporary. |
| **+ Add layer** | Appends a fresh beam. The starting band cycles through Kick, Bass, Mids and Treble according to the layer count. Check it before editing. |
| **Duplicate** | Inserts a copy immediately after the selected layer. Change its zone or band so the two copies are distinguishable. |
| **Earlier** and **Later** | Move the layer in the drawing order. A cut or overlay acts on layers drawn earlier. |
| **Remove** | Deletes the selected layer. A design must keep at least one layer, with a maximum of eight. |
| **Undo edit** and **Redo edit** | Step through up to 40 edits in the current session. A new edit clears the redo path. Undo and redo clear solo. |

Opening a different design or starting afresh resets the edit history. Save the current design first if you may want it back. An import from WLED segments keeps an undo point. Undo changes the working design only. If you have overwritten a saved design, recover the earlier state in the editor and save it again.

## Shape

Choose a shape by the movement you want to see. The same source can drive several completely different shapes. A strip also supports the five **Matrix · 2D** options, although a single row cannot show their depth.

| Shape | Behaviour and a useful first pairing |
|---|---|
| **Light beam** | A head of light travels with a narrowing tail. Try Kick with On hit and Alternate. |
| **Level bar** | Grows with the signal. On hit begins extended and retracts. Use Bass with Follow level to read note length. |
| **Glitter** | Moving glints and scattered points. Start with Treble, low Density and a small zone. |
| **Bloom** | A soft patch expands and contracts. Stronger notes shift its centre. Try Mids with Follow level. |
| **Bounce** | Rebounds get shorter after each collision. Use Kick with On hit and leave room for the return. |
| **Travelling wave** | Crests draw together as the sound grows. A useful base for sustained Mids. |
| **Laser fan** | Three beams spread from a hinge. A strip shows the tips. Trigger from Mids to mark phrases. |
| **Ripples** | Two fronts spread from an off-centre point. Try Kick + bass to pick up either attack. |
| **Comets** | Three heads and tails overtake one another. Use Bass with Follow level and compare short and long trails. |
| **Stepping stones** | Advances one tile at a time. Increase Width for fewer, larger steps. Treble works well with On hit. |
| **Spark shower** | Five fragments scatter along different arcs. Trigger from Kick to punctuate a steady layer. |
| **Shutters** | Slits open and close in sequence. Place after a lit wave and select Cut out to reveal dark gaps. |
| **Rings · 2D** | Two circular fronts expand or contract. Use Kick and compare the two directions. |
| **Columns · 2D** | A single band drives staggered pillars. For bars representing separate frequencies, try Studio’s Equalizer. |
| **Orbit · 2D** | Circles an area. A single row shows its horizontal swing. Try Mids with Follow level. |
| **Rain · 2D** | Drops cross columns at differing speeds. Try Treble with On hit over the top half of a panel. |
| **Radar · 2D** | A spoke sweeps with a fading echo. A strip shows a scanning beam. Use All sound with Follow level. |

## Sound

Under **Listen to**, choose **Kick**, **Bass**, **Mids** or **Treble** for one range. **Kick + bass** uses the stronger low band and detects rises in each separately. A held bass note can still let a new kick through. **All sound** considers all four bands and the overall level. Choose this when a timing cue should work with several instruments.

If the design carries a custom Studio mix, the meter for a disabled band can stay at zero. **Restore all four bands** re-enables them and returns all four gains to 1.00× for the design. This can affect other layers. To retain an intentional mix, change just the silent layer’s source instead.

### Trigger

| Option | When a movement begins |
|---|---|
| **On hit** | The sound crosses the threshold or rises sharply. A steady held note usually fires once. Good for separate attacks. |
| **Follow level** | Responds continuously above threshold. A held note sustains the effect. Many moving shapes also speed up with the sound. |
| **Beat** | A beat marker arrives from the active Sendspin schedule. |
| **Bar start** | The server marks the first beat of a bar. SpinFX does not assume every fourth beat is a bar start. |
| **Transient** | The server marks a sharp onset, such as a clap or snare between beats. |

**Sensitivity** runs from 1–300% and starts at 100%. It multiplies the input before **Threshold**, which runs from 0–95% and starts at 18%. At 200% sensitivity, a 20% input can clear a 40% threshold. Start with the stock sensitivity. Lower Threshold until the notes you care about appear, then raise it slightly if background sound keeps firing. A threshold of zero still needs a signal.

Light beam, Rings and Ripples can keep up to three hits in motion at once. Other hit shapes restart on the latest hit. Very close attacks have a short retrigger limit of about 74 ms. After about 680 ms continuously below threshold, even a slow layer clears. The separate output silence setting controls how long SpinFX keeps sending to the controller.

### When timing is missing

Enable **Audio → Input routing → Sendspin music timing** and save the audio settings if the server supplies timing. The connection can briefly restart. Check the status under the chosen trigger. A server may send beats without sending bar starts or transients.

- **Follow local hits** allows ordinary locally detected attacks while the chosen marker type is unavailable.
- **Stay dark** requires that marker type. This helps check whether a server really supplies bar starts.
- When the requested timing is available, the marker decides when to fire. The selected sound must still reach Threshold at that moment. A quiet marker is skipped. It will not fire late when the next loud note arrives.

If a scheduled layer is intermittent, try All sound and a lower threshold. If **On hit** works and **Stay dark** does not, check the incoming marker types in Diagnostics before changing the controller.

## Motion and Zone

**Forward** and **Reverse** choose opposite travel directions. **Centre out** divides movement into mirrored halves travelling apart. **Edges in** brings them together. **Alternate** changes direction on successive hits. For circular shapes watch for a change of spin or expansion. Direction applies within each copy of the layer.

| Motion control | Range and default | How to adjust it |
|---|---|---|
| **Speed** | 10–300%, 100% | Relative to the overall effect speed. Increase if a beam clears before reaching the end. |
| **Width** | 1–100%, 12% | Changes the shape’s thickness or spacing. Narrow an overfilled beam first. |
| **Density** | 1–100%, 12% | Replaces Width for Glitter. Lower it for scattered accents. |
| **Trail** | 0–100%, 26% | Leaves a fading trace. Reduce if repeated notes blend into a solid line. |
| **Repeats** | 1–12, initially 1 | Splits the zone horizontally into smaller copies. Two copies in half a strip each occupy a quarter of the strip. |

Under **Zone**, the highlighted rectangle is the permitted area before rotation or wiring. **Start** and **End** set the horizontal boundaries. On a Matrix, **Top** and **Bottom** also set the vertical ones. The initial span is 0–100% on each axis. Starting boundaries run from 0–99% and ending boundaries from 1–100%, with at least one percentage point between them. Use the minus and plus buttons for single steps.

**Left half** selects 0–50%, **Middle** 25–75%, **Right half** 50–100%, **First third** 0–33%, **Last third** 67–100% and **Full width** 0–100%. These shortcuts affect the horizontal limits. Check Top and Bottom separately on a panel.

### Use existing WLED segments

After saving the correct straight-strip geometry, open **Outputs → WLED inspector → Inspect controller**. Select up to eight eligible, non-overlapping segments and choose **Create from segments**. Review the mapping checks in the Outputs chapter before confirming. This makes a new design from the positions. Later edits in WLED do not move these layers.

For an imported layer, **First LED** and **Last LED** are inclusive and start at 1. WLED start 60 and stop 120 therefore become LEDs 61–120. These cuts stay exact at the original count and scale on another width. Narrow adjacent areas may share a pixel when scaled down. Using a zone shortcut switches the layer to percentages. Unselected areas start black unless another layer lights them.

## Colour and blending

Choose **Gradient** to use the palette across the shape. **Colour 1** through **Colour 5** link that layer to one shared swatch. **Fixed** opens a dedicated colour picker that stays independent of shared palette changes. Editing the five **Shared palette** colours or picking a new palette changes every linked layer and replaces any custom gradient stops. Save a copy before changing a finely positioned gradient.

The first layer starts on black. **Blend with earlier layers** decides how the selected shape changes the picture underneath. **Opacity** runs from 0–100%, initially 100%. Zero makes this layer’s contribution invisible.

| Blend | What happens at an overlap |
|---|---|
| **Add** | Adds light from each colour channel. Bright overlaps can approach white. |
| **Lighten** | Keeps the higher red, green and blue values separately. Stops identical overlapping colours building up as quickly. |
| **Screen** | Brightens gently, preserving more detail in bright areas. |
| **Paint over** | Covers earlier colours where the current shape is visible. Useful for a distinct leading beam. |
| **Cut out** | Darkens earlier light according to the shape and opacity. It needs something lit underneath and will look black when soloed. |

## Two designs to try

### A strip with room between beats

1. Start from scratch in **LED strip**. Name the design *Passing lights*. Set the first Light beam to **Kick → On hit → Alternate**. Try Width 6%, Trail 15%, Speed 145% and Colour 1.
2. Add a **Level bar**. Choose **Bass → Follow level**, Zone **Middle**, Direction **Centre out**, Colour 2 and Opacity 45%. Held notes should now stay near the middle.
3. Add a **Laser fan** on **Mids → On hit**. Choose **Left half**, Colour 4 and **Screen**. Duplicate it and put the copy on **Right half** with Reverse.
4. Add **Glitter** on **Treble → On hit** at Density 5%, Opacity 35% and Colour 5. Mute it during a busy passage and bring it back. If it hides the beat, increase its Threshold.
5. Solo the first beam to check it reaches both ends. Clear solo, verify none of the intended layers is muted and save the result.

### A panel with a skyline below moving rain

1. Open **Night skyline** and give your copy a new name. Select **Columns**. Set **Top** to 45% and **Bottom** to 100%. The pillars now have the lower portion of the panel.
2. Select **Rain**. Set **Top** to 0% and **Bottom** to 55%. Use **Treble → On hit**, **Screen** and 50% opacity. The two areas overlap in a narrow band.
3. Mute the beam and lasers. Once the rain and pillars are readable, bring back the beam on Kick. Give it a narrow zone from Top 45% to Bottom 55% to trace the horizon.
4. Leave the lasers muted for a quieter scene, or move them to the sky. Save the two versions under different names to compare them in Studio.

## Save and perform

A usable effect name has 1–48 characters. **Rename** indicates a name that needs correcting. **Draft** or **Edited** means the design needs saving if you want to recall this state. **Save effect** keeps the design in **Designs → Your effects** and the Studio library. Use a fresh name to keep the starting copy. **Saved** refers to this library copy.

**Open in Studio** takes the working design into the Studio draft. Check the selected destination, brightness, band mix and physical preview layout. **Apply look** commits the look to that output. If it is stopped, choose **Start output** when ready. Reopen a saved design through **Designs** or use **Edit layers in Creator** on a layered Studio look.


<a id="chapter-5"></a>

# Audio

## Choose the route before adjusting the effect

SpinFX needs sound samples or a stream of measured sound levels. A song title, playback position or speaker volume alone cannot tell it when a drum hits. For setup, use a short recording you made or have permission to visualise. Start with one source. Leave LED output stopped until **Audio → Live input** shows the intended source and the four meters respond.

Open **Connection guide**. Under **Audio in**, choose **Music Assistant**, **Bluetooth**, **Android Wi-Fi**, **iPhone & Mac**, **Browser tab** or **PC audio**. Under **Lights**, choose **WLED direct**, **WLED native**, **Govee LAN** or **Philips Hue**. Each gives steps, a status check, a shortcut and **What should I check?**. Opening a guide leaves your settings alone. Checks use the saved configuration and current input. They cannot confirm which account supplied a track or whether the physical light changed.

| Your aim | Start here |
|---|---|
| Hear a recording on a speaker group and match the lights to it | **Music Assistant** with the main Sendspin receiver in the same group. |
| Use a phone, tablet, PC or compatible TV as the source | **Bluetooth** in the Home Assistant app. Decide separately where you want to hear the sound. |
| Send over Wi-Fi from a mobile device | **Android Wi-Fi** or **iPhone & Mac** with a compatible Music Assistant receiver. |
| Keep sound on a computer while trying one browser tab | **Browser tab** on a supported desktop browser. Keep the sharing page open. |
| Feed samples from a separate local sender | **PC audio** with a matching raw audio sender. |
| Follow sound in the room | **Allow room microphone**, only while you want the room listened to. |

### Why the wrong input may appear

The highest-priority active source supplies all the outputs. From first to last the order is shared browser tab, main Sendspin player, lights-only player, direct ToothSpin Bluetooth, local PCM, then room microphone. Enabling a receiver makes it available. The **Live input** label tells you which source is winning.

Stop sharing a tab before investigating a missing group. Pause higher-priority playback when testing a lower-priority input. Allow about a second after the last timed audio block for the fallback to take over. If Music Assistant is requesting the Bluetooth live source, direct Bluetooth gives way to the timed route. Make sure the chosen group includes SpinFX. Different outputs can filter different bands of the same input.

## Music Assistant and Sendspin

Sendspin carries audio and a playback clock over your network. SpinFX joins as a silent lighting player. The other players in the group make the sound.

1. Open **Audio → Input routing**. Leave **Sendspin receiver** enabled. Set **Player name** to something recognisable, such as *Studio lights*. Avoid giving an older receiver the same name.
2. Leave **Music Assistant server** empty for automatic local IPv4 discovery if there is just one server. If the wrong server appears, enter the trusted server’s Sendspin address. A typical address is `ws://192.168.1.20:8927/sendspin`. Replace the host with your own server. Keep credentials, tokens and query strings out of this field.
3. Leave **Visual offset in ms** at zero. Choose **Save audio settings**. Changes to the receiver can reconnect it briefly.
4. In Music Assistant, open **Settings → Players** and locate the new name. If your trusted local server offers **Connect unpaired**, approve the intended lighting player. The main receiver uses a guest connection. The Bluetooth live source has a separate pairing procedure.
5. Choose or create a compatible group containing the speakers and this main player. Remove obsolete lighting players from that group. Select the whole group for playback.
6. Start your test recording. Check **Live input**, the meters and the group shown under **Home speakers**. A ready connection with a stationary meter can simply be idle. Confirm the group is playing before adjusting gains.

The default name is **SpinFX**. The field allows up to 48 characters. Renaming a player preserves its stored identity. A fresh data directory creates a different player. After a reinstall, check which entry actually connects. Automatic discovery can retry when a server moves. A manually entered address stays fixed until you change it.

### Align light with sound

Use a recording with clear, repeated attacks and a simple On hit beam. Watch the leading edge from the usual listening position. If the beam consistently starts **before** the sound, add 10–20 ms. If the beam consistently starts **after** it, subtract 10–20 ms. Save and compare several hits after each change. The main offset accepts whole milliseconds from −3,000 to +3,000. Large negative values can run out of buffered audio and increase dropped blocks.

The visual offset adjusts the timed player. It leaves the speaker volume and the other input types alone. The lights-only player has its own offset. Check for a separate server delay and any extra delay in the look before combining adjustments. If some hits are early and others late, examine the frame gaps and input drop counts in Diagnostics first. A fixed offset shifts all hits together.

### Optional Sendspin music timing

**Sendspin music timing** is off initially. Enable it and choose **Save audio settings** to ask the server for scheduled beats, bar starts and sharp transients. The player reconnects. Support varies by server and track. The main player and the optional lights-only player can request timing. Only the player supplying the current sound drives the active schedule.

After starting playback, check the marker types reported in Audio or Diagnostics. Try **Creator → Designs → Barline express** on a strip or **Orbital bloom** on a panel. To test genuine bar starts, solo the Ripples or Rings layer and select **Sound → Bar start → Stay dark**. Its band must still clear Threshold. Select **Follow local hits** for a design that also responds on inputs with no schedule.

## ToothSpin Bluetooth

The built-in Bluetooth receiver runs inside the Home Assistant app. A desktop SpinFX instance can still receive Sendspin. For the Bluetooth radio, use one powered Bluetooth Classic adapter and one media sender at a time. The receiver targets ordinary Bluetooth media audio with SBC. Calls and remote volume mirroring are outside this integration.

### Pair a phone, tablet or computer

1. In the Home Assistant view, open **Audio → ToothSpin**. Turn on **Bluetooth receiver**. Leave **Silent player** off for the first test.
2. Choose **Pair a device**. Within two minutes, open Bluetooth settings on the sender and choose the name displayed by SpinFX. Avoid pairing other accessories during this window.
3. Compare the numbers on both screens. If they match and the device is yours, choose **Numbers match** and confirm on the sender within 25 seconds. Choose **Reject** for an unfamiliar request or mismatched numbers. **Close pairing** ends discovery early.
4. On the sender, select the receiver for **media audio** and play your test recording. Confirm the meters move. Use **Start output** once the right destination is ready.

The receiver remembers its power switch across app starts. Pairing stays closed until requested. Closing Studio after setup leaves the server running. The sender’s own playback app still has to keep playing. Expand **How to play** for the short instructions or **Compatibility & troubleshooting** if the device does not appear.

### Choose where you will hear it

| Route | Setup and consequence |
|---|---|
| Direct lights | Leave the Music Assistant live source idle. SpinFX analyses the incoming Bluetooth audio. It produces no speaker sound. A phone may move sound away from its own speaker. Simultaneous headphones require a sender that supports two outputs. |
| **Home speakers** | In Music Assistant 2.11 or later, choose the speaker group with the main SpinFX player. Start **Live sources → SpinFX Bluetooth**. Audio travels back to the lights with the group’s timing. |
| **Silent player** | Enable this to add a separate lights-only destination, usually **SpinFX · ToothSpin**. Route the live source there in Music Assistant. This destination produces no sound. Use it when the audible route is separate and the lighting needs independent timing. |

The first time Music Assistant uses the live source, find **Settings → Players → SpinFX Bluetooth**. If prompted, choose **Pair the device** there, then **Allow Music Assistant pairing** in SpinFX. Enter the code shown by SpinFX into Music Assistant. This authorises the live source after the phone has been paired. For automatic routing, choose the speaker group under **Automatically play line-in on**. Choose **Off** to retain direct use. The live source name is shared across senders.

**Lights-only offset (ms)** starts at zero and accepts −3,000 to +3,000 in whole milliseconds. **Set offset** saves this offset alone. **Save audio settings** saves both visible offsets. Positive values delay the lights. If the main player is active, the lights-only offset will have no visible effect because the main player takes priority.

### When Bluetooth connects but nothing happens

- **No matching number**. Confirm that the sender supports numeric comparison and media audio. Reopen pairing if reconnecting fails. A Shield or other Android TV may list only devices that advertise themselves as speakers. HDMI playback alone sends no audio to SpinFX.
- **Connected, meters still**. Recheck media output and volume on the sender. Disconnect any second sender and stop tab sharing. Another Bluetooth receiver can take the stream. Check which route Music Assistant is requesting.
- **Live source missing**. Check the separate Music Assistant authorisation and server address. Select the live source again after a long pause. Use **Restart receiver** if offered after a receiver failure.
- **Sound trails the picture**. Bluetooth and speaker-group buffering can add delay. A lighting offset changes the visual response only. It cannot correct the timing of TV sound against the picture.
- **Finished using Bluetooth**. Turn the receiver off to end its capture and live source. Existing Bluetooth bonds and the separate Silent player switch remain. Stop the lighting output separately to release the controller.

## Other routes in the Connection guide

### Android Wi-Fi and iPhone & Mac

First make the speaker group with the main SpinFX player. On compatible Music Assistant installations, open **Settings → Music → Add a music source** and pick the receiver for the device. Select the group as the connected player where offered. These external routes depend on the installed server, plugin and sending device.

- **Android Wi-Fi** uses the early-access AriaCast Receiver and Android app. In AriaCast select **Send**, choose audio from other apps and pick the advertised player. Review the capture prompt. Some apps and devices restrict sharing, and Android can stop it in the background. If your version instead offers Sendspin as a live input, follow its pairing prompts and choose the phone under **Live sources** for the group. Use one route at a time.
- **iPhone & Mac** uses the AirPlay Receiver. On the iPhone, iPad or Mac, open the AirPlay destination picker and choose the advertised group. Allow a few seconds when starting or resuming. If only one speaker responds, check the connected players in the receiver settings.

### Browser tab

On a supported desktop browser in a secure context or on localhost, choose **Share tab audio**. In the browser chooser, select a tab you have permission to share and include its audio. Browser permission may mention screen sharing because the browser requests picture and sound together. SpinFX analyses sound in the browser. It sends 16 frequency levels to its server. Tab pictures and raw audio stay in the browser.

This input takes priority while levels arrive. It has no full waveform, pitch analysis or shared speaker clock. Keep the sharing page open. Background throttling can interrupt updates. After about 220 ms without a level update, the usual inputs can take over. Use **Stop sharing** or close the sharing page to finish. Other enabled inputs can remain open during sharing.

If there is no audio checkbox, the embedded view, browser, device or source may not support sharing. Use an eligible desktop tab and check the permission prompt. Respect sharing restrictions.

### PC audio and local PCM

**Local PCM on UDP 4972** starts off. It requires a separate sender. Enter the **sender computer’s** local IPv4 address in **Sender IPv4 address**, tick the option and choose **Save audio settings**. On the computer, set the destination to the **SpinFX host’s** local IPv4 address. Reversing these two addresses is an easy mistake.

Send uncompressed, headerless, mono signed 16-bit little-endian audio at 48 kHz. Use unicast UDP port 4972. A 960-byte packet every 10 ms is a suitable starting point. The receiver accepts even lengths from 2 to 3,840 bytes. WLED Audio Sync data uses a different format.

For a one-file check with FFmpeg installed on the authorised computer, substitute the SpinFX host address for the example address. Use your own local recording. The following command feeds the analyser alone.

```sh
ffmpeg -re -i "room-test.wav" -vn -ac 1 -ar 48000 -f s16le "udp://192.0.2.10:4972?pkt_size=960"
```

Check for **Local PCM** and moving meters. A live sender must provide its own copy of the audio being played. This input has no shared speaker clock or retransmission. Restrict it to a trusted private network. The sender address filter does not authenticate or encrypt packets. Keep port 4972 off the public internet. Whole-system capture can include calls and alerts.

### Room microphone

Select a physical input in the Home Assistant app’s audio settings, then enable **Allow room microphone** and save. The host needs an accessible PulseAudio source. Monitor devices are skipped. The microphone is off by default. When higher-priority inputs become idle it can respond to speech and room noise, even after music stops. Turn it off and save to end capture. Stopping the LEDs alone leaves audio analysis available.

## Play from your apps

Expand an entry for advice about the route. These entries explain connections. SpinFX has no music-service account sign-in. Use only audio whose rights and service terms allow visualisation.

| Entry | Practical boundary |
|---|---|
| **NVIDIA Shield & Android TV** | Group a compatible Shield Sendspin player with SpinFX for permitted group playback. A local TV app needs an actual audio route. Bluetooth visibility varies. |
| **Phone or tablet** | Check the device’s media output. A casting remote can show playback information while the sound goes straight to a separate speaker. |
| **PC or Mac** | Choose a supported tab, the group, Bluetooth or a separate PCM sender. Check which source appears in Live input. |
| **Spotify** | This entry is explanatory. SpinFX has no Spotify sign-in or Connect receiver. Account access and speaker playback in Music Assistant are separate. For ordinary Spotify listening use a speaker-only destination, with SpinFX, capture and lighting players excluded. Stopping LED output alone can leave analysis active. |
| **TIDAL** | A separate Connect session on a speaker bypasses the Music Assistant group. Provider access stays with Music Assistant. |
| **YouTube & YouTube Music** | The Music Assistant music provider depends on support and Premium access. A video playing on a TV is a separate route. Keep Google credentials and cookies out of SpinFX. |
| **Sonos** | For supported models Music Assistant may offer a Sendspin or AirPlay bridge. Check the bridged group. Native Sonos or TV playback alone does not forward samples. |
| **Local PCM** | See the sender format above. The SpinFX receiver alone cannot capture a computer’s system sound. |

### Lights in the guide

**WLED direct** uses SpinFX pixels. **WLED native** reserves the destination while WLED generates its own effect using an external Music Assistant plugin. **Govee LAN** sends a single colour to a compatible lamp. See Outputs for configuration and limits.

**Philips Hue** uses the external experimental **Hue Lights Sync** plugin. Create an Entertainment Area in the Hue app. In Music Assistant, open **Settings → Plugins**, add Hue Lights Sync and follow the bridge linking prompt. Join the area to the playing Sendspin group using the group button. Music Assistant controls the area’s own effects. A Hue area does not appear as a direct SpinFX pixel destination.

## Advanced analysis & master controls

These settings are shared across outputs. Open **Audio → Input routing → Advanced analysis & master controls**, change one value and choose **Save audio settings**. Use a consistent passage for comparison. The analysis and pitch controls operate on audio samples. Browser tab sharing supplies measured levels and bypasses those stages.

### Analysis

**FFT size** sets how many recent audio samples SpinFX examines together. A larger window gives more separation between low frequencies. Short attacks can feel softer. These durations describe the audio window at 48 kHz. They are not measurements of the delay to the LEDs.

| Samples | Window | Useful for |
|---|---|---|
| 1,024 | 21 ms | Short attacks and fast changes. |
| 2,048 | 43 ms | Default balance between detail and speed. |
| 4,096 | 85 ms | Separating low notes and tracking pitch. |
| 8,192 | 171 ms | Sustained bass with less emphasis on rapid changes. |

**Input floor** ranges from 0 to 0.1 RMS in steps of 0.0001. It starts at 0.0006. This is the minimum signal level before the automatic gain stage. If room noise keeps firing the effect, try 0.003, then test a quiet passage. A value set too high loses soft notes.

**Band analysis** selects how frequencies are combined. **Classic peak** is the default and keeps the strongest component in each band. **Energy · RMS** averages energy so isolated spikes have less influence. **Mel spacing** and **Log spacing** use overlapping frequency filters before returning the familiar 16 lighting bands. Log uses equal spacing for equal frequency ratios. Try Mel for a different distribution through the low and middle frequencies.

**Filter resolution** affects Mel and Log. The default is 24 intermediate bands, adjustable from 12 to 96. Increase it for finer separation. The audio window still limits the detail available. **Peak isolation** runs from 0 to 100%, initially 0%. It reduces the response of a weaker band beside a stronger one. Try 25–50% if many bands rise together. Check that quieter parts remain visible.

### Pitch

**Pitch tracking** starts **Off**. Choose **Strongest partial** to follow the strongest frequency component, which can be an overtone. **Fundamental estimate** looks for a recurring waveform and works best with single notes. Try 4,096 samples for low notes. Select **Pitch** as a modulation source in the look and keep **All sound** selected. The modulation scale covers 55–1,760 Hz. A missing estimate returns zero.

**Pitch confidence** runs from 0 to 1 in steps of 0.01, initially 0.55. Raise it to reject uncertain matches. Lower it slightly if sustained notes keep disappearing. Percussion and dense chords can give an unstable result because only one frequency is reported at a time.

### System

| Setting | Range and default | Effect |
|---|---|---|
| **Master brightness** | 0–100%, initially 100% | Scales all SpinFX outputs, including active lights. Per-output limits still apply. A colour-only lamp can manage its own brightness. |
| **Preview rate** | 6–30 fps, initially 22 | Lower it on a slow phone. It controls the display link independently of the WLED send rate. |
| **Strip preview limit** | 60–2,048 pixels, initially 480 | Reduces the number of strip pixels carried to the browser. Panels keep their full geometry. The physical LED count stays unchanged. |

## Privacy and stopping capture

Audio analysis runs in memory. The Sendspin player may buffer up to 36 seconds to meet scheduled playback. SpinFX does not make a recording. Device identity, connection details and pairing state can persist separately from presets. Keep app data and backups private.

Bluetooth in Home Assistant uses the host system bus for the radio. Pair only the intended sender. When finished, end browser sharing, disable unused microphone and UDP inputs, and switch off the Bluetooth receiver if no longer needed. For a complete end to analysis, also remove the lighting player from active playback or disable its receiver. Check **Live input** after higher-priority sources stop in case an enabled fallback takes over.


<a id="chapter-6"></a>

# Advanced

## Tune one change at a time

Open **Advanced** after choosing a look. The effect name above the preview tells you what you are editing. The controls in this tab travel with the look. **Audio** holds shared analyser settings. **Outputs** holds physical layout, playback and device limits. This distinction matters when you save one look for several rooms.

- **Find a control** searches the active effect and shared groups, including option names and help text. Clear it to bring back the group list. If a control only belongs to another effect, load that effect first.
- Use the group rail or **Control group** selector on a narrow screen. The first group appears for effects with dedicated parameters. A Creator design uses its layer editor for those choices.
- Choose **Saved** to see the applied look and **Draft** to see changes. Editing brings the comparison back to Draft. The 16 frequency bars and four gauges describe the selected preview mix. Pitch needs a valid estimate from Audio.
- **Hide preview** frees vertical space and leaves comparison in Draft. This preference is local to the browser. **Show preview** restores it. Use **Audio settings** to investigate a quiet input and **Back to Studio** to return to the main controls.
- Drag a slider for a rough value or type the exact number. A control’s reset arrow restores its default. **Reset** beside a group restores that group. Review the preview, then **Apply look**. The adjustment stays in the draft until you apply it.

### Reset without losing your design

**Reset all advanced settings** asks for confirmation. It clears effect details, lit sections, glitter, custom gradient stops, colour processing, layout, trails, modulation, styling, sound adjustments and EQ in this draft. The five colours, layer design, band mix, assigned roles, ordinary Studio controls and physical output settings remain. Custom spacing is lost, even if the five sampled colours still look familiar.

Use **Undo reset** while the same output and effect are selected. It restores the previous advanced values, including any edits they contained. It can also replace newer edits to those values. Save an important look separately before starting. The Gradient editor has its own **Reset**, which restores the selected output’s applied colours and stops.

## Lit sections & glitter

Start with a pattern that is easy to recognise in **Pixels**. The section mask decides where existing light is allowed through. A window over a dark part of an effect stays dark. Glitter adds separate points on top. Start with **Trigger** off while you position the windows. Turn the appropriate sound bands on in **Sound mix**.

| Starting point | What it loads | What to change next |
|---|---|---|
| Full width | Returns the lit sections and glitter group to defaults. | Use it to check how much of the original effect was hidden. |
| Islands | Four sections, 34% lit within each, 24% edge fade. | Try a width of 20% for larger gaps. |
| Kick glitter | Three sections, 32% width, gold sparks in the gaps on kicks. | Adjust sensitivity until most kicks produce a single accent. |
| Bass chase | Three 20% windows start at 5%, move on bass and catch treble sparks inside. | Reduce edge fade to make the movement easier to read. |
| Voice trail | One 42% window moving on mids from 0%, with cool sparks in the gaps on bass. | Raise the mids gain on quieter vocals. The mids also contain instruments. |

Each starting point replaces the whole group in the draft. On a 180-pixel strip, four sections have about 45 LEDs each. A 34% width exposes roughly 15 LEDs per section before edge fading. Put **Position** near zero for room to move. At the far end there is little space left for positive movement.

## Gradient editor

1. Begin with the five Studio colours. Their initial positions are 0%, 25%, 50%, 75% and 100%. Select the colour chip or enter six hexadecimal digits with an optional leading hash.
2. Choose **+ Add stop**. It inserts a colour sampled near the middle of the widest gap so the gradient changes as little as possible. Select a new colour and move it by editing the percentage. The editor permits up to 24 stops.
3. Interior stops stay at least one percentage point away from neighbours. The two endpoints have fixed positions. You can recolour them. Use **×** to remove an interior stop.
4. **Reverse** reflects the positions and colours. **Space evenly** keeps their order and redistributes them. Use the ramp above the controls to check the result.
5. A layer using one of five numbered colours samples the gradient at the five original positions. A small gold band at 61–65% might never appear in those samples. Choose a full gradient or move gold onto a sampled position. A fixed layer colour stays independent.

For a long, dim blue fade with a narrow bright crest, use deep blue at 0% and 65%, pale blue at 75%, warm white at 80% and deep blue at 100%. Try a beam before judging it on a full-strip effect. Compare with **Saved** to check whether the bright crest still marks a beat.

## Colour, balance and trails

Work in this order when a pattern looks blurry. Lower **Afterglow** first. It leaves recent pixels visible as the source falls. Next reduce **Horizontal blur**, which shares light with neighbours in the same frame. Finally inspect **Extra release** in Sound & beats, which makes the audio response itself fall more slowly. The Studio **Trail** display is a history view. It does not create a physical trail.

- For clear attacks in **Energy**, try 2 px horizontal blur, 0 ms fade in and 90 ms afterglow. If the space between hits stays bright, lower afterglow. If only the monitor looks smeared, switch to Pixels.
- For slow movement with **Wavelength**, try continuous drift of −8%/s plus **Audio drift** of +24%/s from Bass. A smoothed bass level above one third reverses that drift. Give **Motion smoothing** about 100 ms.
- For a diagonal matrix, use two copies per row, 25% panel slant and 1 px vertical blur. A hue rotation of 12°/s completes one turn in 30 seconds.
- When whites lose detail, lower **Background level** and colour boosts before increasing gamma. Compare a neutral grey with a saturated red, green and blue. White-only modes turn these colours into brightness differences.

## Motion & modulation

**Live colour** changes which colours the effect sees. **Ratio** follows the balance of the frequency ranges. **Hue** turns colours according to bass and band strength. **Spectrum** moves different parts of the palette separately. Try Ratio with 60% blend and 200 ms glide. Enable **Keep my colours** to stay inside your own gradient. A flat single-colour gradient offers little variation, and a fixed-colour layer can ignore the change entirely.

There are four independent modulation assignments. Each needs a **Source**, a **Destination** and a non-zero **Amount**. Start with only one active. A negative amount reverses the response. Large changes on several rows can hide each other or reach a brightness ceiling.

| Sound or movement | Route to try | Listen and watch |
|---|---|---|
| A snare or steady pulse | Beat → Brightness, +20% | Check that the accent is visible below the device ceiling. |
| Bass bringing a beam forward | Bass → Motion rate, +25% | The path should speed up on low notes. If the shape stays still, try a travelling pattern. |
| A vocal moving across the room | Mids → Horizontal position, +15% | Leave some dark space to make the shift visible. |
| A pitch changing colour | Pitch → Gradient position, +25% | Enable pitch tracking in Audio first. Test a single steady voice or instrument. An uncertain estimate returns zero. |
| A slow breathing shape | Slow wave → Intensity, +20% | Change Wave period. Keep an audio-driven movement underneath so the musical accents remain clear. |

## Lens & texture

A lens changes where the pixels appear, duotone recolours their light levels and texture leaves a repeating pattern. Start with **Lens mix** above zero. Compare **Original** to **Accordion** with three facets. On a panel try **Kaleidoscope** with five facets. A one-column panel has little horizontal detail, so a strip-style projection can be easier to read.

Choose **Lens signal**, then add a small **Audio zoom** or **Audio swing**. A signal at zero depth cannot move the lens. A strong tint later in the process can reintroduce a colour reduced by the earlier channel gains. With **Duotone mix** at 85%, try shadow #173C85 and highlight #FFAB57. Lower texture depth if narrow beams disappear between the textured pixels.

## Sound & beats

**Noise gate** checks the incoming level before the look’s gain. Set the gate just above a quiet room’s idle meter. If the first soft note vanishes, lower it. **Gate hold** bridges brief dips in the signal. Closing the gate blocks new hits while a trail may continue fading. Use the much longer **Release after silence** under Outputs to manage controller handover.

**Automatic** keeps the original beat detector at neutral settings. Frequency edits, sensitivity changes or a minimum gap below 175 ms can switch it to local detection. **Spectrum rise** follows attacks across all 16 bands. **Kick and bass** concentrates below 315 Hz, **Treble** above 2.5 kHz and **Volume rise** follows total level. A continuous tone can sustain a bar without triggering another beat. Local hit detection can differ slightly at different render rates.

| Goal | Try first | If it goes wrong |
|---|---|---|
| Catch single kicks | Kick and bass, minimum gap 140 ms, decay 85 ms | Raise the gap for double triggers. Lower it if real fast hits are skipped. |
| Smooth a wash | Extra attack 70 ms, extra release 220 ms, compression 20% | Reduce attack first if the light arrives late. |
| Hear visual detail in a quiet verse | Response curve 0.8 and compression 15% | Reduce gain if loud choruses flatten into solid light. |
| Pick out cymbals | Treble, 80 ms gap, 60 ms decay | Look for a responsive treble meter and check the gate. |

**Extra visual delay** queues the analysed signal for this look. It adds to the source timing adjustment. Only increase it when a light leads the audible event. A newly opened look can take time to fill a long delay. An inconsistent delay calls for diagnostics before any timing correction.

## Equaliser and 16-band EQ

The broad EQ first limits the frequency range, then applies four adjustable zones. Set different gains on neighbouring zones before judging a crossover change. The four Studio faders retain their usual boundaries. Fine EQ adds a separate trim to each of the 16 analysis bands. Around −6 dB roughly halves the response in that band. A zero trim preserves the broad EQ underneath.

Think of the broad controls as choosing the musical part, then use the narrow controls for a problem note. If bass overwhelms a singer, reduce the low bands a little, listen again and compare Saved. Avoid raising every band. That usually leaves less room for the loudest moments. The EQ changes the visual response. It leaves speaker playback alone.

### Where the light is shaped

The analyser prepares the input. Each look applies its sound settings and band mix, then uses the modulation assignments and draws the effect or Creator layers. Colour and layout processing comes next, followed by the lens, texture, lit sections and glitter. Panel rotation and row direction, position shifts, mirror and flip, physical wiring, channel conversion and segment mapping follow.

The brightness multiplier is limited by the output ceiling before master brightness scales the result. At 80% look brightness, a 50% ceiling and 60% master, with no extra brightness modulation, the effective scale is **30%**. A screen preview can lift dim colours for readability. Confirm the real brightness on the light.


<a id="chapter-7"></a>

# Outputs

## Decide who draws the light

Choose one route for each physical destination. SpinFX supports one to eight outputs with unique controller addresses. They share the current audio input. Each can have its own saved look, brightness, band selection, gains and timing.

| Route | Who creates the image? | What to expect |
|---|---|---|
| **WLED · DDP** | SpinFX | Individual pixels for a strip or panel, including Creator designs. |
| **WLED native effects** | WLED | A WLED effect reacts to an external Music Assistant audio sync feed. The reservation keeps SpinFX from sending competing pixels. |
| **Govee · LAN** | SpinFX selects a colour and the lamp displays it | One colour covers the whole light, up to five changes per second. Experimental. |

For one strip with several sound zones, use a single output and define zones in Creator. For separate controllers, use a row per address in **Output mixer**. An address can appear only once, even when a row is stopped.

## Add a WLED strip or matrix

1. Open **Outputs**. Select the existing **Main lights** row for the first controller. For another, choose **+ Add output**. Save any Studio experiment first. Finish pending mixer changes before adding, saving or removing a controller.
2. Choose **WLED · DDP**. Give it a **Display name** of 1–48 characters, such as *Wall strip*. Pick a name that will make sense when you see a warning from another room.
3. Choose **Find** and select the intended local address, or enter its **Local IPv4 address** manually. Use the controller’s address here. Save a stable address reservation in your router if it changes regularly.
4. Choose **Check**. Verify the returned name, firmware and LED count. Check can fill in **Total LEDs** with the count WLED reports. Recheck the layout after doing this. A failed discovery does not prevent manual entry.
5. Set **Rows**, **Channel profile** and **Target FPS**. Look at the geometry diagram. Confirm that the width matches the intended installation.
6. Choose **Save output**, then check the selected destination in Studio. Try a simple travelling beam at modest brightness. Apply the look and choose **Start output**. Confirm movement on the actual LEDs.

The first output starts stopped, with Spectrum, 240 pixels, one row, RGB and 60 fps. These are starting settings. Always match the LED count to the controller. WLED direct sends pixels on UDP port 4048. Keep WLED’s own current and power limits in place.

**Check** may also show Wi-Fi strength, reported WLED frame rate, whether realtime input is active, its protocol and its sender. The milliseconds shown here time a single request to the controller’s web interface. For a longer test under load, use **Diagnostics**. If another sender is active, check which app should control the lights before starting a second stream.

### Geometry and channels

**Total LEDs** is the full pixel count, 1–4,096. **Rows** is the number of horizontal lines, 1–256. The count must divide evenly by the row count. A 32 × 16 matrix needs 512 LEDs and 16 rows. A 512-pixel strip needs 512 LEDs and one row. Both have the same count but different geometry.

**Reverse alternate rows** corrects a panel wired back and forth where successive rows run in opposite directions. Leave it off if WLED already handles the zigzag. If text or a diagonal splits into alternating strips, check for a missing correction or a correction applied twice. Use **Flip rows** if the entire image is upside down. Use **Reverse** in Studio to swap the ends of a strip.

| Channel profile | Choose it when |
|---|---|
| **RGB** | You have a standard three-channel strip or matrix. Start here for full colour. |
| **RGBW · extract** | The destination accepts four channels. The common part of red, green and blue is moved to the white channel. |
| **White · equal RGB** | You want monochrome brightness on the three RGB channels. WLED may do its own white extraction. |
| **White · W only** | A compatible four-channel strip should illuminate only its explicit white channel. |
| **Warm · R bias**, **Neutral · G bias**, **Cool · B bias** | A custom three-white installation uses the corresponding colour channels for different white LEDs. Verify the wiring at low brightness. An ordinary RGB strip will show a colour bias. |

**Target FPS** accepts 15–100 frames per second. At 60 fps there is about 16.7 ms between frames. At 40 fps there is 25 ms. The target is the desired send rate. Actual display speed also depends on the controller, LED count, wiring and network. If movement is uneven, compare 40 and 60 on the same passage with the same effect and use Diagnostics to see which holds a steadier interval.

### What a save changes

Saving the name, frame rate, latency check or silence hold alone can leave a running output active. Changes to the address, protocol, layout, channel profile, brightness ceiling, transition or wiring stop the output when saved. Check the confirmation, then restart it when ready. **Remove** deletes the selected output and releases that destination after confirmation. You must keep one output. Save any look you want to reuse as a preset first.

## Different effects on different lights

### One look per controller

Use **Outputs → Add output** for each separate controller, up to eight in total. Use each address once. Select the controller at the top of Studio, choose an effect or preset, then apply it. Repeat for each controller. Each output keeps its own look, band selection and brightness. **Start output** controls only the selected controller.

### Several strips on one WLED controller

Use one output for the whole controller. Look up the LED count and order in WLED first. SpinFX counts from 1 across all the controller’s LEDs. A strip can be a physical run or just part of a longer run.

1. In **Outputs**, select the WLED controller. Enter its total LED count and set **Rows** to 1. Release any WLED native reservation. Leave **Advanced output settings → Strip ranges** empty.
2. Under **Strip effects**, select **Split into strips**. This starts with two equal runs. **Add strip** fills the largest gap or splits the longest run. **Divide evenly** redistributes all LEDs across the current strips and keeps each direction. You can use two to eight strips.
3. Set **Start LED** and **End LED** for each run. Both endpoints count. **Reverse** swaps them. The diagram shows numbered runs and direction. Gaps stay dark. Overlaps or endpoints beyond the LED count prevent saving.
4. Strip 1 follows Studio, including presets and Creator designs. For each other strip, search the built-in LED strip effects. Tap a sound band to isolate it, tap others to combine them, or choose **All**. Each strip keeps its own selection.
5. Select **Save output**. A layout change stops this controller. Review **Studio → Auto** or **Output layout** to see the assembled strip before starting it again. A virtual preview layout shows only the Studio look.

For example, on a 180-LED controller try this arrangement.

| Strip | Start LED | End LED | Effect | Bands |
|---|---:|---:|---|---|
| 1 | 1 | 60 | Energy in Studio | Kick and Bass |
| 2 | 120 | 61 | Aftershock | Mids |
| 3 | 121 | 180 | Wet Ink | Treble |

Strip 2 runs backwards. The three effects share the controller’s palette, brightness, gains and common styling. Studio’s band switches and the output mixer’s band buttons change strip 1. Its effect roles and preview band meters also refer to strip 1. A gain set to zero silences that band on every strip. Use **Edit strips** in Studio to adjust the remaining strips.

**Remove** on an extra strip leaves a dark gap. Use **Divide evenly** to fill it. **Use one effect** returns to a single look after saving. Before saving, **Restore split** recovers the draft. Save a single look before reserving WLED native mode. Strip effects require a single row of WLED pixels. Govee LAN controls the whole light in one colour.

## Advanced output settings

### Playback

| Control | How to use it |
|---|---|
| **Brightness ceiling** | Caps this destination independently of its presets. Starts at 100%. Use a lower ceiling for a small accent strip. Master brightness and the look’s brightness also affect the result. |
| **Check controller latency** | Enabled initially for WLED. During active playback the host periodically checks the round trip to this controller. See Diagnostics for the evidence behind a warning. |
| **Release after silence** | Starts at 1,150 ms. Adjustable from 0 to 10,000 ms in 10 ms steps. Keeps the output sending during short quiet gaps. The effect itself can go dark. |
| **Change effect** | **Crossfade** blends from the previous frame. **Sweep right** and **Sweep left** reveal the next look sideways. **From centre** opens outwards. **Dissolve** changes scattered pixels. **Dip to black** fades down before revealing the new look. |
| **Transition time** | 0–5,000 ms in 10 ms steps. Zero, the default, switches immediately. Try 500 ms to see the selected transition clearly. It applies to look changes. |

If a WLED scene flashes between tracks, check **Diagnostics → Silence releases**. When a song ends, SpinFX can keep sending dark frames during the hold. Once it releases, WLED’s own realtime timeout determines when its local scene comes back. Extra visual delay can also affect the observed timing. For a four-second gap, try a five-second hold and repeat the same change. A longer hold also delays the return to WLED after a genuine pause. **Stop output** ends SpinFX sending immediately. WLED can still wait for its timeout.

### Wiring and strip ranges

**Panel rotation** turns a matrix clockwise by 0°, 90°, 180° or 270°. **Flip rows** exchanges top and bottom. Start with 0° and Flip rows off. Make one adjustment at a time with a recognisable asymmetric picture.

**Strip ranges** is for one-row outputs. Leave it blank to use every LED and clear it before switching to a matrix. Enter up to 32 non-overlapping ranges in a maximum of 384 characters. Count from LED 1 and include both endpoints. A descending range runs in reverse. LEDs outside the list receive black.

For two runs of 60 LEDs connected end to end, try `1-60,120-61`. The first run goes forwards and the second backwards. Under **Segment mapping**, choose how much of the effect each run receives.

- **Span in sequence** treats the listed runs as one continuous path. A single beam crosses the first run and then travels back along the second.
- **Repeat on each** fits an entire copy to each range. Both runs show their own beam at the same time.

These ranges specify where finished pixels go. To give the two runs different sounds, use separately driven Creator layers and check the zones before applying additional wiring changes.

## Read WLED and reuse its segments

Open **WLED inspector → Inspect controller**. The inspector makes a one-time local request for WLED’s state and information. It does not save to WLED, start output or keep polling. **Refresh snapshot** reads the current values again. If the combined report is unavailable, try **Check** for basic device information.

Read the name, version and LED count first. **Realtime active** can include the protocol and sender. Check that it is yours. **Override for this stream** or **Persistent override** may put a local scene ahead of incoming pixels. WLED power, brightness, estimated milliamps and the limiter appear when reported. Estimated current is useful context. It is not a measurement of supply capacity.

Open **What to check in WLED** for values that the live report may omit. In WLED, look under **Config → Sync Interfaces** for realtime options. Names can vary by firmware.

| Symptom | Check |
|---|---|
| WLED keeps its local scene | Power, brightness, **Receive UDP realtime**, Live override and competing senders. |
| Colours land on the wrong LEDs | **Use main segment only**, **Realtime LED offset** and **Respect LED Maps**. Avoid applying the physical mapping twice. |
| Small fades disappear or brightness jumps | WLED master brightness, forced maximum brightness and whether gamma correction is being applied in both applications. |
| A scene appears between songs | Compare the silence hold, WLED realtime timeout, input gaps and release counter. |
| WLED never returns to its scene | Check for another active sender or an indefinite realtime hold. The inspector flags 65,000 ms as an indefinite WLED timeout. |

### Create from segments

1. Save the matching address and LED count. Use **one row** with **Strip ranges** empty. Inspect again after changing settings.
2. Under **WLED segments**, select one to eight separate active sections. The position bar shows their locations. Assignment follows LED order, regardless of selection order.
3. Choose **Create from segments**. Confirm only after checking that WLED accepts the full strip with zero realtime offset and no extra LED map. Protect any unsaved Creator work when prompted.
4. In Creator, review each layer’s **Sound** and **Zone**. Name and save the design. Choose **Open in Studio**, preview the result, then apply when ready.

For a straight 180-pixel strip, three WLED segments starting at 0, 60 and 120 and stopping at 60, 120 and 180 become LEDs 1–60, 61–120 and 121–180 in Creator. The starting layers are a Kick beam, Bass level bar and Mids laser fan. A fourth section gets Treble glitter and the sequence then repeats. You can change all of them.

The importer needs straight, independent sections. Overlaps, grouping, spacing, offsets, mirror, reversal, frozen or switched-off segments, active overrides and custom maps can block reuse. For these or a matrix, draw zones manually. The design copies boundaries only. It will neither follow later WLED segment edits nor copy WLED presets. Unselected sections can go black when the design runs.

## Mix sound across controllers

Tap a controller name in **Output mixer** to edit that device. A row shows the protocol, switch state and saved effect. **Enabled** means the output is allowed to send. A device can be enabled while unreachable or waiting for audio. **Stopped** stays stopped when a mix is applied. **Native** leaves pixel generation to WLED.

### Set up three different parts of a room

1. Put a WLED strip on the wall, a second beside the TV and a small accent light behind the sofa. Check that the rows appear in that order. Choose an appropriate saved look for each.
2. Select **Split bands**. The wall receives Kick and Bass, the TV receives Mids and the accent receives Treble. **Reverse split** reverses the assignment list. Read the selected buttons in each row before applying.
3. Check the notes beneath each light. A four-part effect might have no movements assigned to its new bands. Use **Follow bands** where you want the silent movements to respond. Leave a deliberate silence alone.
4. Set **Brightness** for each destination. Open **Gains** on the accent and try Treble at 70% if the high notes dominate.
5. Review the change count and choose **Apply mix**. Enabled rows can change immediately. Choose **Discard** instead to abandon the pending mixer changes.

| Outputs | **Split bands** in row order |
|---|---|
| 1 | Choose the bands directly in its row. |
| 2 | Kick + Bass, then Mids + Treble. |
| 3 | Kick + Bass, then Mids, then Treble. |
| 4 | Kick, Bass, Mids, Treble. |
| 5–8 | Repeat the four-band sequence from row five. |

**All sound** makes all bands available across the rows. These shortcuts change band selection only. They retain gains, brightness and movement assignments. In a single row, tap **Kick** with **All** active to isolate it, then tap **Bass** to combine the two. Tap a selected band to remove it. **All** or removing the last band restores all four.

### Gains, routing and conflicting edits

**Gains** allows 0–300% per sound. **Reset gains** restores 100% on that output. A dashed selected button has zero gain. **Mute** takes all four response gains to zero. It leaves the speaker audio and output switch alone. An effect can retain background light. **Unmute** uses the previous gains in this tab if available, otherwise 100%.

**Follow bands** redistributes movements across the selected bands with non-zero gain. Choosing Kick and Bass gives four built-in roles Kick, Bass, Kick, Bass. Selecting Mids alone gives all four Mids. For a Creator design it assigns visible layers in order. If there are fewer active layers than bands, each active layer follows the selected mix. Muted and zero-opacity layers keep their sources. **Undo routing** restores the saved assignments.

Mixer edits remain pending until **Apply mix**. A separate Studio draft may still contain the earlier mix. If you keep the draft, review its bands and gains before applying it later. **Use saved** resolves a changed row by taking its current saved settings. Check other rows again before applying. Preset library copies remain unchanged.

## WLED native effects

Use this route for an effect generated by WLED on the controller. The external Music Assistant plugin supplies audio features. Creator, Studio’s pixel settings and the direct output frame rate do not draw this effect.

1. Save the WLED address. Finish any mixer changes and open **WLED native effects → Reserve for WLED**. Confirm the correct destination. SpinFX stops direct pixels there and locks that output. Other outputs can continue.
2. Wait for WLED to return to its scene. In Music Assistant, add the experimental **WLED Audio Sync** plugin under **Settings → Plugins**. Note its zone port.
3. In WLED, find **Config → Usermods → AudioReactive → Sync** where available. Choose **Receive**, match the zone port and select an audio-reactive WLED effect.
4. In Music Assistant, join the light player to the playing Sendspin group. Use only one sender per zone. Check the physical strip. SpinFX cannot verify that the external plugin is playing.
5. To return to Studio, leave the audio sync zone first. In Outputs choose **Release reservation**. The output stays stopped until you choose **Start output**. Release the reservation before changing the address or protocol.

## Govee LAN companion light

Check whether the exact model offers **LAN Control** in Govee Home. Turn that option on, switch the lamp on and set a comfortable brightness there. Find its private IPv4 address. A missing LAN Control switch can indicate that the model or firmware lacks support.

Choose **+ Add output → Govee · LAN**. Enter the lamp name and address manually. Try **Virtual LEDs** 180, **Rows** 1 and **RGB** under **Virtual canvas**. Save the output. Choose an effect with changing colours, apply it and start output. Confirm at the lamp while audio plays. There is no Govee discovery or delivery acknowledgement in this route.

SpinFX draws the effect on the virtual canvas and uses brighter pixels to choose a representative RGB colour for the whole lamp. **Render FPS** changes how often the virtual effect is calculated. The lamp still receives at most five changes per second. Brief glitter can fall between updates. Try a sustained Bass layer or a longer trail for a steadier result. Use Studio’s **whole-light preview** swatch to judge colour.

The sender uses local UDP port 4003. It sends a colour command only. A lamp may leave its own scene or rescale brightness. If a colour stays the same, SpinFX can skip the update. If the frame is black, the band is silent, the level is zero or output stops, the last colour may remain visible. Use Govee Home to switch the lamp off or restore a scene. If nothing changes, check power, LAN Control, the saved address, local connectivity and any other app controlling the same light.


<a id="chapter-8"></a>

# Diagnostics

## Capture the problem while it happens

Open **Diagnostics** and select the affected output. The input is shared. The output figures and controller check belong to the chosen destination. If several rooms are running, check the controller name each time you switch.

1. Play a familiar recording you have permission to use, with a steady beat and a quieter passage. Keep the same effect and brightness for the comparison.
2. Run the output for at least 75 seconds of continuous sound. Check the four summary readings. **Input** names the active source. **Sending** is the recent send rate. **Longest gap** is the largest recent interval between outgoing frames. **Audio drops** counts discarded audio blocks.
3. Choose **Copy report** while the problem is visible. Paste it into a private note and record the effect, device, WLED version and what you saw. If the problem happens between tracks, take a second report immediately after the change.
4. Change one setting and repeat the same test. Compare how much the counters increased over equal periods. A total left over from earlier playback can make a recovered system look faulty.

The copied report contains input and output readings, controller latency when available, the app version and an update value. The update value is a browser timing reference, not a calendar timestamp. Review controller addresses, group names and error messages before sharing. **Copy report** needs fresh data and browser clipboard access. If unavailable, bring the page to the foreground and wait for live readings. You can also record the relevant lines manually.

## Audio input

### Source and clock

| Line | Meaning and next check |
|---|---|
| **Source** | The feed currently supplying the analyser. Look for **Sendspin**, **ToothSpin · lights only**, **ToothSpin · direct**, **Local PCM**, **Room microphone** or **Browser tab**. **Waiting for sound** indicates no recent input. |
| **Sendspin** | Main player connection. **Disconnected** can be expected if disabled. **Connected** means the connection is up. **Synchronized** means the clock is aligned. Check moving levels separately. |
| **Main group** | The group reported for the main player. A dash means none is reported. Check that the selected playback destination includes the lighting player. |
| **Music timing** | **Off**, **Waiting for Sendspin**, **No markers · local hits only**, a list of available marker types or a local-only tab status. Check this before expecting Creator’s scheduled triggers to fire. |
| **Hits / beats / bar starts** | Counts of server timing events. A bar start can also count as a beat. A zero bar count alongside regular beats can mean the server sends beats alone. |
| **Late markers** | Timing events that missed their useful window. SpinFX skips markers more than 100 ms behind the audio position to avoid a visibly late flash. Check whether the count keeps rising. |
| **Receiver measured** | Identifies the player used by Stream changes. It switches to the lights-only player when that route is selected. For a local source, Sendspin intervals may belong to earlier playback. |
| **Start to first decoded block** | Most recent completed interval between the receiver’s Start event and the first usable decoded samples. |
| **Resume after end or clear** | Most recent completed interval from an End or Clear event to delivery of new audio to the analyser. The label identifies which event started it. |

Timing availability relies on recent or queued events. If no next marker is queued, a beat can expire after 2.5 seconds and a transient after five seconds. A bar start can stay available for up to 12 seconds while the beat schedule continues. Losing the beat schedule also removes bar availability. A layer set to **Stay dark** waits for its specified timing. **Follow local hits** can continue responding to locally detected attacks.

### Stream health and fallback inputs

| Line | Meaning and next check |
|---|---|
| **Main disconnects** | Number of main player disconnects and age of the latest. An increase at the moment of a fault points towards a connection interruption. |
| **Main starts / ends / clears** | Separate totals for new streams, completed streams and instructions to clear queued audio. A track change or seek can change these without disconnecting. |
| **Main stream event** | Latest event and time since it happened. Compare this with the moment the lights changed. |
| **Last input block** | Seconds since the measured receiver delivered samples. During continuous playback the age should stay short. A shared tab supplies levels separately, so use its meters to check it. |
| **Lights-only player** | **Off**, **Connecting**, **Syncing**, **Player ready**, **Receiving audio**, **In standby** or **Retrying**. Standby can mean a shared tab or main player has priority. |
| **Lights-only blocks** | Audio blocks handled by the separate silent player. Expect zero if it has never been used. |
| **Lights-only drops** | Blocks discarded on that player. Check its independent offset and feed if this rises. |
| **Lights-only disconnects** | Count and age of the latest interruption to that separate player. |
| **Lights-only issue** | Current error for the silent player. Look here even when the main player is healthy. |
| **Format** | Reported audio format. Sendspin can use FLAC or PCM. Direct Bluetooth supplies decoded PCM. A shared tab displays **Bands** because it sends measurements. |
| **Sample rate** | Audio samples per second. Common values are 44,100 and 48,000. A tab supplies precomputed levels, so an earlier sample-rate value may remain. |
| **Audio blocks** | Delivered blocks for the reported receiver. Sendspin divides its stream into roughly 60 analysis blocks per second. This is independent of LED frame rate. |
| **Dropped blocks** | Blocks skipped when too late or when the queue is full. Recheck a large negative visual offset, host load and delivery from the server. |
| **Late blocks / queue drops** | The first count is audio too old to use by the time it was due for analysis. The second counts audio that could not be queued. Compare the change over a minute. A one-off skip after a seek has a different cause from a count that rises steadily during a song. |
| **Peak playout lateness** | Largest delay after the receiver's scheduled processing time in milliseconds, including expired blocks. A previous pause can leave a high peak. Check whether the late count is still rising. This number does not measure Wi-Fi latency to WLED. |
| **Decode errors** | Audio packets the decoder could not use. Compare another permitted recording and format. Check whether the count rises on one source or every source. |
| **Microphone** | State of the optional host microphone. If enabled, it can take over when higher-priority audio ends. |
| **UDP receiver** | **Listening** means the local PCM receiver is open. Check sender address, packet format and current Source to confirm actual audio. |
| **Input levels** | Kick, Bass, Mids and Treble, in that order, before the selected look’s mix. Compare with **Studio → Sound mix → After mix** to find muted or excluded bands. |
| **Issue** | Current input error. **None** means there is no current error message. Historical drops, disconnects or timing problems may still be visible above. |

## Stream changes

Open **Why did the track take a while?** and check the receiver name. **After start** measures the time until decoding begins successfully. **After end** or **After clear** measures the time until the analyser receives new samples. Before a completed measurement, **After a gap** can show a dash. A clear can leave some old audio queued. That old material does not qualify as a resumption.

- **Short After start, long After end**. Compare a local file and the same group. The time before the new stream starts, a deliberate pause or the playback schedule may account for the difference.
- **Long After start**. Check the network feed to the host, decoding errors and host load. Repeat on another recording.
- **Neither value changes**. A continuous stream can cross a track boundary without either event. Check whether the input levels and output remain active.

The counts under these readings explain how many starts and resumptions have been timed. Pauses and seeks can count too. The latest readings stay in memory. They exclude time from your tap to the first server event, speaker buffers and the physical LED response. Do not add the two readings together. They can overlap or come from different transitions.

## Output timing

Read these values while the controller is running. **Sending**, **Shortest gap**, **Longest gap** and **Repeated frames** describe a recent window of up to five seconds. Event totals cover the current output run and can persist across a look change. A deliberate silence release clears the recent timing window so the whole pause does not count as a stalled frame.

| Line | Meaning and next check |
|---|---|
| **Controller** | Address for the selected output or **Unassigned**. Compare with the device name and address under Outputs. |
| **Live effect** | The saved effect or composition actually assigned to that destination. Studio may be showing an unapplied draft. |
| **Target** | Requested WLED frames per second. A 60 fps target implies about 16.7 ms between frames. At 40 fps it is 25 ms. |
| **Sending** | Rate calculated from recent local sends. It can fall to zero when there has been no send for about 300 ms. It cannot confirm that every frame reached the strip. |
| **State** | What the sender is doing now. See the states below. |
| **Silence hold** | Saved wait in milliseconds before releasing the controller following silence. Compare this with the gap between tracks. |
| **Shortest gap** | Smallest recent interval. A very short interval beside a long one can mean uneven spacing even when the average looks good. |
| **Longest gap** | Largest recent interval. A gap of 100 ms at 60 fps spans roughly six nominal frame intervals. |
| **Total frames sent** | Successful local sends since this output run began. Watch for increases while playing. |
| **Full-strip red frames** | Count and age of frames where every outgoing LED was strongly red. It accounts for an RGBW white contribution. A red design can legitimately raise this figure. |
| **Gaps ≥ 100 ms** | Count and age of large pauses between consecutive active sends. An intentional release is excluded. |
| **Last long gap** | Duration of the latest qualifying pause in milliseconds. Unlike the recent maximum, it remains visible after the five-second window moves on. |
| **Silence releases** | Number and age of occasions when an active sender released after silence. Watch this during track changes. |
| **Output errors** | Count and age of failed local send attempts. Check the saved destination and the current error below. |
| **Repeated frames** | Identical outgoing frames out of the recent total. Quiet music, black frames and sustained looks can legitimately repeat. Compare a visibly moving pattern. |
| **Last send** | Seconds since the sender last issued a frame. A growing age is expected after release. |
| **Issue** | Current sender error, if present. It cannot report every problem downstream of the host. |
| **Last sent pixels** | A sample of the last outgoing image. Compare with the physical LEDs and Live effect. The picture can disappear once sending pauses. |

### Interpret State

**Stopped** means the switch is off. **Reserved for WLED** blocks direct output for a native effect. **Waiting for audio** means no frame has gone out yet. **Sending colour** and **Sending black** describe recent frames. Sending black during a track gap can be exactly what keeps WLED from showing a local scene.

**Released after silence** means SpinFX stopped the stream after the hold. **Send overdue** indicates about 300 ms or more since the last active WLED send without a normal release. **Output error** directs you to Issue. **Holding colour** is normal for a Govee lamp between changes.

### Govee differences

For a Govee destination, **Protocol** reads **Govee LAN · UDP 4003**. **Target** is up to five changes per second. **Sending** counts colour commands per second and **Last RGB sent** shows red, green and blue values. **Longest gap** reads **On change**. Repeats, full-strip red frames, short and long gap counters and the WLED latency panel are omitted. A quiet lamp may keep its last colour. Check the lamp itself for delivery.

## Controller latency

This panel measures the round trip from the SpinFX host to the selected WLED controller. Each active destination is checked separately. The check runs on the host, so closing Studio or opening another screen does not change the measurement workload. It cannot measure the time from a drum hit to the LED, speaker delay or whether an individual pixel packet arrived.

| Reading | Interpretation |
|---|---|
| **Median** | Middle reply time. A high value means slow replies are frequent. |
| **95th percentile** | A value near the slow end of the sample. A high result alongside a low median suggests intermittent spikes. It appears after at least 16 replies. |
| **Over 100 ms** | Replies taking more than 100 ms, shown against the number received. |
| **Replies** | Valid replies out of attempts. A missing reply is excluded from the delay calculation. |
| **Current set** or **Last completed set shown** | Tells you whether the displayed values are being collected or describe the last completed decision. Watch progress before comparing a setting change. |

### When a warning appears

After about five seconds of continuous playback, SpinFX requests a reply roughly every 1.5 seconds. A set has 20 attempts and needs at least 16 valid replies. A set counts as delayed if either condition is met.

1. The median is at least 65 ms.
2. Replies over 100 ms appear in both halves of the set, at least six seconds apart, and either five or more replies exceed 100 ms or the median is at least 30 ms.

One slow set produces **Checking again**. Two consecutive slow sets produce **Repeated delays**. A healthy set clears the warning. Three consecutive misses, five misses in one set or stale data interrupt confirmation. A single spike cannot raise the warning. A change of target address or frame rate starts a fresh comparison. No network setting, frame rate or visual offset is changed automatically.

**Waiting** means fresh output data is needed. **Paused**, **Off** and **Local test** indicate a stopped output, disabled check or loopback target respectively. **Waiting for music** appears during silence, a hold or interruption. **Starting** is the warm-up. **Measuring** means replies are being collected. **Inconclusive** means too few valid replies. Leave network protections in place if ping is unavailable. **No sustained delay** means the sample stayed below the warning criteria overall. Individual spikes can still occur.

## Troubleshoot by symptom

### The strip stutters even though Sending is near 60 fps

1. Check the active input, rising audio drops and the selected group. Confirm that the Studio preview is also moving. A browser preview may run at a lower rate than the actual output.
2. Compare the shortest and longest gaps and **Gaps ≥ 100 ms**. If they rise, try **Outputs → Target FPS** at 40 and compare the same passage. Restore the original rate if it does not help.
3. Open **Outputs → Check**. Verify live DDP and the sender. Avoid two lighting applications driving one controller. Compare WLED’s own reported frame rate against the SpinFX send rate.
4. Use **How to fix it** on a warning, or expand **How to fix uneven movement**. Check the controller’s Wi-Fi signal and channel use at its physical location. If available, compare Ethernet. With compatible WLED firmware, test **Disable WiFi sleep**.
5. For a congested 2.4 GHz network, compare a 20 MHz channel width and a quieter available channel among 1, 6 and 11. Record the old setting first. Router changes can briefly disconnect other devices. Change one variable and wait for two fresh sets before deciding.

A consistently early or late beam with smooth movement is a different symptom. Use **Audio → Visual offset in ms** in 10–20 ms steps. Positive delays the lights. Adjusting a fixed offset cannot even out random gaps.

### The strip turns red or cycles through colours between tracks

Capture a report before the track ends and again straight after the colour change. If **Full-strip red frames** increases, inspect the actual saved palette, transition and outgoing pixel sample. If the count stays unchanged while **Silence releases** increases, WLED may have returned to its own scene. Compare the gap with **Release after silence** and WLED’s realtime timeout.

For a short recurring gap, increase the hold just beyond the observed gap, up to 10,000 ms, and retest. A longer hold keeps SpinFX in control longer after a genuine stop in the audio. If releases and red frames both stay unchanged, check for another sender, lost delivery, a WLED restart or a controller-side scene. A colour change alone cannot establish a Sendspin disconnect. Look for an increase in **Main disconnects** or **Lights-only disconnects**.

### The meters move but one output stays dark

Check **Live effect**, the selected address and **State**. Confirm the output is enabled and free of a WLED reservation. Compare **Input levels** with **After mix**. Check zero gains, muted Creator layers, strict marker triggers, opacity, brightness ceiling and master brightness. Try a simple All sound look at modest brightness. If outgoing pixels change while the strip stays dark, inspect WLED power, live override, realtime reception and mapping. For Govee, check its own power, LAN Control and last RGB command.

## Feedback and support

Open **Feedback** beside the connection indicator on any of the six screens. On smaller displays, look for the yellow speech bubble with a waveform. **Diagnostics → Report a bug** opens the same window with the bug form selected. Opening feedback leaves the lights, music and unsaved look alone.

### Pick the right topic

| Topic | When to use it | Helpful details |
|---|---|---|
| Report a bug | A control fails, an effect stutters or a track change interrupts the lights. | What you expected, what happened, which effect and how to reproduce it. Say whether the preview and the physical lights behaved the same way. |
| Request an effect | You have an idea for a new movement. | Strip or matrix, approximate size, where light starts and how each sound should change it. A written description is enough. |
| Suggest a feature | You want a new setting, workflow, device or connection. | What you are trying to achieve and which steps you use today. |
| Beta feedback | Share an overall impression of the release. | A detail worth keeping and the first thing you would change. |
| Get help | You need help with a setup or a particular step. | Your host, input type, controller model, the last successful step and what you tried next. |

### Write and submit a report

1. **Browse issues** opens existing reports in a new tab. If there is already a matching issue, add your observations there. **Read the manual** opens the user guide on GitHub.
2. Write up to 4,000 characters in the notes box, or leave it empty and go straight to the GitHub form. Each topic has its own draft in this tab. Switching topics or closing feedback keeps your notes. **Clear** removes the selected topic’s draft and its timing summary. Reloading or closing Studio discards all drafts.
3. For a bug, beta feedback or help, you can select **Include a timing summary**. Check the reading before sharing it. If you only want the summary, leave your notes empty.
4. Choose **Copy notes** or **Copy summary**. The clipboard receives your notes, the SpinFX version and any selected timing summary. If the browser blocks automatic copying, Studio selects the draft in a second box. Use the device’s normal Copy command.
5. Choose **Open GitHub form**. Sign in to GitHub if prompted. Add a descriptive title, paste the draft into **Your notes** and fill in any extra information. Check for private details, then submit the issue on GitHub when ready.

Opening the form sends no notes or diagnostics in the link. Copying a draft leaves it on your device’s clipboard, which may sync to your other devices. Changes after copying require another copy. A submitted GitHub issue and any attachments are public.

### What the timing summary contains

The summary takes a single reading from the selected output. **Refresh** captures another reading. Switching topics, clearing or closing the window removes this reading. If Studio has no recent data for the correct project and output, wait until the connection is healthy and try again. You can always type a report without the summary.

- For Sendspin, look for audio block, drop, decode error and disconnect counts. When timing events are available, you can compare the wait for the first decoded block with the interval after a gap.
- For WLED, the summary can include target and actual frame rates, gaps, repeats, red frames, hold time, releases and controller latency. For Govee, the change rate is more useful because it only receives a command when its colour changes.
- The summary omits addresses, group names, device names, song information, custom designs and raw error messages. You can add a built-in effect name yourself. Review anything you type, paste or attach.

**Copy report** in Diagnostics still produces the full report for private troubleshooting. It can contain network addresses, group names and other identifying details. Keep that copy private. For a public issue, use the shorter timing summary and remove personal details from screenshots.


<a id="chapter-9"></a>

# Control reference

Each entry gives the setting on a fresh profile, followed by its choices or its numeric range and increment. A template or saved look can supply different starting values. Settings for individual effects follow their artwork in the next chapters. The gradient, zones, band roles, controller addresses and other direct controls are explained in their own screen chapters.

## Lit sections & glitter

Advanced / 12 controls

### Lit sections

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Lit width** | 100% | 5 to 100% · step 1% | Keep part of each section dark. Start at 35% for narrow islands of light. Limit how much of each section can light up. Try 35% for small pools of light with dark gaps between them. |
| **Sections** | 1 | 1 to 16 · step 1 | Divide the strip into equal sections. Try 4 with Lit width at 35% to give each section its own patch of light. |
| **Position** | 50% | 0 to 100% · step 1% | Set the starting position in each section. 0% starts at the left. At 100% there is no room to move right. |
| **Move on sound** | Off | Off · Kick · Bass · Kick or bass · Mids · Treble | Slide each window across the strip as this band rises. Try Mids with Position at 10%. Slide the light right as the sound rises. Try Mids with Position at 0% and Lit width at 35% to follow a vocal phrase. |
| **Fade edges** | 12% | 0 to 50% · step 1% | Fade the sides of each lit area. Use zero for sharp edges or raise it if the light looks too abrupt. |
| **Black out dim pixels** | 0% | 0 to 90% · step 1% | Remove faint background light before brightness is applied. Try 15% to make the beat clearer. Remove dim parts of the effect before adding glitter. Try 15% for deeper gaps or lower it if quiet notes vanish. |

### Hit glitter

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Trigger** | Off | Off · Kick · Bass · Kick or bass · Mids · Treble | The selected band must be active in Sound mix. Choose what makes sparks appear. Kick or bass listens for a new hit in either band. Keep the chosen bands on in Sound mix. |
| **Spark density** | 4% | 1 to 25% · step 1% | On 180 LEDs, a 4% setting allows up to seven sparks. Set how many LEDs can sparkle on each hit. At 4% on 180 LEDs, up to seven new sparks can appear. |
| **Spark lifetime** | 210 ms | 50 to 900 ms · step 5 ms | Choose how long sparks take to fade out. Shorten it for clear gaps between beats or increase it for a longer shimmer. |
| **Spark colour** | Last palette colour | Last palette colour · First palette colour · White · Ice blue · Warm gold | Match the first or last colour of your palette. Try Warm gold on a blue background to make the sparks stand out. |
| **Where to sparkle** | Whole strip | Whole strip · Inside lit sections · In the gaps | Choose whether sparks can fill the dark spaces. Use a width below 100% to create gaps. Choose where sparks appear. For sparks in the gaps, first lower Lit width below 100% to create space. |
| **Sensitivity** | 55% | 1 to 100% · step 1% | Raise this if soft hits never produce sparks. Lower it if too many small changes trigger glitter. |

## Colour & balance

Advanced / 14 controls

### Colour

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Background** | #354277 | Colour picker · RGB hex | Pick the colour to use behind the effect. Raise Background level above zero to see it. |
| **Background level** | 0% | 0 to 100% · step 1% | Set to zero to keep dark gaps between flashes. Raise it a little for a continuous glow behind the moving lights. |
| **Background blend** | Fill shadows | Fill shadows · Add · Empty pixels · Screen · Lighten | Add mixes all channels. Empty pixels fills only unlit pixels. Screen preserves bright detail. Empty pixels colours only the gaps. Add brightens the whole image. Try Screen to keep detail in bright areas. |
| **Saturation** | 100% | 0 to 200% · step 1% | Zero converts to grey. Above 100% pushes colours further away from grey. Start at 100% for the original colours. Lower it towards grey or raise it for more vivid colours. |
| **Hue shift** | 0° | -180 to 180° · step 1° | Rotate the effect colours without editing the palette. +120° takes red to green. Change all the colours together without editing the palette. Try +120° to turn red into green. |

### Colour motion

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Hue rotation** | 0°/s | -90 to 90°/s · step 0.5°/s | Spin through the colour wheel. A rate of 12° per second loops in 30 seconds. Change hue continuously. At 12° per second the original colours return after 30 seconds. Use zero to stop. |
| **Motion source** | Bass | Sub & kick · Bass · Mids · Treble · Beat envelope · Overall level | Choose what drives Audio hue and Audio drift. Try Beat envelope for pulses or Overall level for smoother changes. |
| **Audio hue** | 0° | -180 to 180° · step 1° | Change colours as the selected sound gets louder. Try 30° for a small shift that returns as the sound fades. |
| **Audio drift** | 0%/s | -100 to 100%/s · step 0.5%/s | Add movement when the selected sound gets louder. Use a negative value to slow down or reverse Continuous drift. |
| **Motion smoothing** | 100 ms | 20 to 1000 ms · step 5 ms | Set how closely Audio hue and Audio drift follow each note. Increase this if the movement feels twitchy. |

### Balance

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Gamma** | 1 | 0.5 to 3 · step 0.05 | Above 1 deepens midtones. Below 1 brings out faint detail. Try just above 1 if the gaps look too bright. Below 1 reveals faint details, while 1 keeps the original brightness. |
| **Red gain** | 100% | 0 to 150% · step 1% | Lower this if whites look too red. At 100% SpinFX leaves the red channel unchanged. |
| **Green gain** | 100% | 0 to 150% · step 1% | Lower this if whites look too green. At 100% SpinFX leaves the green channel unchanged. |
| **Blue gain** | 100% | 0 to 150% · step 1% | Lower this if whites look too blue. At 100% SpinFX leaves the blue channel unchanged. |

## Layout & trails

Advanced / 9 controls

### Layout

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Pixel groups** | 1 px | 1 to 64 px · step 1 px | Average adjacent LEDs into blocks. A short final group stays on its own row. Give neighbouring LEDs the same colour. Try 3 for chunky blocks or 1 for fine detail. |
| **Copies per row** | 1× | 1 to 12× · step 1× | Repeat the full pattern across each row. Try 2 for matching halves or 1 for a beam that crosses the entire strip. |
| **Starting position** | 0% | -100 to 100% · step 0.1% | Move the pattern along each row. At 50% it shifts half a row and wraps around the end. |
| **Continuous drift** | 0%/s | -100 to 100%/s · step 0.5%/s | Move the whole pattern continuously. At 10% per second it travels the length of the strip in ten seconds. |
| **Panel slant** | 0% | -100 to 100% · step 1% | Slide the bottom row sideways relative to the top. Use this on a matrix to turn vertical lines into diagonals. |

### Trails

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Horizontal blur** | 0 px | 0 to 24 px · step 1 px | Blend nearby LEDs within each row. Ends stay separate. Blend adjacent LEDs along each row. Keep it low to separate laser beams or raise it to soften their edges. |
| **Vertical blur** | 0 px | 0 to 12 px · step 1 px | Blend neighbouring rows on a matrix. Increase this to soften horizontal lines. It has no effect on a single row. |
| **Fade in** | 0 ms | 0 to 400 ms · step 5 ms | Soften the start of each flash. At 50 ms a pixel reaches half its target in 50 ms. Use zero for an immediate response. |
| **Afterglow** | 0 ms | 0 to 1200 ms · step 5 ms | Leave light behind moving shapes. Set 100 ms to halve the light every tenth of a second as it fades to black. |

## Motion & modulation

Advanced / 20 controls

### Live colour

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Colour follows sound** | Off | Off · Ratio · Hue · Spectrum | Ratio compares lows and highs. Hue turns with bass strength. Spectrum changes individual colours from low to high. Choose an effect that uses the palette. |
| **Colour blend** | 80% | 0 to 100% · step 1% | At zero you keep your original gradient. Start near 60% for subtle changes. |
| **Colour glide** | 160 ms | 0 to 2000 ms · step 10 ms | Lower for quick flashes. Raise towards 500 ms for slowly changing colour. |
| **Keep my colours** | Off | Off · On | Move through your own colour stops instead of introducing new hues. A single solid colour will stay the same. |

### Motion

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Colour cycle** | 0 hits | 0 to 16 hits · step 1 hits | Advance the palette after this many detected hits. Try 4 for a change every fourth beat. Zero stops this. |
| **Time scale** | 1× | 0.1 to 3× · step 0.01× | Animation speed independent of audio analysis. Play the animation at its original speed at 1×. Try 0.5× for slower movement while sound analysis keeps its usual pace. |
| **Wave period** | 4 s | 0.5 to 30 s · step 0.1 s | Set how long one Slow wave takes to rise and fall. This applies when a modulation source is set to Slow wave. |
| **Gradient roll** | 0%/s | -100 to 100%/s · step 1%/s | Move through the gradient and back continuously. Use zero to hold it still or a negative value to reverse the first sweep. |

### Modulation 1

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Source** | Off | Off · Sub & kick · Bass · Mids · Treble · Beat · Overall level · Slow wave · Pitch | Pitch tracks 55–1760 Hz. Enable pitch tracking under Audio first. Choose the sound that changes a setting, or Slow wave for a regular rise and fall. For Pitch, enable tracking under Audio. |
| **Destination** | Motion rate | Motion rate · Intensity · Gradient position · Brightness · Horizontal position | Choose what changes when the source gets louder. Try Beat as the source and Brightness here, then adjust Amount. |
| **Amount** | 50% | -100 to 100% · step 1% | Negative amounts reverse the response. Brightness respects the output ceiling. Try +20% for a subtle change. Negative values reverse the response. Brightness stays within the output ceiling. |

### Modulation 2

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Source** | Off | Off · Sub & kick · Bass · Mids · Treble · Beat · Overall level · Slow wave · Pitch | Pitch tracks 55–1760 Hz. Enable pitch tracking under Audio first. Choose the sound that changes a setting, or Slow wave for a regular rise and fall. For Pitch, enable tracking under Audio. |
| **Destination** | Intensity | Motion rate · Intensity · Gradient position · Brightness · Horizontal position | Choose what changes when the source gets louder. Try Beat as the source and Brightness here, then adjust Amount. |
| **Amount** | 50% | -100 to 100% · step 1% | Negative amounts reverse the response. Brightness respects the output ceiling. Try +20% for a subtle change. Negative values reverse the response. Brightness stays within the output ceiling. |

### Modulation 3

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Source** | Off | Off · Sub & kick · Bass · Mids · Treble · Beat · Overall level · Slow wave · Pitch | Pitch tracks 55–1760 Hz. Enable pitch tracking under Audio first. Choose the sound that changes a setting, or Slow wave for a regular rise and fall. For Pitch, enable tracking under Audio. |
| **Destination** | Gradient position | Motion rate · Intensity · Gradient position · Brightness · Horizontal position | Choose what changes when the source gets louder. Try Beat as the source and Brightness here, then adjust Amount. |
| **Amount** | 50% | -100 to 100% · step 1% | Negative amounts reverse the response. Brightness respects the output ceiling. Try +20% for a subtle change. Negative values reverse the response. Brightness stays within the output ceiling. |

### Modulation 4

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Source** | Off | Off · Sub & kick · Bass · Mids · Treble · Beat · Overall level · Slow wave · Pitch | Pitch tracks 55–1760 Hz. Enable pitch tracking under Audio first. Choose the sound that changes a setting, or Slow wave for a regular rise and fall. For Pitch, enable tracking under Audio. |
| **Destination** | Brightness | Motion rate · Intensity · Gradient position · Brightness · Horizontal position | Choose what changes when the source gets louder. Try Beat as the source and Brightness here, then adjust Amount. |
| **Amount** | 50% | -100 to 100% · step 1% | Negative amounts reverse the response. Brightness respects the output ceiling. Try +20% for a subtle change. Negative values reverse the response. Brightness stays within the output ceiling. |

## Lens & texture

Advanced / 20 controls

### Lens

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Projection** | Original | Original · Accordion · Kaleidoscope · Ripple | Try Accordion for repeated folds or Kaleidoscope for a radial pattern on a panel. Original removes the folds and ripples. |
| **Facets** | 4 | 2 to 12 · step 1 | Choose how many folds, petals or ripples fit on the display. Use fewer on short strips so the shapes stay clear. |
| **Zoom** | 100% | 50 to 250% · step 1% | Zoom in on the centre above 100%. Zoom out below 100% to see reflected copies at the edges. |
| **Lens angle** | 0° | -180 to 180° · step 1° | Turn the picture on a matrix or slide it along a strip. Use Panel rotation in Outputs to correct the physical orientation. |
| **Lens mix** | 100% | 0 to 100% · step 1% | Set how much of the reshaped picture you see. At zero you see the original, even with Audio zoom or Audio swing set. |

### Sound response

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Lens signal** | Beat | Beat · Sub & kick · Bass · Mids · Treble · Overall level | Choose what drives Audio zoom, Audio swing and Audio split. Try Sub & kick for a pulse on each low hit. |
| **Lens smoothing** | 150 ms | 45 to 1000 ms · step 1 ms | Increase this if the lens or tint changes too abruptly. Lower it to follow individual notes more closely. |
| **Audio zoom** | 0% | -65 to 150% · step 1% | Zoom in when the selected sound gets louder. Try a negative value to zoom out on each hit. |
| **Audio swing** | 0° | -180 to 180° · step 1° | Turn a matrix pattern or slide a strip pattern on each hit. Negative values reverse the direction. |

### Duotone

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Duotone mix** | 0% | 0 to 100% · step 1% | Replace the original colours with two tints based on brightness. Try 100% while choosing tints, then blend to taste. |
| **Shadow tint** | #4670ff | Colour picker · RGB hex | Choose the tint for dimmer details. Raise Duotone mix to see it. LEDs that are off stay dark. |
| **Highlight tint** | #ffbb51 | Colour picker · RGB hex | Choose the tint for the brightest parts. A contrasting colour helps the strongest hits stand out. |
| **Colour split** | 50% | 0 to 100% · step 1% | Choose how bright a pixel must be to move between tints. Raise it to reserve the highlight colour for peaks. |
| **Blend width** | 50% | 5 to 100% · step 1% | Narrow the blend for a sharp change between tints. Widen it for a smoother colour transition. |
| **Audio split** | 0% | -75 to 75% · step 1% | Move the colour split with the Lens signal. Try a negative value to spread the highlight tint on each hit. |

### Pixel texture

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Texture** | Off | Off · Ribs · Dot grid · Diagonal · Rings | Add repeating accents over the effect. Try Ribs for stripes or Dot grid on a matrix. Raise Texture depth to see them. |
| **Texture depth** | 55% | 0 to 100% · step 1% | Darken the spaces between accents. Zero removes the texture. Raise it for clearer gaps between dots or stripes. |
| **Spacing** | 5 px | 2 to 48 px · step 1 px | Distance between accents in logical LEDs. Try 3 or 4 on a small matrix. Set the distance between accents in LEDs. Try 3 or 4 on a small matrix, then widen the spacing if it looks crowded. |
| **Accent width** | 100% | 25 to 200% · step 1% | Narrow the stripes or dots below 100%. Raise it to make more of each accent visible. |
| **Texture offset** | 0% | 0 to 99% · step 1% | Slide the texture without moving the underlying effect. At 50% it moves half the distance between accents. |

## Sound & beats

Advanced / 12 controls

### Input

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Response gain** | 0 dB | -24 to 24 dB · step 0.5 dB | Raise this if the lights barely move. Lower it if every note fills the strip. |
| **Noise gate** | 0% | 0 to 95% · step 1% | Raise this until room noise stops triggering the lights. Lower it if quiet notes disappear. Zero switches the gate off. |
| **Gate hold** | 60 ms | 0 to 600 ms · step 5 ms | Keep the gate open across short gaps. It closes at 75% of the opening threshold. Keep the gate open through short gaps in a phrase. Increase this if quiet words keep getting cut off. |
| **Extra visual delay** | 0 ms | 0 to 5000 ms · step 5 ms | If the lights move before the sound, add 20 ms at a time. This delay applies to this look after the Audio offset. |

### Dynamics

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Extra attack** | 0 ms | 0 to 500 ms · step 5 ms | Slow the rise of level and frequency meters. Zero follows the source. Control how quickly the levels rise. Keep this near zero for sharp kicks or increase it to soften sudden flashes. |
| **Extra release** | 0 ms | 0 to 1000 ms · step 5 ms | Keep levels up briefly after a sound fades. Shorten this if fast notes seem to merge into one. |
| **Response curve** | 1× | 0.25 to 3× · step 0.05× | Start at 1. Go below 1 to reveal quiet notes or above 1 to make the loudest beats stand out. |
| **Compression** | 0% | 0 to 100% · step 1% | Bring quiet sounds closer to loud ones. Reduce this if you want clearer gaps between beats. |

### Beats

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Beat detector** | Automatic | Automatic · Spectrum rise · Kick and bass · Treble · Volume rise | Try Kick and bass for drums or Treble for hi-hats. Keep that band on in Sound mix so the detector can hear it. |
| **Beat sensitivity** | 1× | 0.25 to 4× · step 0.05× | Raise this for missed beats. Lower it if a single beat produces several flashes or quieter sounds trigger the effect. |
| **Minimum beat gap** | 175 ms | 50 to 800 ms · step 5 ms | Ignore new hits for this long after each beat. Increase it for double flashes or shorten it for rapid drums. |
| **Beat decay** | 150 ms | 20 to 1500 ms · step 5 ms | Time for a detected accent to fall to about 37% of its peak. Independent of meter release. Set how long a beat stays visible in effects that follow it. Shorten for crisp pulses or increase for a gentler fade. |

## Equaliser

Advanced / 9 controls

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Lowest frequency** | 28 Hz | 28 to 9800 Hz · step 1 Hz | Remove energy below this point. A cut inside a spectrum band attenuates that band. Ignore frequencies below this point. Raise it gradually to remove rumble without losing the kick. |
| **Highest frequency** | 16500 Hz | 65 to 16500 Hz · step 1 Hz | Remove energy above this point. Set higher than the lowest frequency. Ignore frequencies above this point. Lower it to reduce hiss and very high cymbal sounds. |
| **Sub gain** | 0 dB | -24 to 12 dB · step 0.5 dB | Adjust the deepest notes below the Sub crossover. Lower this if a sustained low note keeps the strip bright. |
| **Sub crossover** | 100 Hz | 45 to 165 Hz · step 5 Hz | Move the boundary between Sub and Bass. Raise it to give Sub more of the low notes. Equal gains give the same result. |
| **Bass gain** | 0 dB | -24 to 12 dB · step 0.5 dB | Adjust bass between the Sub and Bass crossovers. Try a small boost if the bass line gets lost. |
| **Bass crossover** | 315 Hz | 170 to 900 Hz · step 5 Hz | Move the boundary between Bass and Mid. Raise it to include higher notes in Bass. Equal gains give the same result. |
| **Mid gain** | 0 dB | -24 to 12 dB · step 0.5 dB | Adjust sounds between the Bass and Mid crossovers. A small boost can bring out vocals and guitars. |
| **Mid crossover** | 2500 Hz | 950 to 9800 Hz · step 5 Hz | Move the boundary between Mid and Treble. Lower it to include more sounds in Treble. Equal gains give the same result. |
| **Treble gain** | 0 dB | -24 to 12 dB · step 0.5 dB | Adjust sounds above the Mid crossover. Lower this if cymbals cause too many flashes. |

## 16-band EQ

Advanced / 16 controls

### Fine EQ

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **28–65 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Try a small cut here if deep rumble keeps the kick lights on between hits. 0 dB leaves the wider EQ in place. |
| **65–100 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Try a small boost to bring out the low thump of a kick drum. 0 dB leaves the wider EQ in place. |
| **100–145 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Adjust the weight of a bass line here. Cut a little if low notes merge into one long glow. 0 dB leaves the wider EQ in place. |
| **145–215 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Try a boost if higher bass notes or low drums barely register. 0 dB leaves the wider EQ in place. |
| **215–315 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Reduce this if sustained low chords keep the bass lights too busy. 0 dB leaves the wider EQ in place. |
| **315–445 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Try a small boost to bring out the lower part of voices and guitars. 0 dB leaves the wider EQ in place. |
| **445–635 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Adjust the fuller sound of chords and voices. Lower this if sustained notes mask the rhythm. 0 dB leaves the wider EQ in place. |
| **635–910 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Try a small boost to pick up changes in a vocal or guitar phrase. 0 dB leaves the wider EQ in place. |
| **910–1270 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Try a boost if the middle notes of a tune barely move the lights. 0 dB leaves the wider EQ in place. |
| **1270–1800 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Raise this a little to follow the brighter notes in a voice or lead instrument. 0 dB leaves the wider EQ in place. |
| **1800–2500 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Try a small boost to pick up sharper vocal sounds and guitar attacks. 0 dB leaves the wider EQ in place. |
| **2500–3550 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Raise this to emphasise the start of notes. Reduce it if sharp sounds trigger too often. 0 dB leaves the wider EQ in place. |
| **3550–4950 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Try a small boost here for the attack of a snare or a picked string. 0 dB leaves the wider EQ in place. |
| **4950–6950 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Lower this if sharp S sounds in vocals make the treble lights flash too often. 0 dB leaves the wider EQ in place. |
| **6950–9800 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Try a small boost for hi-hats. Cut it back if the treble lights barely switch off. 0 dB leaves the wider EQ in place. |
| **9800–16500 Hz** | 0 dB | -36 to 12 dB · step 0.5 dB | Reduce this if very high hiss keeps triggering the lights. Boost slightly to follow cymbal tails. 0 dB leaves the wider EQ in place. |

## Analysis & master controls

Audio / 10 controls

### Analysis

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **FFT size** | 2048 samples | 1024 samples · 2048 samples · 4096 samples · 8192 samples | Long windows resolve bass but respond later. At 48 kHz, 2048 samples take 43 ms. Use fewer samples for faster reactions or more to distinguish low notes. At 48 kHz, 2,048 samples cover about 43 ms. |
| **Input floor** | 0.0006 RMS | 0 to 0.1 RMS · step 0.0001 RMS | Ignore PCM below this level before automatic gain. For room noise try 0.003. Ignore quiet input before automatic gain. Try 0.003 for room noise, then lower it if soft music disappears. |
| **Band analysis** | Classic peak | Classic peak · Energy · RMS · Mel spacing · Log spacing | Peak preserves hits. RMS smooths peaks. Mel and Log resample the spectrum. Try Classic peak for sharp hits or Energy for smoother levels. Mel and Log change how frequencies are grouped. |
| **Filter resolution** | 24 bins | 12 to 96 bins · step 1 bins | Set the number of intermediate bands for Mel or Log. The lights still receive 16 bands. Classic peak and RMS ignore this. |
| **Peak isolation** | 0% | 0 to 100% · step 1% | Reduce nearby bands when one frequency stands out. Increase this if a single note lights too many neighbours. |

### Pitch

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Pitch tracking** | Off | Off · Strongest partial · Fundamental estimate | Enable Pitch as a modulation source. Fundamental estimate works best with a single clear note. Use All sound in Sound mix. |
| **Pitch confidence** | 0.55 | 0 to 1 · step 0.01 | Raise this to ignore uncertain pitch readings. Lower it if a clear, steady note keeps dropping out. |

### System

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Master brightness** | 100% | 0 to 100% · step 1% | Scale brightness across all outputs, including lights already running. Each controller still has its own ceiling. |
| **Preview rate** | 22 fps | 6 to 30 fps · step 1 fps | Lower this if your phone struggles to show the preview. The frame rate sent to your LEDs stays the same. |
| **Strip preview limit** | 480 px | 60 to 2048 px · step 1 px | Downsample long strips on the preview link. Panels retain their full shape. Reduce the detail sent to the strip preview on slow connections. The physical LEDs and matrix dimensions stay unchanged. |

## Advanced output settings

Outputs / 8 controls

### Playback

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Brightness ceiling** | 100% | 0 to 100% · step 1% | Cap brightness for this controller across all presets. Keep WLED power limits enabled as well. |
| **Check controller latency** | On | Off · On | SpinFX sends an occasional local ping during playback. Check Diagnostics for the round-trip time. This measures the network response, not the time until a pixel changes. |
| **Release after silence** | 1150 ms | 0 to 10000 ms · step 10 ms | Keep sending through short silences. Try 10,000 ms if WLED takes over between songs. A quiet look may still go dark. Look delay and the WLED timeout add extra time. |
| **Change effect** | Crossfade | Crossfade · Sweep right · Sweep left · From centre · Dissolve · Dip to black | Choose how one look changes into the next. Try Crossfade for a gentle blend and set Transition time above zero. |
| **Transition time** | 0 ms | 0 to 5000 ms · step 10 ms | Set how long the change between looks takes. Try 500 ms for half a second or zero for an instant switch. |

### Wiring

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Panel rotation** | 0° | 0° · 90° · 180° · 270° | Rotate the panel clockwise if the picture appears sideways. For a strip, use Reverse instead. |
| **Flip rows** | Off | Off · On | Swap the top and bottom rows if a panel appears upside down. A single row stays the same. |
| **Segment mapping** | Span in sequence | Span in sequence · Repeat on each | Span plays one effect across the ranges in order. Repeat fits a complete copy into each range. Unused LEDs stay dark. |

## Layer settings

Creator / 19 controls

### Base layer values

| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Shape** | Light beam | Light beam · Level bar · Glitter · Bloom · Bounce · Travelling wave · Laser fan · Ripples · Comets · Stepping stones · Spark shower · Shutters · Rings · 2D · Columns · 2D · Orbit · 2D · Rain · 2D · Radar · 2D | Choose what a layer draws. Check the Creator chapter for each shape’s behaviour. Matrix shapes need a panel. |
| **Listen to** | Kick | Kick · Bass · Mids · Treble · All sound · Kick + bass | Pick the musical part for this layer. A low pair can catch both a sharp kick and a sustained bass line. A disabled band in Studio can leave a layer quiet. |
| **Trigger** | On hit | On hit · Follow level · Beat · Bar start · Transient · Beat only · Bar start only · Transient only | Choose a level or an event. The final three choices here are the stored forms of Beat, Bar start or Transient with Stay dark selected under When timing is missing. |
| **Blend with earlier layers** | Add | Add · Lighten · Screen · Paint over · Cut out | Add brightens overlaps. Lighten keeps channel maxima. Screen softens the combination. Paint over covers earlier pixels. Cut out removes light, so it needs an earlier visible layer. |
| **Layer colour** | Full gradient | Full gradient · Colour 1 · Colour 2 · Colour 3 · Colour 4 · Colour 5 · Fixed colour | Gradient uses the shared palette. Choose a numbered swatch for a constant palette colour that changes with the design, or Fixed for an independent colour. |
| **Fixed colour** | #ffae64 | Colour picker · RGB hex | Select Fixed to show the picker. This stored colour remains available when you switch back from the shared palette. |
| **Direction** | Forward | Forward · Reverse · Centre out · Edges in · Alternate | Choose the origin and travel direction. Try opposite directions on two beams. A static or symmetric shape may give little visible change. |
| **Mute** | Off | Off · On | Exclude this layer while keeping the design intact. Solo previews a layer in isolation and is temporary. Check the full stack again before saving. |
| **Start** | 0% | 0 to 99% · step 1% | Left edge of the layer’s horizontal zone. Start must be below End. A change to a percentage zone can replace an exact imported LED range. |
| **End** | 100% | 1 to 100% · step 1% | Right boundary of the zone. Use 0–50% and 50–100% on two layers to give each its own half. |
| **Top** | 0% | 0 to 99% · step 1% | First vertical boundary on a matrix. The top of the picture is zero. Start with a quarter-height band to test the mapping. |
| **Bottom** | 100% | 1 to 100% · step 1% | Lower edge on a matrix. Keep it greater than Top. Leave it at 100% if a design should reach the last row. |
| **Width / Density** | 12% | 1 to 100% · step 1% | Shape width uses space within the zone. Glitter calls this Density. Reduce it if individual highlights merge. |
| **Trail** | 26% | 0 to 100% · step 1% | Set the length of the wake where the shape supports one. Lower it for sharper gaps. Afterglow in Advanced can still extend the entire picture. |
| **Speed** | 100% | 10 to 300% · step 1% | Relative movement rate for the layer. Set the two beams of a pair to different speeds to separate their arrivals. |
| **Repeats** | 1 | 1 to 12 · step 1 | Fit repeated motifs into the available zone. Reduce repeats on short runs to keep fine details visible. |
| **Sensitivity** | 100% | 1 to 300% · step 1% | Scales the selected input before the layer threshold. Check the source meter before boosting a silent band. |
| **Opacity** | 100% | 0 to 100% · step 1% | Controls how strongly the layer contributes to the combination. At zero it can disappear even with good input. Reduce this first on an overpowering mask. |
| **Threshold** | 18% | 0 to 95% · step 1% | Controls how strong a signal needs to be. Lower until quiet notes appear, then raise just enough to ignore unwanted background movement. |


<a id="chapter-10"></a>

# Effects index

Each entry explains what you should see, what drives the animation and how to adjust it. The four coloured labels show the original role assignments on effects that support remapping. Change them in Studio → Sound mix. The examples use your own audio. The artwork illustrates the design.

## LED strip

[001 Accordion](#fx-mix_accordion) · [002 Aftershock](#fx-mix_aftershock) · [003 Archer](#fx-mix_ray_arrows) · [004 Braided River](#fx-mix_braid) · [005 Breakwater](#fx-mix_breakwater) · [006 Call Sign](#fx-mix_antenna) · [007 Candle Smoke](#fx-mix_ray_wick) · [008 Carbon Copy](#fx-mix_carbon) · [009 Catherine Wheel](#fx-mix_ray_fountain) · [010 Coral Lab](#fx-coral-lab) · [011 Counterpoint](#fx-mix_counterpoint) · [012 Covalent](#fx-mix_zone_bond) · [013 Crossfire](#fx-mix_ray_crossfire) · [014 Crystal Fault](#fx-crystal-fault) · [015 Curtain Call](#fx-mix_zone_curtain) · [016 Diffraction](#fx-mix_diffraction) · [017 Domino Run](#fx-mix_zone_domino) · [018 Energy](#fx-energy) · [019 Equal Shares](#fx-mix_shares) · [020 Escapement](#fx-mix_zone_gear) · [021 Fireflies](#fx-mix_fireflies) · [022 Firework](#fx-mix_ray_firework) · [023 Flipboard](#fx-line_flipboard) · [024 Four Corners](#fx-mix_zone_meter) · [025 Frost Trails](#fx-mix_ray_frost) · [026 Glass Negative](#fx-line_negative) · [027 Glider](#fx-mix_ray_glider) · [028 Gold Rush](#fx-mix_zone_gold) · [029 Gravcenter](#fx-wled-156) · [030 Gravcentric](#fx-wled-157) · [031 Gravfreq](#fx-wled-158) · [032 Gravimeter](#fx-wled-132) · [033 Gravity Well](#fx-mix_ray_gravity) · [034 Interlock](#fx-mix_interlock) · [035 Jacquard](#fx-mix_zone_loom) · [036 Keyhole](#fx-mix_keyhole) · [037 Kintsugi](#fx-kintsugi) · [038 Last Word](#fx-mix_bookmark) · [039 Lighthouse](#fx-mix_lighthouse) · [040 Lip Sync](#fx-mix_zone_mouth) · [041 Loom](#fx-mix_ray_shuttle) · [042 Magnetic Field](#fx-mix_magnets) · [043 Marimba](#fx-mix_zone_mallet) · [044 Match Cut](#fx-mix_splice) · [045 Matchstick](#fx-mix_ray_match) · [046 Midnoise](#fx-wled-135) · [047 Moon Transit](#fx-moon-transit) · [048 Neon Marquee](#fx-neon-marquee) · [049 Newton’s Cradle](#fx-mix_zone_cradle) · [050 Night Train](#fx-mix_train) · [051 Noisefire](#fx-wled-143) · [052 Noisemeter](#fx-wled-136) · [053 Orrery](#fx-mix_orrery) · [054 Out of Phase](#fx-mix_register) · [055 Paw Prints](#fx-mix_zone_paws) · [056 Plasmoid](#fx-wled-133) · [057 Portals](#fx-mix_ray_portal) · [058 Pressure Lock](#fx-mix_locks) · [059 Puddlepeak](#fx-wled-144) · [060 Punch Tape](#fx-mix_tape) · [061 Recoil](#fx-mix_recoil) · [062 Ricochet](#fx-mix_ricochet) · [063 Rock Pools](#fx-mix_zone_pool) · [064 Seed Bank](#fx-mix_zone_bloom) · [065 Seismograph](#fx-mix_seismo) · [066 Shatterline](#fx-mix_shards) · [067 Silver Screen](#fx-mix_zone_film) · [068 Skylift](#fx-mix_zone_stack) · [069 Slipstream](#fx-mix_slipstream) · [070 Sonar Buoys](#fx-mix_ray_sonar) · [071 Spectrum](#fx-spectrum) · [072 Stardust](#fx-mix_ray_pan) · [073 Telegraph](#fx-mix_ray_morse) · [074 Thunderhead](#fx-thunderhead) · [075 Trapeze](#fx-mix_zone_swing) · [076 Tug of War](#fx-mix_tug) · [077 Tuning Fork](#fx-mix_tuning) · [078 Tunnel Vision](#fx-mix_tunnel) · [079 Turnstile](#fx-mix_turnstile) · [080 Undertow](#fx-mix_ray_tide) · [081 Velodrome](#fx-mix_velodrome) · [082 Velvet Curtain](#fx-velvet-curtain) · [083 Volley](#fx-mix_ray_volley) · [084 Wavelength](#fx-wavelength) · [085 Wet Ink](#fx-line_ink) · [086 Wind Tunnel](#fx-mix_wing)

## Matrix

[087 Equalizer](#fx-equalizer2d) · [088 Event Horizon](#fx-mix_horizon) · [089 Floor Plan](#fx-grid_plan) · [090 GEQ](#fx-wled-139) · [091 Glasshouse](#fx-mix_glasshouse) · [092 Lava Lens](#fx-mix_lens) · [093 Night Harbour](#fx-grid_harbour) · [094 Octopus](#fx-mix_octopus) · [095 Origami](#fx-mix_origami) · [096 Resonance Plate](#fx-mix_resonance) · [097 Solar Sails](#fx-mix_sails) · [098 Step Lights](#fx-grid_steps) · [099 Switchback](#fx-mix_road) · [100 Waverly](#fx-wled-165)


<a id="chapter-11"></a>

# LED strip effects


<a id="fx-mix_accordion"></a>

## Accordion

Bright pleats bunch together or stretch apart between two independently moving ends. A push at one end reaches neighbouring folds a little later.

Listen for Kick extends the left end, bass extends the right, mids deepen the folds and treble catches each ridge.

**Kick** → Left extension · **Bass** → Right extension · **Mids** → Fold depth · **Treble** → Ridge light

Try it Try six Pleats and Compression at 90 with separate drum and bass phrases.

Fine-tune If the pattern collapses into a tiny bright patch between notes, reduce Compression so the resting span stays wider.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Pleats** | 9 | 3 to 18 · step 1 | Fit more folds between the ends. Use fewer to see the ridges move individually. |
| **Compression** | 74 | 24 to 102 · step 1 | Bring the ends closer together between hits. Raise this for a bigger change when the folds open. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_aftershock"></a>

## Aftershock

A bright centre splits into two outward waves, with ripples between them. A second strike can catch the first pair in flight.

Listen for Kick launches the fronts, bass lights their wake, mids change the spacing of the ripples and treble scatters sparks.

**Kick** → Fault opening · **Bass** → Inner pressure · **Mids** → Echo spacing · **Treble** → Sparks

Try it Use two Aftershocks and Spread at 90 for widely travelling drum hits.

Fine-tune If the centre looks busy on a short strip, set Aftershocks to one and assign Sparks to Kick so the flecks coincide with the split.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Aftershocks** | 4 | 1 to 9 · step 1 | Set the number of smaller waves behind each hit. Try one or two for a clearer pulse. |
| **Spread** | 65 | 20 to 100 · step 1 | Control how far each wave can spread. Lower this to keep the action near the centre. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_arrows"></a>

## Archer

A drawn bow releases a striped arrow towards a moving target. Small barbs glint along the shaft as it travels.

Listen for Bass pulls back the bow, kick releases the arrow, mids shift the target and treble lights the barbs.

**Kick** → Arrow · **Bass** → Bowstring · **Mids** → Target · **Treble** → Barbs

Try it Try Arrow length at 20 and Range at 90 on a strip running along a wall. Follow the tip from the drawn position to the target.

Fine-tune If the shaft covers the target too soon, shorten Arrow length.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Arrow length** | 14 | 7 to 28 · step 1 | Extend the shaft behind the arrowhead. Choose a short length for a narrow flash. |
| **Range** | 76 | 15 to 100 · step 1 | Move the target away from the bow. Increase this to use more of the strip for the flight. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_braid"></a>

## Braided River

Two currents weave in opposite directions. Their colours mingle at crossings where small ripples catch the light.

Listen for Kick feeds the near stream and bass the far one. Mids bend both channels while treble marks where they cross.

**Kick** → Near stream · **Bass** → Far stream · **Mids** → Channel bend · **Treble** → Crossing foam

Try it Choose two Bends and seven Ripples. Put blue and gold at opposite ends of the palette to follow each current.

Fine-tune If the currents seem tangled, reduce Bends to one and watch a passage with fewer vocals.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Bends** | 4 | 1 to 10 · step 1 | Add more bends where the two streams cross. Use fewer for longer, smoother curves. |
| **Ripples** | 9 | 3 to 18 · step 1 | Choose how many fine ripples appear where the streams meet. Lower it if the detail looks crowded. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_breakwater"></a>

## Breakwater

A repeating wave runs into a bright wall. Flecks arc beyond it and fall back as the next wave approaches.

Listen for Bass moves the wall, kick thickens the breaker and launches foam, mids feed the waves and treble lights the spray.

**Kick** → Breaker height · **Bass** → Wall position · **Mids** → Swell · **Treble** → Spray

Try it Try three Swells and Foam reach at 85 on music with offbeat cymbals.

Fine-tune If the spray runs off the end, shorten Foam reach or assign Wall position to a quieter band.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Swells** | 5 | 1 to 12 · step 1 | Fit more waves before the wall. Use fewer waves for broad, easy-to-follow movement. |
| **Foam reach** | 64 | 18 to 100 · step 1 | Send the spray farther over the wall. Keep this low to leave the far end dark. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_antenna"></a>

## Call Sign

Four fixed lights send pulses along the strip. Travelling pulses briefly reinforce one another where they meet.

Listen for A rise in kick, bass, mids or treble starts a pulse at the matching antenna. A held note keeps that antenna bright.

**Kick** → First antenna · **Bass** → Second antenna · **Mids** → Third antenna · **Treble** → Fourth antenna

Try it Set Transit to 1200 and Attenuation to 25 for slow, far-reaching waves at normal Speed.

Fine-tune If the strip fills with crossings, increase Attenuation so each pulse fades closer to its source.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Transit** | 850 | 210 to 1510 · step 1 | Set how many milliseconds a pulse takes to cross the strip at normal speed. Lower this for faster travel. |
| **Attenuation** | 52 | 5 to 115 · step 1 | Make travelling pulses fade faster with distance. Lower this to see them meet in the middle. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_wick"></a>

## Candle Smoke

A small flame leans away from its base. Loose wisps curl further along the strip and occasional sparks appear near the far end.

Listen for Kick shifts the wick, bass extends the flame, mids drive the smoke and treble shakes out sparks.

**Kick** → Wick · **Bass** → Flame · **Mids** → Smoke curl · **Treble** → Rising sparks

Try it Set Draught to 70 and Curls to three for broad wisps that move well clear of the flame.

Fine-tune If the smoke vanishes beyond the last LED during strong vocals, turn Draught down.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Draught** | 45 | 10 to 95 · step 1 | Carry the smoke farther along the strip. Lower it to keep the wisps near the flame. |
| **Curls** | 4 | 2 to 9 · step 1 | Split the smoke into more curls. Try two for large, easy-to-follow wisps. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_carbon"></a>

## Carbon Copy

One broad brushstroke moves on the left. Smaller impressions on the right repeat its movement at increasing delays.

Listen for Kick sets the live position and bass thickens the brush. Mids extend the copies and treble adds fine registration marks.

**Kick** → Live stroke · **Bass** → Ink weight · **Mids** → Copy reach · **Treble** → Registration marks

Try it Set Copies to three and Copy delay to 250 at normal Speed. A single hit should travel through successive impressions.

Fine-tune If marks overlap the next phrase, shorten Copy delay or remove one copy.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Copy delay** | 280 | 70 to 780 · step 1 | Set the delay between copies in milliseconds at normal speed. Increase it for a more obvious echo. |
| **Copies** | 3 | 1 to 6 · step 1 | Choose how many echoes share the right side. Start with one to see the delay clearly. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_fountain"></a>

## Catherine Wheel

Four illuminated tips sweep back and forth like spokes seen edge-on. Brief trails remain as the tips pass one another.

Listen for Each band lights its own spoke. Fresh attacks from any of the four give the whole wheel another push.

**Kick** → Long spoke · **Bass** → Counterweight · **Mids** → Inner spoke · **Treble** → Silver rim

Try it Try Flywheel at 90 and Spoke length at 95 to carry the motion across short rests.

Fine-tune If rapid percussion turns the wheel into a blur, lower Flywheel to let it lose speed between hits.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Flywheel** | 62 | 12 to 100 · step 1 | Keep the wheel turning after each hit. Reduce this if you want it to slow between beats. |
| **Spoke length** | 87 | 30 to 100 · step 1 | Set how far the bright tips can swing out. Shorter spokes keep them closer to the middle. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-coral-lab"></a>

## Coral Lab

Small spots grow into patches, fade and leave space for another colony. The pattern has a memory of earlier notes.

Listen for An attack plants a bright spot, bass feeds growth, mids lift the light and high frequencies encourage decay.

Try it Try a bass-heavy introduction followed by an open hi-hat pattern. Increase Speed to watch several growth cycles.

Fine-tune If it looks sluggish on short phrases, increase Speed before adding more bass. Extra bass encourages growth across the existing patch.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_counterpoint"></a>

## Counterpoint

Two phrases enter from opposite ends, leaving a record of recent notes behind them. A bright patch opens where they meet.

Listen for Kick and bass write from the left. Mids and treble answer from the right. Kick and mids sounding together brighten the centre.

**Kick** → Left phrase · **Bass** → Left sustain · **Mids** → Right phrase · **Treble** → Right sustain

Try it Try Phrase length at 1000 and Meeting point at 65 for a broad central duet.

Fine-tune If the two sides look disconnected, widen Meeting point and listen for vocals landing alongside the kick.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Phrase length** | 730 | 200 to 1560 · step 1 | Show recent notes on each side, in milliseconds at normal speed. Shorten this for faster music. |
| **Meeting point** | 45 | 12 to 80 · step 1 | Widen the middle section where the two sides overlap. Narrow it to separate the two phrases. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_bond"></a>

## Covalent

A pair of bright cores moves towards the centre with a dotted link between them. Small orbiting points sometimes disappear behind a core.

Listen for Kick moves the left atom and bass moves the right. Mids fill the bond and treble lights the orbiting electrons.

**Kick** → Left atom · **Bass** → Right atom · **Mids** → Bond · **Treble** → Electrons

Try it Set Bond length to 70 and Electron pairs to three. Watch the connection shorten when both low bands hit.

Fine-tune If the electrons hide the cores, reduce Electron pairs to one.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Bond length** | 57 | 34 to 80 · step 1 | Set the distance between the two atoms at rest. Raise this for a longer dotted line between them. |
| **Electron pairs** | 2 | 1 to 5 · step 1 | Add more orbiting points around each atom. Set 1 to follow a single pair. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_crossfire"></a>

## Crossfire

Two beams race in opposite directions and scatter sparks where they touch. A quick double kick can put two bolts in flight at once.

Listen for Kick fires from the start, bass fires back, mids split out from the centre and treble scatters glints.

**Kick** → Outbound beam · **Bass** → Return beam · **Mids** → Split lasers · **Treble** → Spark trails

Try it Set Flight time to 500 and Spark count to 20. Assign Return beam to Kick for deliberate collisions halfway along.

Fine-tune If a fast roll crowds the strip, shorten Flight time to clear earlier shots.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Flight time** | 345 | 140 to 680 · step 1 | Time in milliseconds for a beam to cross the strip at normal speed. Set the crossing time in milliseconds at normal speed. Try 250 for quick bursts or 500 to follow each beam. |
| **Spark count** | 38 | 8 to 80 · step 1 | Scatter more points around the lasers. Use a low count if the sparks hide the beam tips. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-crystal-fault"></a>

## Crystal Fault

Six coloured faces slide against each other on a strip, or twelve on a panel. Their boundaries appear as fine illuminated cuts.

Listen for The lower frequencies give the faces their brightness. A beat picks out the joins and cymbals spread light either side.

Try it Use contrasting colours and raise Intensity during a section with bright percussion to see the lines widen.

Fine-tune If the joins swallow the faces, lower Intensity and look for thin seams between the wider moving sections.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_curtain"></a>

## Curtain Call

Pleats part around a wandering spotlight. Small footlights appear in pairs and two narrow cords trace the inside edges.

Listen for Bass opens the curtains. Mids brighten and widen the spotlight, kick lights the stage front and treble traces the cords.

**Kick** → Footlights · **Bass** → Pleats · **Mids** → Spotlight · **Treble** → Cords

Try it Choose Pleat count at four and Spot width at 28. Try a singer over a simple bass line.

Fine-tune If the voice gets lost among the folds, use fewer pleats and widen the spot.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Pleat count** | 5 | 2 to 12 · step 1 | Add more narrow folds on either side. Use fewer to see the curtains part on a small strip. |
| **Spot width** | 18 | 6 to 34 · step 1 | Widen the central light. Assign Mids to Spotlight in Sound mix to follow a vocal phrase. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_diffraction"></a>

## Diffraction

Fine stripes appear inside wider travelling bands. The broad pattern can slow, stop or reverse as the stripes change alignment.

Listen for Kick and bass change the spacing between the stripe patterns. Mids slide them past one another and treble narrows the bright fringes.

**Kick** → Coarse spacing · **Bass** → Fine spacing · **Mids** → Phase offset · **Treble** → Fringe sharpness

Try it Start with six Lines and Detune at 25. Try a bass slide under short chords.

Fine-tune If the pattern flickers into dots, use fewer Lines so the strip can resolve each stripe.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Lines** | 10 | 3 to 22 · step 1 | Fit more stripes along the strip. Lower this to widen the spaces between them. |
| **Detune** | 32 | 6 to 90 · step 1 | Change how closely the two sets of stripes line up. Increase it for more frequent crossings. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_domino"></a>

## Domino Run

A falling chain travels down a row of tiles. The next strike starts from the other end, and a second run can meet it partway.

Listen for Kick starts the first chain, bass sends a reverse fall, mids tilt the middle row and treble picks out the top edges.

**Kick** → First fall · **Bass** → Reverse fall · **Mids** → Middle row · **Treble** → Top edges

Try it Try nine Dominoes and Chain time at 60 on a sparse drum pattern.

Fine-tune If the run changes direction before reaching the end, shorten Chain time to suit the rhythm.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Dominoes** | 13 | 5 to 24 · step 1 | Fit more pieces along the strip. A smaller number makes each falling piece larger and easier to follow. |
| **Chain time** | 39 | 12 to 85 · step 1 | Take longer to complete the fall. Shorten this if a new beat arrives before the chain finishes. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-energy"></a>

## Energy

Three coloured meters extend from separate origins and blend where their tips meet.

Listen for Kick and bass share a meter. Mids and treble each have their own, with the overall level affecting all three lengths.

Try it Put Bass origin at Both ends, Mids origin at Centre and set Mix style to Average for softer crossings.

Fine-tune If the meters spend most of a chorus at full length, lower Meter sensitivity to 75 and check for more travel.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Bass origin** | Left | Left · Centre · Right · Both ends | Choose where the kick and bass meter starts. Try Centre to send low beats outwards. |
| **Mids origin** | Centre | Left · Centre · Right · Both ends | Choose where the midrange starts. Try the opposite end to Bass so the two meters meet in the middle. |
| **Treble origin** | Right | Left · Centre · Right · Both ends | Choose where high notes start. Try Both ends to bring bright accents in from the edges. |
| **Meter sensitivity** | 100% | 10 to 300% · step 1% | Control how far the three meters reach. Lower it if most notes fill the entire strip. |
| **Response curve** | 1× | 0.25 to 3× · step 0.05× | Start at 1. Raise this so only strong beats fill the strip, or lower it to give quieter notes more room. |
| **Fall time** | 100% | 10 to 500% · step 1% | Shorten the return to leave a dark gap before the next hit. Lengthen it for smoother movement. |
| **Edge softness** | 1 px | 1 to 32 px · step 1 px | Set the width of the fade at each tip. A small value gives the meters a crisp edge. |
| **Brightness follows sound** | On | Off · On | Make short meters dimmer and long ones brighter. Switch off for solid colour at every length. |
| **Mix style** | Use Look setting | Use Look setting · Screen · Average | Choose how overlapping meters mix. Average keeps overlaps softer. Screen allows them to brighten. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_shares"></a>

## Equal Shares

Four adjoining pools stay in the same order but trade space. A quick takeover briefly outlines the moving border.

Listen for Kick, bass, mids and treble each claim a share according to their relative strength. A solo can push the other three into narrow slivers.

**Kick** → First pool · **Bass** → Second pool · **Mids** → Third pool · **Treble** → Fourth pool

Try it Try Elasticity at 22 and Border at 12 for a clear view of changing dominance.

Fine-tune If a powerful bass line squeezes out every other pool, reduce Elasticity towards eight.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Elasticity** | 16 | 5 to 32 · step 1 | Give the strongest band a larger share of the strip. Lower this to keep quieter bands visible. |
| **Border** | 24 | 6 to 66 · step 1 | Soften the borders between colours. Use a low value for four clearly separated sections. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_gear"></a>

## Escapement

Two rows of meshing teeth tick across unequal sections of the strip. A small spray of light marks their meeting point just beyond halfway.

Listen for Kick and bass drive the two wheels together. Mids move the catch and treble throws sparks at the join.

**Kick** → Drive wheel · **Bass** → Driven wheel · **Mids** → Catch · **Treble** → Sparks

Try it Try Teeth at six and Wheel ratio at 15 to give the smaller wheel a finer pattern.

Fine-tune If the smaller wheel looks like an unbroken line, reduce Wheel ratio towards ten.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Teeth** | 7 | 3 to 14 · step 1 | Add finer teeth around both wheels. Use fewer to see each step of the gears on a short strip. |
| **Wheel ratio** | 14 | 6 to 22 · step 1 | Change the tooth count on the smaller wheel. Try 10 for equal counts, then raise it for finer teeth. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_fireflies"></a>

## Fireflies

Scattered points awaken in small groups, drift and leave dim halos behind them. Some appear a fraction later than their neighbours.

Listen for Each band wakes a different family. A fresh rise changes where those lights appear, while sustained energy keeps their halos visible.

**Kick** → Wide halos · **Bass** → Second cluster · **Mids** → Drifting lights · **Treble** → Needle sparks

Try it Set Swarm size to 12 and Softness to 45 for a loose cluster of floating lights.

Fine-tune If adjacent lights blur together, lower Softness or reduce Swarm size for more space.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Swarm size** | 17 | 6 to 28 · step 1 | Set the number of points that can glow. Use fewer for larger dark spaces between lights. |
| **Softness** | 32 | 8 to 72 · step 1 | Widen the glow around each light. Lower this for tiny, sharply defined sparks. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_firework"></a>

## Firework

A rocket climbs, slows and bursts into two expanding fronts. Smaller lines and a sparkling cloud fill the space around the explosion.

Listen for Kick launches the rocket, bass adds a pair of stars, mids draw petals and treble keeps the cloud twinkling.

**Kick** → Rocket · **Bass** → Starburst · **Mids** → Petals · **Treble** → Twinkle

Try it Try Burst height at 52 and six Petals. Assign Starburst to Kick to tie both stars to the launch.

Fine-tune If one half of the burst disappears past the end, move Burst height closer to 50.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Burst height** | 66 | 33 to 88 · step 1 | Set where rockets usually burst. Try a value near 50 for bursts around the middle of the strip. |
| **Petals** | 8 | 4 to 15 · step 1 | Break each burst into more streaks. Use fewer to leave dark gaps between the streaks. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-line_flipboard"></a>

## Flipboard

Small panels flip over individually. A bright hinge sweeps across the face during each turn and disappears when it closes.

Listen for A sudden increase in a frequency range trips the matching flap. Sustained sound keeps the face lit without continually retriggering it.

Try it Try eight Flaps and a Flip time of 350 ms with Alternate hinges on.

Fine-tune If everything turns at once, reduce Onset sensitivity. If the hinge is barely visible, increase Hinge light.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Flaps** | 12 | 4 to 24 · step 1 | Choose how many flaps share the strip. Use fewer to make each movement clearer on short strips. |
| **Flip time** | 260 ms | 90 to 760 ms · step 1 ms | Set the time for one turn at normal speed. Shorten it so flaps can respond again on the next hit. |
| **Onset sensitivity** | 100% | 10 to 220% · step 1% | Raise this to catch softer notes. Lower it if the flaps rarely stop turning. |
| **Hinge light** | 100% | 0 to 220% · step 1% | Brighten the moving edge of each flap. Set to zero to show only the faces. |
| **Alternate hinges** | On | Off · On | Make neighbouring flaps turn in opposite directions. Switch off to make them move the same way. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_meter"></a>

## Four Corners

Four short meters leave gaps between their tips. Each has a separate marker that holds the last peak before falling back.

Listen for From left to right the sections show kick, mids, treble and bass. The outside meters grow inwards and the middle pair grow outwards.

**Kick** → Left edge · **Bass** → Right edge · **Mids** → Centre left · **Treble** → Centre right

Try it Set Gap to 18 and Peak fall to 40 to compare detached peaks across bands.

Fine-tune If markers from previous hits distract from the next beat, lower Peak fall for a quicker return.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Gap** | 12 | 3 to 28 · step 1 | Leave more room between the four meters. Increase it if neighbouring bands look like one light. |
| **Peak fall** | 24 | 6 to 68 · step 1 | Keep each marker above its bar for longer. Lower this if the markers stay high between beats. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_frost"></a>

## Frost Trails

A bright seed jumps to a fresh position. Short branches point towards it and smaller forks appear between them.

Listen for Kick chooses the next seed, bass grows the main branches, mids separate the forks and treble lights their tips.

**Kick** → Seed · **Bass** → Branches · **Mids** → Forks · **Treble** → Ice tips

Try it Try five Crystals and Reach at 80 with a cool gradient. Look for branches changing direction around the new seed.

Fine-tune If the tips and stems merge, use fewer Crystals before shortening Reach.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Crystals** | 7 | 3 to 14 · step 1 | Fit more crystals along the strip. Use fewer for larger, more visible branches. |
| **Reach** | 65 | 12 to 90 · step 1 | Let the branches extend farther on a strong note. Lower it to leave more space between crystals. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-line_negative"></a>

## Glass Negative

A captured chord leaves a temporary imprint. Incoming notes and the gaps left by disappearing notes show up in different colours.

Listen for Fresh attacks decide when to take a snapshot. The effect measures each frequency against its remembered value.

Try it Set Band offset to zero and Capture every to four on a repeating chord sequence. Listen for the first changed note.

Fine-tune If releases look like extra attacks, turn off Show fading notes to isolate increases.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Capture every** | 2 hits | 1 to 8 hits · step 1 hits | Take a new snapshot every few hits. Try 4 to compare the current sound with the start of a four-beat phrase. |
| **Memory** | 1700 ms | 120 to 4500 ms · step 1 ms | Keep each captured sound in memory longer. Shorten this if the old pattern lasts into the next phrase. |
| **Band offset** | 2 bands | -7 to 7 bands · step 1 bands | Move the stored pattern sideways before comparing it with the current one. Zero lines up matching frequencies. |
| **Contrast** | 100% | 10 to 220% · step 1% | Increase this if small changes between the captured notes and the current sound are hard to see. |
| **Show fading notes** | On | Off · On | Show notes as they fade as well as when they grow louder. Switch off to highlight increases only. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_glider"></a>

## Glider

A central nose banks smoothly from side to side. Two wing tips follow at unequal distances with fine streaks behind them.

Listen for Successive kicks reverse the banking direction. Bass stretches the left wing, mids stretch the right and treble draws the vapour trails.

**Kick** → Nose · **Bass** → Left wing · **Mids** → Right wing · **Treble** → Wing trails

Try it Try Wingspan at 45 and Trail length at 55 to trace turns through a drum break.

Fine-tune If a wing repeatedly leaves the strip, reduce Wingspan to keep both tips in view.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Wingspan** | 54 | 18 to 85 · step 1 | Move the two wing tips farther apart. Reduce the span if they disappear at the edges. |
| **Trail length** | 33 | 5 to 72 · step 1 | Keep both wing tips glowing as they turn. Reduce this for shorter trails and clearer gaps. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_gold"></a>

## Gold Rush

Broken seams widen in place while loose glitter showers over the dark gaps. Finer points flash at changing positions.

Listen for Bass reveals the seams, kick shakes loose the glitter, mids shift the ore beside each vein and treble picks out individual flecks.

**Kick** → Glitter · **Bass** → Gold seams · **Mids** → Ore lift · **Treble** → Flecks

Try it Try three Seams and Glitter size at two. Put gold and pale yellow near the end of the palette.

Fine-tune If the glitter looks like large blocks, lower Glitter size to one.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Seams** | 4 | 2 to 10 · step 1 | Split the strip into shorter veins of light. Start with four to see the bass sections between sparks. |
| **Glitter size** | 2 | 1 to 6 · step 1 | Group nearby sparks. Try 1 for fine glitter on a dense strip. Group sparks into larger flashes. Use 1 for fine glitter or raise this to see it from across the room. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-wled-156"></a>

## Gravcenter

A solid central bar pushes two white markers apart. The markers hang at the outer limits before accelerating back inwards.

Listen for The bar follows the level of the full mix. Colour changes with both level and elapsed time.

Try it Use fairly low Speed on a passage with long pauses to see the markers fall back from each peak.

Fine-tune If both markers stay pinned at the ends, lower Intensity until the bar has space to expand.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-wled-157"></a>

## Gravcentric

Two matching patches of moving grain grow from the middle. Coloured points briefly mark their furthest reach.

Listen for The full mix controls distance and lights the texture. The two points remember the same peak and fall in step.

Try it Choose clearly separated light and dark palette colours. Try medium Speed to see the grain swirl under a held note.

Fine-tune If the tips blend into the fill, lower Speed so they remain outside it for longer.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-wled-158"></a>

## Gravfreq

A mirrored bar changes colour as the leading frequency changes. Soft edges trail the bar beneath two white tips.

Listen for Loudness sets the span, while the strongest of sixteen frequency regions selects the colour. Two equally loud notes can look different.

Try it Give the two ends of the palette contrasting colours and alternate low and high notes.

Fine-tune If one colour dominates, check for a sustained bass line winning every peak. Compare a passage with the bass absent.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-wled-132"></a>

## Gravimeter

A textured bar climbs from one end. Its coloured tip keeps rising in prominence as the fill retreats, then drops back.

Listen for Overall loudness sets the reach and lights up the grain inside the bar. The tip remembers the furthest recent peak.

Try it Start with moderate Intensity and low Speed on a drum solo to see the gap open.

Fine-tune If the tip floats above several successive hits, raise Speed to bring it down sooner.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_gravity"></a>

## Gravity Well

Streaks accelerate from the ends into a dark opening. They stretch as they fall, then meet a thin bright rim.

Listen for Kick starts the left fall and bass starts the right. Their balance shifts the opening, mids add an inner pair and treble lights the rim.

**Kick** → Left fall · **Bass** → Right fall · **Mids** → Inner orbit · **Treble** → Rim flare

Try it Try Pull at 35 and Well size at 13 for a slow, clearly divided collapse.

Fine-tune If the two sides look like a single flash, increase Well size to expose the gap.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Pull** | 55 | 15 to 95 · step 1 | Increase the pull to bring the two streaks in faster. Reduce it to watch them speed up as they fall. |
| **Well size** | 9 | 3 to 17 · step 1 | Widen the dark gap at the centre. Lower it if you want the two streaks to almost touch. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_interlock"></a>

## Interlock

Pairs of teeth slide together in a staggered zip. A bright point marks the moving limit of the closed section.

Listen for Kick and bass extend opposing teeth. Mids move the closing point and treble highlights their tips.

**Kick** → Upper teeth · **Bass** → Lower teeth · **Mids** → Tooth spacing · **Treble** → Contact light

Try it Use five Teeth and Bite at 70. Assign Lower teeth to Kick for a symmetrical closing action.

Fine-tune If the teeth merge into a continuous bar, reduce Bite until a sliver of darkness remains between each pair.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Teeth** | 7 | 2 to 17 · step 1 | Set the number of pairs along the strip. Fewer pairs leave more room for each movement. |
| **Bite** | 80 | 25 to 125 · step 1 | Increase the reach of each tooth. Lower this if the two sides stay joined between beats. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_loom"></a>

## Jacquard

Alternating threads cross a moving chevron. Short paired stitches catch the raised portions of the pattern.

Listen for Kick and bass pull opposite threads, with each kick swapping their order. Mids carry the chevron along and treble adds the small stitches.

**Kick** → Warp · **Bass** → Weft · **Mids** → Chevron · **Treble** → Stitches

Try it Set Threads to 12 and Repeat to four. Choose contrasting colours near the two ends of the palette to separate the warp from the chevron.

Fine-tune If the weave becomes a fine shimmer, reduce Threads.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Threads** | 15 | 6 to 32 · step 1 | Weave more threads into the strip. Lower this for wider threads and more space between them. |
| **Repeat** | 3 | 2 to 9 · step 1 | Change how many threads form one repeat. Use a higher number for wider chevrons. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_keyhole"></a>

## Keyhole

A bright opening slides between two shutters. Little points of light appear in the closed areas either side.

Listen for Kick opens the iris, bass moves its centre, mids stripe the inside and treble lights the pinholes.

**Kick** → Aperture · **Bass** → Centre offset · **Mids** → Inner bands · **Treble** → Pinholes

Try it Set Iris size to 75 and Windows to six. Try a bass slide under a steady kick to see the centre move independently.

Fine-tune If the pinholes disappear on loud kicks, reduce Iris size so some shutter remains visible.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Iris size** | 64 | 20 to 98 · step 1 | Set how wide the centre can open. Lower this to leave more dark space on both sides. |
| **Windows** | 12 | 4 to 26 · step 1 | Add smaller windows along the shutters. Use fewer if the pinholes are hard to see. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-kintsugi"></a>

## Kintsugi

A broad tile splits, the new join gleams and the older repairs gradually dim. The widest remaining tile is next in line.

Listen for Beats trigger splits, bass broadens fresh joins and mids bend the cracks.

Try it Try a dark first colour and a bright gold near the far end of the palette. Follow one new seam through several beats.

Fine-tune Expect an occasional split between hits. Once eight joins are present, watch for the oldest being replaced.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_bookmark"></a>

## Last Word

One broad underline picks out the leading band. Each quarter also has a smaller marker showing how high its own signal recently climbed.

Listen for Kick, bass, mids and treble compete for the underline. A new leader must pull clearly ahead before the colour changes.

**Kick** → First underline · **Bass** → Second underline · **Mids** → Third underline · **Treble** → Fourth underline

Try it Try Persistence at 1100 and Bookmark at 35 to compare earlier peaks with the current winner.

Fine-tune If previous peaks linger across several phrases, shorten Persistence. Increase Bookmark if the markers disappear between LEDs.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Persistence** | 700 | 130 to 1600 · step 1 | Set how slowly peak levels fade, in milliseconds at normal speed. Raise this to compare consecutive notes. |
| **Bookmark** | 54 | 10 to 120 · step 1 | Widen the four markers that hold recent peaks. Lower this if markers hide the underline. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_lighthouse"></a>

## Lighthouse

A single sweeping beam leaves a fading path. Fixed guide lights glint as it passes and a weaker reflection travels the other way.

Listen for Kick drives the sweep, bass widens the beam, mids reveal the reflection and treble lights the buoys.

**Kick** → Beam sweep · **Bass** → Beam width · **Mids** → Return glow · **Treble** → Buoys

Try it Choose five for Buoy count and 80 for Afterglow. Listen for the guides becoming visible during a cymbal wash.

Fine-tune If the main beam gets lost in its own trail, shorten Afterglow.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Buoy count** | 7 | 3 to 17 · step 1 | Set the number of fixed guide lights. Use fewer to make the moving beam stand out. |
| **Afterglow** | 64 | 10 to 100 · step 1 | Keep the path of the beam visible as it moves. Shorten the glow for a sharper sweep. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_mouth"></a>

## Lip Sync

Two bright lines part like lips, with marks at the corners and a small central pulse. Fine teeth flash between them.

Listen for Mids open the lips, bass stretches the corners, kick pulses in the middle and treble highlights crisp consonants. Instruments in the vocal range also move the lips.

**Kick** → Centre pulse · **Bass** → Mouth corners · **Mids** → Lip opening · **Treble** → Teeth

Try it Try Mouth width at 85 and seven Teeth on a clear vocal passage.

Fine-tune If the corners overlap the lips, widen the mouth to move them further apart.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Mouth width** | 74 | 42 to 96 · step 1 | Set how far the corners of the mouth can stretch. Lower it to keep the expression near the centre. |
| **Teeth** | 11 | 5 to 22 · step 1 | Add finer highlights inside the mouth. Try a lower count to keep the gaps visible. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_shuttle"></a>

## Loom

A bright shuttle alternates direction, leaving a patterned thread behind. Loops appear on different parts of the weave with small knots between them.

Listen for Kick throws the shuttle. Bass and mids light complementary loops and treble picks out the knots.

**Kick** → Shuttle · **Bass** → Lower loop · **Mids** → Upper loop · **Treble** → Knots

Try it Use 12 Warp threads and Silk length at 40 to make a broad weave that follows the shuttle.

Fine-tune If the pattern appears solid, reduce Warp threads until dark gaps show between the stitches.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Warp threads** | 22 | 8 to 47 · step 1 | Set how many threads span the strip. Try a lower count to see how the light crosses each one. |
| **Silk length** | 25 | 10 to 58 · step 1 | Extend the trail behind the moving light. Keep it short to show each pass separately. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_magnets"></a>

## Magnetic Field

Four coloured islands slide into and away from each other. A fine dark line can survive even when two bright areas meet.

Listen for Kick and bass move the left pair of poles. Mids and treble move the right pair. Opposing fields can cancel where they overlap.

**Kick** → Left pole · **Bass** → Inner left · **Mids** → Inner right · **Treble** → Right pole

Try it Try Field radius at 75 with Threshold at 50 to encourage broad overlapping patches.

Fine-tune If a pair disappears together, narrow Field radius or give the two poles different bands.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Field radius** | 54 | 15 to 100 · step 1 | Widen the glow around each pole. Try a smaller radius if the four pools keep merging. |
| **Threshold** | 62 | 18 to 110 · step 1 | Raise this to keep neighbouring pools separate. Lower it to join them on softer notes. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_mallet"></a>

## Marimba

Four mallets pick from interleaved bars. Each struck bar opens from the middle and leaves a brief ringing edge.

Listen for Kick, bass, mids and treble each play their own set of bars. The high mallet makes short bright accents particularly easy to spot.

**Kick** → Low mallet · **Bass** → Second mallet · **Mids** → Third mallet · **Treble** → High mallet

Try it Choose three Bars per octave and Ring time at 24 to hear a note and watch its edges linger.

Fine-tune If a busy pattern lights too many old bars, shorten Ring time to eight.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Bars per octave** | 4 | 2 to 7 · step 1 | Give each mallet more bars to play. Use fewer for wider bars on a short strip. |
| **Ring time** | 17 | 5 to 36 · step 1 | Keep each struck bar glowing longer. Shorten this for quick, separate hits. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_splice"></a>

## Match Cut

A moving cut exposes a slice of older sound alongside the current one. The exposed side switches on successive strikes.

Listen for Kick moves the cut, bass angles it and changes in bass and mids reveal the older layer. Treble brightens the dividing edge.

**Kick** → Splice position · **Bass** → Cut angle · **Mids** → Ghost exposure · **Treble** → Edge burn

Try it Set Slices to two and Look back to 500 at normal Speed for a half-second comparison.

Fine-tune If a repeating phrase produces little contrast, try Look back at 230 to compare different parts of the beat.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Look back** | 380 | 70 to 1000 · step 1 | Choose how far back to compare sounds, in milliseconds at normal speed. Try 500 for half a second. |
| **Slices** | 3 | 1 to 10 · step 1 | Repeat the cut across the strip. Choose one to see a single boundary between past and present. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_match"></a>

## Matchstick

A match sweeps over short wicks and changes direction on the next strike. Brief traces remain where the head has passed.

Listen for Kick launches the match, bass broadens the flame, mids reveal hot wicks and treble scatters embers.

**Kick** → Match head · **Bass** → Flame width · **Mids** → Hot wicks · **Treble** → Embers

Try it Set Wicks to nine and Burn time to 55. Use warm colours for the early palette positions and a pale final colour for sparks.

Fine-tune If successive passes blend into one glowing row, shorten Burn time.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Wicks** | 13 | 5 to 27 · step 1 | Choose how many match heads fit along the strip. Fewer give each flame more room. |
| **Burn time** | 36 | 12 to 75 · step 1 | Keep the tips glowing for longer. Shorten this if you want darkness between strikes. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-wled-135"></a>

## Midnoise

A mottled patch expands from the centre and leaves soft traces towards both ends as it contracts.

Listen for The overall level sets the patch width. The texture keeps changing within that boundary while a note holds.

Try it Try a sparse piano recording with moderate Intensity and watch both sides decay after a chord.

Fine-tune If the centre never clears between phrases, increase Speed to shorten the afterglow. Reduce Intensity if only the ends look static.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-moon-transit"></a>

## Moon Transit

A dark disc passes across a pool of light. On a strip, watch for two thin bright sections as the discs line up.

Listen for Bass enlarges the sun, the beat deepens the eclipse and mids light the halo. Treble picks out the rim.

Try it Try a slow bass line with a crisp hi-hat and raise Intensity to exaggerate the eclipse.

Fine-tune Reduce Speed if the crossing finishes before you can follow the change in size.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-neon-marquee"></a>

## Neon Marquee

Rows of theatre bulbs advance in a five-step chase, with light spilling onto neighbouring bulbs.

Listen for A fresh hit moves the chase forward. Bass lifts the bright bulbs and treble fills out their centres.

Try it Turn down Intensity for separate points of light on a short strip. Try a track with sharp, spaced snare hits.

Fine-tune Some movement between hits is intentional. Lower Speed to give the automatic steps more space.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_cradle"></a>

## Newton’s Cradle

Two outside weights swing away from the centre and drift back. Small glints appear on the inside pair as energy passes through.

Listen for Kick drives the left weight and bass the right. Mids illuminate the inner pair and treble adds contact marks.

**Kick** → Left weight · **Bass** → Right weight · **Mids** → Inside pair · **Treble** → Contact marks

Try it Set Swing arc to 25 and Mass to six. Assign Right weight to Kick to see both ends swing together.

Fine-tune If the next hit interrupts each swing, reduce Mass to speed up the return.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Swing arc** | 24 | 8 to 28 · step 1 | Set how far the two outside weights can swing. Lower this to keep them close to the middle. |
| **Mass** | 9 | 4 to 18 · step 1 | Increase the mass to slow the swing. Reduce it to let the weights swing back sooner. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_train"></a>

## Night Train

A headlamp pulls a string of lit carriage windows across a pool of station light. The train coasts between impulses.

Listen for Kick accelerates the train, bass extends the carriages, mids position the station light and treble opens the windows.

**Kick** → Train motion · **Bass** → Carriage length · **Mids** → Station light · **Treble** → Lit windows

Try it Set Windows to ten and Platform to 55. Listen for the headlamp gathering speed through a drum fill.

Fine-tune If the train stalls during a sustained introduction, assign Train motion to a band with clearer repeated attacks.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Windows** | 15 | 6 to 30 · step 1 | Fit more windows into each carriage. Use fewer on short strips so you can see each window pass. |
| **Platform** | 38 | 10 to 90 · step 1 | Widen the station light. Narrow it if the light hides the train when it passes. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-wled-143"></a>

## Noisefire

A hot base breaks into patches of cooler flame along the strip. Flecks further out flicker in and out of sight.

Listen for Louder passages feed the base and carry heat further along the LEDs. The moving texture gives sustained notes a flicker.

Try it Put deep red first, amber in the middle and warm white last to make the hottest areas stand out.

Fine-tune If white overwhelms the other colours, lower Intensity to cool the base.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-wled-136"></a>

## Noisemeter

A rough-edged colour meter shoots from one end, with a dimmer copy of the last peak briefly visible behind it.

Listen for Short waveform peaks, kick and treble can push the meter further than the average level alone. A snare may outrun a sustained bass note.

Try it Try high Speed and modest Intensity for crisp percussion.

Fine-tune If even small clicks reach the far end, turn down Intensity to leave room for stronger accents.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_orrery"></a>

## Orrery

Two differently sized shadows move across a bright sun. Thin crescents of light trace their outlines even as they overlap.

Listen for Kick grows the sun and bass shifts its centre. Mids change the separation of the moons and treble lights their rims.

**Kick** → Sun radius · **Bass** → Orbit centre · **Mids** → Moon separation · **Treble** → Silver rim

Try it Set Orbit size to 50 and Moon size to 45 for frequent eclipses.

Fine-tune If the shadows spend too long beyond the lit area, reduce Orbit size. Smaller moons also reveal more of the sun.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Orbit size** | 66 | 20 to 110 · step 1 | Spread the moons farther apart. Lower this to keep their paths closer to the sun. |
| **Moon size** | 37 | 12 to 75 · step 1 | Enlarge the two dark circles. Reduce this if the moons hide most of the sun. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_register"></a>

## Out of Phase

Four striped stencils slide over one another. Two overlapping marks cut a dark hole, while a third restores the light.

Listen for Kick shifts the broadest bars, bass and mids move the intermediate patterns and treble slides the finest lines.

**Kick** → Broad bars · **Bass** → Second stencil · **Mids** → Third stencil · **Treble** → Fine stencil

Try it Try Prints at two and Misalignment at 95. Watch little gaps opening inside broad bars as cymbals enter.

Fine-tune Dark gaps during loud passages are part of the pattern. Reduce Prints if the fine cuts look like stray pixels.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Prints** | 4 | 1 to 9 · step 1 | Repeat the overlapping pattern along the strip. Start at one to see where the layers cancel. |
| **Misalignment** | 74 | 12 to 120 · step 1 | Let the layers slide farther apart as the bands change. Raise this for more movement at the edges. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_paws"></a>

## Paw Prints

Repeated prints alternate along the strip. Each has a broad pad, smaller toes and fine claw marks. Different pairs take the lead on successive steps.

Listen for Kick and bass stamp alternate pads. Mids bring out the toes while treble adds little scratches beyond them.

**Kick** → Front pad · **Bass** → Back pad · **Mids** → Toes · **Treble** → Claws

Try it Set Footprints to four and Stride to ten for distinct left and right impressions.

Fine-tune If the toes look like one bright patch, cut Footprints to two to give each print more LEDs.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Footprints** | 4 | 2 to 8 · step 1 | Choose how many prints fit along the strip. Fewer give the toes more space. |
| **Stride** | 7 | 3 to 12 · step 1 | Move left and right prints farther apart. Increase it if the two steps look too similar. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-wled-133"></a>

## Plasmoid

Bright islands appear where two travelling waves cross. Dark gaps open between the islands as the phrase dies away.

Listen for The whole mix controls how much of each wave comes into view. Quiet passages reveal only the crests.

Try it Use low Speed and medium Intensity with a long crescendo. Look for separate points joining into a ribbon.

Fine-tune If the strip stays almost solid through a chorus, lower Intensity to expose the gaps again.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_portal"></a>

## Portals

A travelling tip reaches one gate, skips a dark interval and reappears at the other gate. Tiny fragments spread away from both openings.

Listen for Kick sends the traveller. Bass moves the entrance, mids shape the exit and treble releases the fragments.

**Kick** → Traveller · **Bass** → Entry ring · **Mids** → Exit ring · **Treble** → Fragments

Try it Try Separation at 50 and Ring size at 30 to emphasise the jump across the gap.

Fine-tune If the gates look like a single broad flash, increase Separation and reduce Ring size.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Separation** | 37 | 18 to 64 · step 1 | Widen the space skipped by the pulse. A larger gap makes the jump easier to spot. |
| **Ring size** | 39 | 13 to 71 · step 1 | Widen the bright rims at both gates. Lower it if the rings hide the travelling pulse. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_locks"></a>

## Pressure Lock

Four chambers fill in alternating directions. A bright line marks each surface and the next chamber glows when liquid spills across.

Listen for The four bands feed separate chambers in order. Only energy above the valve passes forward, with the fourth feeding back into the first.

**Kick** → Chamber one · **Bass** → Chamber two · **Mids** → Chamber three · **Treble** → Chamber four

Try it Set Valve level to 45 and Transfer to 110 to see a strong kick spill into the bass chamber.

Fine-tune If all four chambers seem linked, raise Valve level to contain smaller peaks.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Valve level** | 67 | 27 to 91 · step 1 | Set how full a chamber must be before it spills. Lower this if light rarely reaches the next one. |
| **Transfer** | 83 | 16 to 130 · step 1 | Increase how fast light spills into the next chamber. Lower this for a more gradual transfer. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-wled-144"></a>

## Puddlepeak

Each strike opens a pool at a fresh position. The previous pool dissolves underneath it, so two nearby hits can overlap.

Listen for A detected attack or sudden rise in level starts the pool. Louder sound makes it broader and sharper peaks make it brighter.

Try it Try low Intensity and high Speed on a clipped drum pattern for isolated splashes.

Fine-tune A steady pad may leave the strip dark. Check with distinct attacks before adjusting the pool size.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_tape"></a>

## Punch Tape

Four adjacent slots form one snapshot. New groups appear at the left as older readings advance along the strip.

Listen for The slots record kick, bass, mids and treble in order. A sharp rise adds a stamp beside the corresponding hole.

**Kick** → First hole · **Bass** → Second hole · **Mids** → Third hole · **Treble** → Fourth hole

Try it Set Frames to four and Step time to 125 at normal Speed. Follow one bass note across the four groups.

Fine-tune If you cannot distinguish the holes, reduce Frames to give each group more LEDs.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Frames** | 7 | 2 to 15 · step 1 | Set how many groups of four marks fit on the strip. Fewer groups give each note more space. |
| **Step time** | 125 | 45 to 220 · step 1 | Set the time between groups in milliseconds at normal speed. Shorten it to capture quicker changes. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_recoil"></a>

## Recoil

Two pistons push in from opposite ends. Their bright caps bounce past their resting points before settling back.

Listen for Kick drives the left piston and bass drives the right. Mids extend the sleeves and treble lights the contact rings.

**Kick** → Left spring · **Bass** → Right spring · **Mids** → Sleeve length · **Treble** → Contact rings

Try it Try Stiffness at 22 and Damping at 40. Assign Right spring to Kick for a matched pair.

Fine-tune If an extra bounce resembles a second beat, raise Damping towards 85 until the caps settle cleanly.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Stiffness** | 17 | 7 to 32 · step 1 | Raise this to make the pistons respond faster. Lower it for a slower push towards the centre. |
| **Damping** | 56 | 23 to 100 · step 1 | Stop the pistons bouncing sooner. Reduce this if you want to see a rebound after each impact. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ricochet"></a>

## Ricochet

A bright head bounces between the ends of a rail. Fainter copies follow different positions and the end stops flash on impact.

Listen for Kick resets the run, bass changes rebound speed, mids space the echoes and treble gives the tips extra glow.

**Kick** → First impact · **Bass** → Rebound · **Mids** → Echo spacing · **Treble** → Tip glow

Try it Try three Reflections and Delay at 165 to pull the copies apart on isolated drum hits.

Fine-tune If a fast beat produces a confused cluster, reduce Reflections to two and shorten Delay.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Reflections** | 4 | 2 to 7 · step 1 | Choose how many lights follow the rebound. Keep the count low to follow individual bounces. |
| **Delay** | 113 | 38 to 220 · step 1 | Space the echoes in time, in milliseconds at normal speed. Increase the delay to separate them. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_pool"></a>

## Rock Pools

Two pools have separate centres and boundaries. Broad rings expand around the drops while finer ripples move through the inner and outer water.

Listen for Kick drops into the left pool, bass into the right. Mids stir the inner ripples and treble traces the outer rings.

**Kick** → Left drop · **Bass** → Right drop · **Mids** → Inner ripples · **Treble** → Outer ripples

Try it Set Waterline to 60 and Ripple count to three to give the kick more space.

Fine-tune If the smaller pool looks solid, lower Ripple count or move Waterline towards 50.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Waterline** | 47 | 28 to 72 · step 1 | Choose how the two pools share the strip. Set 50 for equal halves or raise it to widen the left pool. |
| **Ripple count** | 4 | 2 to 9 · step 1 | Fit more ripples in each pool. Use fewer to see individual waves travel through the water. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_bloom"></a>

## Seed Bank

Small plants face alternate directions in neighbouring beds. Seeds, short stems and paired petals appear at different points along each bed.

Listen for Kick alternates the seeded beds and bass raises stems. Mids show the blossoms, shaped by earlier low notes, while treble spreads the petals.

**Kick** → Seeds · **Bass** → Stems · **Mids** → Blossoms · **Treble** → Petals

Try it Try six Seed beds and Bloom delay at 20 for a roughly 200 ms echo at normal Speed. The timing varies slightly between plants.

Fine-tune If the petals merge into the blossom, give each plant more space by reducing Seed beds.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Seed beds** | 9 | 4 to 18 · step 1 | Add more beds to grow smaller plants along the strip. |
| **Bloom delay** | 15 | 6 to 36 · step 1 | Delay the flowers by 10 milliseconds per step. Try 15 for a short echo. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_seismo"></a>

## Seismograph

Bright ticks are written into a dimmer recording of recent sound. Folded copies let you see a phrase in several places.

Listen for All four bands contribute separate traces. Sudden increases leave sharp marks and the strongest contribution steers the colour.

**Kick** → Deep trace · **Bass** → Low trace · **Mids** → Vocal trace · **Treble** → Fine trace

Try it Set Paper folds to one and History to 1800 at normal Speed. Compare the spacing of kick hits and hi-hats.

Fine-tune If rapid ticks blur into one another, shorten History so each beat occupies more LEDs.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **History** | 1200 | 260 to 2000 · step 1 | Milliseconds of history across the strip at normal speed. Choose how much recent sound to show, in milliseconds at normal speed. Try 1,000 for one second. |
| **Paper folds** | 2 | 1 to 6 · step 1 | Repeat the trace in alternating directions. Choose one to read it from end to end. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_shards"></a>

## Shatterline

A beam fractures into uneven coloured pieces. Each impact redraws the breaks, then the fragments drift back towards alignment.

Listen for Kick picks the break point, bass pulls pieces apart, mids tilt the fragments and treble traces the cracks.

**Kick** → Break point · **Bass** → Separation · **Mids** → Fragment sizes · **Treble** → Fracture light

Try it Try five Shards and Gap size at 50. Watch the new arrangement hold between individual drum strikes.

Fine-tune If only bright edges remain on a short strip, lower Gap size and reduce the number of Shards.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Shards** | 7 | 3 to 20 · step 1 | Break the beam into more pieces. Use fewer for large, easy-to-follow fragments. |
| **Gap size** | 39 | 10 to 75 · step 1 | Widen the dark gaps as the pieces move apart. Raise this if the beam looks solid. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_film"></a>

## Silver Screen

A strip of film slides forward with one bright frame, a neighbouring shutter and the outline of a negative. Small points mark each frame boundary.

Listen for Kick advances the reel, bass opens the shutter, mids draw the negative and treble lights the sprocket holes.

**Kick** → Film advance · **Bass** → Shutter · **Mids** → Negative · **Treble** → Sprockets

Try it Choose four Frames and Exposure at 65 to see the picture move through distinct positions.

Fine-tune If the frame edges touch the sprockets, reduce Exposure to leave clear margins.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Frames** | 5 | 3 to 12 · step 1 | Choose how many frames fit across the strip. Use fewer for larger frames. |
| **Exposure** | 45 | 22 to 88 · step 1 | Widen the lit area within each frame. Lower this to leave a darker border around each one. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_stack"></a>

## Skylift

Four lit blocks travel between floors in neighbouring shafts. Adjacent blocks move in opposite directions, leaving glowing stops along their paths.

Listen for Kick, bass, mids and treble control the four shafts from left to right. Each block follows its band with a little momentum.

**Kick** → First lift · **Bass** → Second lift · **Mids** → Third lift · **Treble** → Fourth lift

Try it Try five Floors and Floor lights at 50 to make recent stops easy to count.

Fine-tune If old stops form a solid bar, turn Floor lights down until the moving block stands clear.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Floors** | 7 | 4 to 14 · step 1 | Add more floors to each shaft. Choose fewer to make individual stops easier to see. |
| **Floor lights** | 32 | 6 to 70 · step 1 | Keep recently visited floors glowing longer. Turn this down to highlight the moving lift. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_slipstream"></a>

## Slipstream

Four comet heads coast along the strip, two in each direction. They can pass each other at very different speeds.

Listen for Each band accelerates its own runner. Bass leaves the longest wake, while mids and treble drive the opposing pair.

**Kick** → Inside runner · **Bass** → Long tail · **Mids** → Counterflow · **Treble** → Fast tip

Try it Set Reach to 95 and Wake to 10 to see clean crossings during quick drum fills.

Fine-tune If you can only follow one direction, assign Counterflow to Kick to send a second head against the first on each hit.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Reach** | 81 | 30 to 100 · step 1 | Let the four comets travel farther. Lower this to keep their paths closer to the centre. |
| **Wake** | 18 | 5 to 48 · step 1 | Lengthen each tail. Reduce this if the tails join up and hide the gaps between comets. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_sonar"></a>

## Sonar Buoys

A single ping passes two markers. Each marker flares as the ping reaches it, with fine echo lines on its inside edge.

Listen for Kick starts the outward scan, bass positions the near buoy and mids place the far one. Treble sends a return ping back from around halfway.

**Kick** → Ping · **Bass** → Near buoy · **Mids** → Far buoy · **Treble** → Return ping

Try it Set Scan time to 60 and Echoes to two for clear contacts.

Fine-tune If the ping keeps restarting before the second buoy, lower Scan time to complete each pass sooner.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Scan time** | 39 | 14 to 84 · step 1 | Increase the time the pulse takes to cross the strip. Lower this for a quick sweep on each hit. |
| **Echoes** | 3 | 2 to 6 · step 1 | Fit more ripples behind the markers. Use fewer on a short strip to keep the shapes distinct. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-spectrum"></a>

## Spectrum

You see the present sound, its recent average and the edge of each attack as overlapping colours along the frequency axis.

Listen for The first palette colour follows the signal directly, the third builds over time and the fifth catches peaks and their afterglow.

Try it Set Transient signal to 140 and Smoothed signal to 60 to bring out drum attacks.

Fine-tune If the fifth colour hangs over the next note, shorten Trail length or reduce Peak memory.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Output channels** | RGB | RGB · RBG · GRB · GBR · BRG · BGR | Rearrange the red, green and blue channels of this effect. RGB keeps the original colours. |
| **Direct signal** | 100% | 0 to 200% · step 1% | Set how strongly the first palette colour follows the current sound. Raise it for more immediate changes. |
| **Smoothed signal** | 100% | 0 to 200% · step 1% | Use the third colour for sustained sounds. Lower it if the gaps between beats are too bright. |
| **Transient signal** | 100% | 0 to 200% · step 1% | Use the fifth colour to mark sudden rises. Increase this to pick out drum hits against longer notes. |
| **Peak memory** | 100% | 0 to 200% · step 1% | Use the fifth colour for fading peaks. Set it to zero to remove this trail. |
| **Smoothing time** | 100% | 10 to 500% · step 1% | Slow the changes in the third colour. Raise this to separate sustained notes from sudden hits. |
| **Trail length** | 100% | 10 to 400% · step 1% | Keep recent peaks visible for longer. Increase Peak memory first so you can see the trail. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_pan"></a>

## Stardust

A compact pocket of glitter drifts along the strip. Loose grains fly away while a second, smaller patch moves upstream.

Listen for Bass carries the main pocket. Kick ejects grains, mids drive the countercurrent and treble adds scattered glints.

**Kick** → Ejected grains · **Bass** → Drifting pocket · **Mids** → Countercurrent · **Treble** → Glints

Try it Use Grain count at 24 and Throw at 80 to watch a few large grains escape on each kick.

Fine-tune If you lose track of the main pocket, reduce Throw so the grains stay closer to it.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Grain count** | 42 | 16 to 82 · step 1 | Choose the number of grains. Fewer grains make larger sparks that are easier to follow on short strips. |
| **Throw** | 63 | 12 to 100 · step 1 | Send grains farther from the drifting pocket on a hit. Keep this low for a tight cluster of sparks. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_morse"></a>

## Telegraph

Four writing heads stamp different symbols into a scrolling line. A short record of earlier hits moves towards the far end.

Listen for Kick writes a long dash, bass a shorter one, mids a pair of dots and treble a single dot. New attacks add marks.

**Kick** → Long dash · **Bass** → Short dash · **Mids** → Dot pair · **Treble** → Single dot

Try it Set Letter space to 16 and Paper speed to 85 for a brisk percussion pattern.

Fine-tune If successive marks pile up at the same head, increase Paper speed to carry them away faster.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Letter space** | 19 | 8 to 29 · step 1 | Move the four starting points farther apart. Raise this to separate notes arriving together. |
| **Paper speed** | 71 | 20 to 100 · step 1 | Move the marks along the strip faster. Turn this up if consecutive marks overlap. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-thunderhead"></a>

## Thunderhead

A crooked lightning fork grows through a dim cloud and leaves a fading line. Its starting point can jump between flashes.

Listen for The strongest part of the spectrum helps locate the flash. Bass spreads the cloud and mids brighten it.

Try it Raise Intensity to make the fork grow faster. Try a passage alternating low drums and high stabs.

Fine-tune Several close hits may share one flash. There is a short recovery period and a timed trigger between strikes.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_zone_swing"></a>

## Trapeze

Two lights swing in from opposite ends and return along short glowing trails. A catcher rises in the middle between showers of chalk.

Listen for Kick and bass launch the left and right swings. The starting strength sets each arc. Mids lift the catcher and treble throws the chalk.

**Kick** → Left swing · **Bass** → Right swing · **Mids** → Catcher · **Treble** → Chalk

Try it Use Reach at 50 and Flight at 45. Assign Right swing to Kick for a synchronised approach.

Fine-tune If another hit cuts the return short, reduce Flight.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Reach** | 41 | 21 to 54 · step 1 | Let the two swings reach farther inwards. Raise this until the performers meet near the centre. |
| **Flight** | 36 | 16 to 68 · step 1 | Increase the time it takes to swing out and back. Lower this to finish a swing between quick hits. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_tug"></a>

## Tug of War

A bright knot moves between two coloured sections of rope. The grips on either side thicken as the knot swings.

Listen for Kick and bass pull left, mids and treble pull right. The difference between the two sides determines where the knot settles.

**Kick** → Left pull · **Bass** → Left grips · **Mids** → Right pull · **Treble** → Right grips

Try it Set Tension to 100 and Grips to five. Listen for the knot shifting towards the right when vocals enter.

Fine-tune If it barely moves, check that Left pull and Right pull use different bands.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Tension** | 80 | 24 to 110 · step 1 | Increase how far each side can pull the knot. Lower this if it keeps hitting the ends. |
| **Grips** | 9 | 3 to 20 · step 1 | Add more bright marks along the rope. Reduce the count to follow each one as the knot moves. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_tuning"></a>

## Tuning Fork

A string appears to vibrate in broad and narrow loops. The almost stationary points between loops can light up.

Listen for Kick shifts the nodes and starts a brief vibration. Bass drives the broad curve, mids add the overtone and treble lights the nodes.

**Kick** → Node shift · **Bass** → Fundamental · **Mids** → Overtone · **Treble** → Nodal lights

Try it Choose Harmonic at three and Coupling at 85 to reveal smaller loops inside the broad wave.

Fine-tune If the string looks tangled, lower Coupling until you can follow the main bend again.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Harmonic** | 4 | 2 to 9 · step 1 | Add more bends to the higher vibration. Use a low number to see the points where the light stays still. |
| **Coupling** | 66 | 8 to 110 · step 1 | Strengthen the second vibration. Lower this to make the main wave easier to follow. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_tunnel"></a>

## Tunnel Vision

Closely packed gates emerge from a moving point and spread out as they approach. Alternating sides of each gate look closer.

Listen for Kick pushes rings forwards, bass thickens them and mids move the distant centre. Treble adds tiny lights around that point.

**Kick** → Ring thrust · **Bass** → Tunnel width · **Mids** → Vanishing point · **Treble** → Far lights

Try it Choose Depth at four and Perspective at 80. Follow the centre through a vocal phrase.

Fine-tune If the distant rings turn into a solid patch, lower Depth and ease back Perspective.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Depth** | 5 | 2 to 11 · step 1 | Fit more rings along the tunnel. Try fewer if the far rings blend together. |
| **Perspective** | 60 | 12 to 110 · step 1 | Move distant rings closer together. Lower this for more even spacing from front to back. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_turnstile"></a>

## Turnstile

A row of shutters opens in a cascade. Neighbouring slats swing from opposite sides, each with a bright leading edge.

Listen for Kick opens one set and mids open the alternating set. Bass shifts the hinges and treble catches the edges.

**Kick** → Opening angle · **Bass** → Hinge bias · **Mids** → Alternating faces · **Treble** → Leading edge

Try it Try six Slats and Perspective at 90. Assign Alternating faces to Kick for a coordinated opening.

Fine-tune If the shutters nearly vanish during heavy bass, reduce Perspective to limit the sideways shift.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Slats** | 8 | 3 to 24 · step 1 | Choose how many slats can open in sequence. Fewer slats make each turn easier to follow. |
| **Perspective** | 76 | 15 to 125 · step 1 | Increase how far the hinges tip sideways. Lower this for more even openings. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_tide"></a>

## Undertow

A crest rushes in from the right, slows near shore and leaves a patch of rippling water. A little boat rocks further out.

Listen for Kick sends the crest in, bass pulls the water back, mids move the boat and treble scatters foam around the crest.

**Kick** → Breaking crest · **Bass** → Backwash · **Mids** → Boat · **Treble** → Foam

Try it Set Shoreline to 22 and Foam limit to 35 to separate the breaking wave from the boat.

Fine-tune If the spray hides the direction of travel, reduce Foam limit.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Shoreline** | 15 | 7 to 33 · step 1 | Move the point where the wave breaks. A lower value lets the crest travel farther along the strip. |
| **Foam limit** | 47 | 12 to 84 · step 1 | Spread foam farther from the wave. Reduce this to keep the sparks close to the crest. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_velodrome"></a>

## Velodrome

Two runners race around a course folded back on itself. Brief highlights mark places where the runners meet.

Listen for Kick drives the first runner, bass powers the chaser, mids shift the return lane and treble illuminates track markings.

**Kick** → First bend · **Bass** → Chaser · **Mids** → Return lane · **Treble** → Passing lights

Try it Choose two Track bends and Runner size 20 to follow each pass through a turn.

Fine-tune If riders seem to appear everywhere at once, reduce Track bends to one before widening the runners.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Track bends** | 3 | 1 to 7 · step 1 | Fold the course into more turns. Choose one for the simplest path on a short strip. |
| **Runner size** | 24 | 9 to 56 · step 1 | Widen each rider and its glow. Keep this small to see the gap when one passes another. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-velvet-curtain"></a>

## Velvet Curtain

Two pleated curtains move apart to reveal a dark gap. A narrow bright hem follows each inside edge.

Listen for Bass and beats pull the curtains open. Mids gather the folds and treble widens the hems.

Try it Raise Intensity during a drum break and watch the width of the central opening against the kick.

Fine-tune If the cloth disappears off the ends on loud passages, bring Intensity down until a few folds remain visible.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_ray_volley"></a>

## Volley

A ball darts between two short paddles. Small moving dots mark the flight and bright splashes appear around the ends.

Listen for The most recent kick or bass attack decides which side serves. Mids draw the dots and treble adds landing sparks.

**Kick** → Serve · **Bass** → Return · **Mids** → Flight marks · **Treble** → Landing sparks

Try it Set Spin to zero and Paddle travel to 20 for an even crossing. Then raise Spin to feel the change in pace.

Fine-tune If the ball keeps restarting from one side, give Return a band with distinct answering hits.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Spin** | 48 | 0 to 90 · step 1 | Vary the speed of the ball during each crossing. Use zero for a steady pace. |
| **Paddle travel** | 31 | 8 to 75 · step 1 | Move the paddles farther in from the ends. Lower this for a longer path between the paddles. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-wavelength"></a>

## Wavelength

Different parts of the strip brighten independently along a continuous gradient. A sustained note stays near the same position.

Listen for The spectrum chooses which positions light up. With Colour by strength enabled, a louder note also moves through the palette at that position.

Try it Enable Colour by strength and try Contrast at 130 to bring out the louder notes.

Fine-tune If quiet instruments vanish, ease Contrast back towards 80. A shorter Trail length helps separate quick notes.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Contrast** | 100% | 15 to 300% · step 1% | Raise this to dim quieter parts of the pattern and leave more dark space between peaks. |
| **Trail length** | 100% | 10 to 400% · step 1% | Make levels change more gradually. Reduce this to separate rapid notes. |
| **Colour by strength** | Off | Off · On | Let every frequency move through the palette with its level. Let each frequency change colour as it gets louder. Switch off to keep colours tied to positions. |

[Back to the effects index](#chapter-10)


<a id="fx-line_ink"></a>

## Wet Ink

Fresh dabs bleed into the surrounding strip and drift sideways before fading. Earlier marks can mix with a new drop.

Listen for A strong or rapidly rising frequency chooses where ink lands. Bass tilts the wet pattern and drum attacks leave heavier marks.

Try it Set Page tilt to zero and Drying time to 1400 ms to watch ink spread in place.

Fine-tune If the page fills with one continuous stain, reduce Absorption and shorten Drying time.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Drying time** | 790 ms | 180 to 3400 ms · step 1 ms | Control how long a mark stays visible. Shorten this if the strip fills up before the next phrase. |
| **Absorption** | 100% | 0 to 300% · step 1% | Let marks spread to nearby LEDs as they fade. Lower this to keep individual notes separate. |
| **Page tilt** | 100% | 0 to 300% · step 1% | Let low notes push the marks sideways. Use zero to keep marks where they first appeared. |
| **Nib size** | 100% | 10 to 220% · step 1% | Widen each new mark. Reduce this to leave larger gaps between notes. |
| **Light paper** | Off | Off · On | Show dark marks on a light background. Keep this off if you want most of the strip dark. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_wing"></a>

## Wind Tunnel

A sharp wingtip separates a smooth wedge ahead from a curling wake behind. The wake keeps travelling after the tip moves.

Listen for Kick positions the wing. Bass extends the wedge and carries the wake along, mids curl it and treble broadens the bright tip.

**Kick** → Wing position · **Bass** → Pressure wave · **Mids** → Eddy size · **Treble** → Wingtip

Try it Set Vortices to four and Wake length to 85 to see individual curls linger.

Fine-tune If the wake fills the space between hits, shorten Wake length until each movement leaves a separate trail.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Vortices** | 6 | 2 to 12 · step 1 | Add more curls in the wake behind the wing. Use fewer for broad waves. |
| **Wake length** | 60 | 15 to 100 · step 1 | Keep the moving trail visible for longer. Reduce this to leave more dark space behind the wing. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="chapter-12"></a>

# Matrix effects


<a id="fx-equalizer2d"></a>

## Equalizer

Bars grow across a panel or radiate from a ring. Small markers can hang above the bars as the sound falls.

Listen for Each bar reads a frequency range. The optional spin can follow a separate signal, such as the beat.

Try it Try eight Display bands, RMS grouping and Radial bars. Enable Spin spectrum and set Spin trigger to Beat.

Fine-tune If the tips are missing, enable Peak markers under Look and check Peak light. Reduce Peak fall rate to hold them longer.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Display bands** | 0 | 0 to 64 · step 1 | Zero fits the layout. Above 16 bands, intermediate levels are interpolated. Choose how many bars to draw. Zero fits the display. Above 16, extra bars use the levels of their neighbours. |
| **Frequency grouping** | Interpolate | Interpolate · Peak · Average · RMS | When several frequencies share a bar, use Peak for the strongest one or Average for a steadier level. |
| **Grow from centre** | Off | Off · On | Grow each bar in both directions from the middle. Try it with Radial bars for a ring that expands both ways. |
| **Radial bars** | Off | Off · On | Arrange the bars around a ring on a matrix. On a strip each bar folds back on itself. |
| **Bar colours** | By height | By height · By level · Height and level · Fit to fill · By frequency | Use By frequency to give each bar its own colour. By level changes a whole bar as its sound gets louder. |
| **Bar smoothing** | 0 ms | 0 to 800 ms · step 5 ms | Smooth this meter before detecting peaks. Zero follows each sample. Smooth the bar levels before measuring peaks. Use zero for an immediate response or raise it to reduce jitter. |
| **Response curve** | 1× | 0.25 to 3× · step 0.05× | Start at 1. Raise it to shorten quiet bars so the peaks stand out. Lower it if quiet notes are hard to see. |
| **Peak light** | 100% | 0 to 200% · step 1% | Set the brightness of the small marker above each bar. Turn on Peak markers in Look to see it. |
| **Peak colour** | #ffffff | Colour picker · RGB hex | Choose a colour that stands out against the bars. Turn on Peak markers in Look to see it. |
| **Peak thickness** | 0% | 0 to 50% · step 1% | Widen the marker as a percentage of the bar height. Use zero for a tip one pixel thick. |
| **Spin spectrum** | Off | Off · On | Move the frequencies around the ring or across a flat display. Pick a Spin trigger to control the movement. |
| **Spin trigger** | Bass | Sub & kick · Bass · Mids · Treble · Loudness · Beat | Choose what moves the bars when Spin spectrum is on. Try Beat to move them on drum hits. |
| **Spin speed** | 90°/s | -360 to 360°/s · step 1°/s | Set the speed at full signal. Choose a negative value to rotate or scroll the other way. |
| **Spin release** | 175 ms | 0 to 2500 ms · step 5 ms | Let the bars keep moving briefly after each hit. Shorten this to stop between beats. |
| **Peak fall rate** | 100% | 5 to 350% · step 1% | Raise this to bring the markers down faster. Lower it to hold the highest points in view. |
| **Treble first** | Off | Off · On | Start with the highest sounds and finish with the lowest. Switch off to put bass first. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_horizon"></a>

## Event Horizon

A luminous orbit curves around a dark centre. Fine arcs rotate outside it while the bright disc leans across the panel.

Listen for Kick expands the core, bass tilts the orbit, mids thicken the disc and treble lights the rim.

**Kick** → Core radius · **Bass** → Orbit tilt · **Mids** → Disc thickness · **Treble** → Halo

Try it Try Spin at 85 and Filaments at three to see a few strongly curved arcs around the centre.

Fine-tune If the halo looks like scattered dots on a small panel, reduce Filaments and ease back Spin to untwist the arcs.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Spin** | 55 | 8 to 115 · step 1 | Twist the light around the centre. Raise this for more tightly wound curves. |
| **Filaments** | 4 | 1 to 8 · step 1 | Split the halo into finer arcs. Keep the number low for clear, wide beams. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-grid_plan"></a>

## Floor Plan

Sliding walls divide the panel into coloured rooms. Some rooms grow as others shrink, and the whole shape changes with the music.

Listen for Each partition compares two frequency regions. Separate bands control the brightness of the resulting rooms.

Try it Start with three Subdivisions and Wall travel at 110. Enable Light the seams to trace just the moving boundaries.

Fine-tune On a small matrix, thin rooms can disappear. Reduce Subdivisions first, then narrow Seam width.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Subdivisions** | 4 | 2 to 6 · step 1 | Each step splits the rooms in two. Use fewer divisions on smaller panels to keep each room visible. |
| **Wall travel** | 95% | 0 to 130% · step 1% | Give louder sounds more space by moving the walls. Use zero to keep the rooms the same size. |
| **Seam width** | 8% | 1 to 25% · step 1% | Set how wide the seams are between rooms. Try a smaller value if the rooms are hard to see. |
| **Light the seams** | Off | Off · On | Light the outlines and leave the centres dark. Switch off to fill the rooms instead. |

[Back to the effects index](#chapter-10)


<a id="fx-wled-139"></a>

## GEQ

Separate spectrum bars rise under white caps. On a strip, the bars sit end to end like a row of miniature meters.

Listen for Each bar reads its own part of the spectrum. The cap falls independently after a peak.

Try it Use a gradient with a dark base and bright top. Slow Speed to see which bands peaked during a chord.

Fine-tune If the caps dominate on a small panel, raise Speed to shorten their fall or give the bars more rows.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="fx-mix_glasshouse"></a>

## Glasshouse

Four panes of stained glass expand around moving centres. The seams bend and change direction where neighbouring panes compete.

Listen for Kick and bass control the upper pair, mids and treble the lower pair. A stronger band brightens its pane and changes its territory.

**Kick** → Upper left · **Bass** → Upper right · **Mids** → Lower left · **Treble** → Lower right

Try it Use Wobble at 85 and Leading at 18 to keep the moving divisions fine.

Fine-tune If one pane repeatedly pushes its neighbour out of view, reduce Wobble to keep the centres further apart.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Wobble** | 68 | 12 to 110 · step 1 | Let the four centres move farther. Lower this to keep the glass shapes steadier. |
| **Leading** | 29 | 7 to 85 · step 1 | Thicken the lines between the panes. Use a low value on small panels so the colours stay visible. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_lens"></a>

## Lava Lens

Three liquid shapes rise, touch and form a single bright lens. A reflective skin moves around the combined outline.

Listen for Kick raises the left blob, bass lifts the middle and mids raise the right. Treble catches the outside edge and lights reflections.

**Kick** → Left blob · **Bass** → Rising pool · **Mids** → Right blob · **Treble** → Outer sheen

Try it Try Viscosity at 80 and Sheen at 18 to get broad masses with a fine rim.

Fine-tune If the blobs stay merged through quiet sections, reduce Viscosity until separate outlines appear.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Viscosity** | 62 | 20 to 106 · step 1 | Enlarge the pools of colour as notes get louder. Lower this to keep the pools apart. |
| **Sheen** | 24 | 7 to 65 · step 1 | Widen the bright outline where the pools meet. Lower it for a fine edge. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-grid_harbour"></a>

## Night Harbour

Buildings rise above a waterfront. Their reflections break up below the quay while the skyline stays sharp.

Listen for Different frequencies set the tower heights. Treble shakes the reflected image, especially towards the bottom of the panel.

Try it Try six Buildings, Reflection at 90 and Water chop at 140. Watch the water when a cymbal enters.

Fine-tune If the skyline looks clipped, reduce Tower height. If the water is hard to distinguish, lower Reflection.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Buildings** | 10 | 3 to 24 · step 1 | Choose how many buildings fit across the skyline. Fewer buildings make each one easier to see on small panels. |
| **Tower height** | 100% | 30 to 155% · step 1% | Raise the skyline as the music gets louder. Lower this if the towers keep touching the top of the panel. |
| **Reflection** | 78% | 0 to 120% · step 1% | Set how bright the reflection looks below the skyline. Use zero for dark water. |
| **Water chop** | 95% | 0 to 200% · step 1% | Let high notes break up the reflection. Use zero for straighter reflections. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_octopus"></a>

## Octopus

A soft ring surrounds a dark centre. Arms curl out from the ring and little points of light follow their length.

Listen for Kick expands the body, bass stretches the arms, mids curl them and treble lights the dotted suckers.

**Kick** → Body size · **Bass** → Arm length · **Mids** → Curl · **Treble** → Suckers

Try it Choose six Arms and Bend at 85. Watch the shape uncurl as a vocal phrase ends over held bass.

Fine-tune If the arms merge near the centre, use fewer Arms or lower Bend until the gaps reappear.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Arms** | 8 | 3 to 12 · step 1 | Choose how many arms extend from the centre. Try four on a small panel to leave room between them. |
| **Bend** | 63 | 15 to 120 · step 1 | Curl the arms more tightly. Use a low value to see each arm stretch towards the edge. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_origami"></a>

## Origami

Two sets of creases meet to form a folded sheet. Brightness switches from one face to another as the folds move.

Listen for Kick and bass move the horizontal and vertical folds. Mids offset the creases and treble picks out the ridges.

**Kick** → Horizontal fold · **Bass** → Vertical fold · **Mids** → Crease offset · **Treble** → Ridge light

Try it Choose three Folds and Shear at 75. Try alternating low drum hits with short bright cymbal taps.

Fine-tune If the panel looks like a dense grid, reduce Folds first and then lower Shear for straighter edges.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Folds** | 4 | 2 to 9 · step 1 | Add more folds across the sheet. Use fewer to show larger areas of each colour. |
| **Shear** | 56 | 10 to 108 · step 1 | Let the two sets of folds cross at sharper angles. Lower this for a more regular grid. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_resonance"></a>

## Resonance Plate

Bright curved lines divide the panel into islands, like grains collecting on a vibrating plate. The lines mark where two patterns cancel.

Listen for Kick and bass change the two vibration patterns independently. Mids twist the panel and treble broadens the lines.

**Kick** → First mode · **Bass** → Second mode · **Mids** → Plate twist · **Treble** → Grain size

Try it Try Mode count at two and Separation at three. Look for the pattern changing symmetry as bass overtakes kick.

Fine-tune On a small matrix, reduce Mode count and Separation if the lines merge into an even glow.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Mode count** | 3 | 1 to 7 · step 1 | Increase the number of lines where the panel appears still. Use fewer on small matrices. |
| **Separation** | 2 | 1 to 5 · step 1 | Set how different the two vibration patterns are. Raise this to reveal finer intersections. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_sails"></a>

## Solar Sails

Four curved blades open around a luminous hub. A bright outer edge follows each blade as it grows.

Listen for Each sail has its own band in kick, bass, mids and treble order. Stronger notes widen a sail as well as extending its reach.

**Kick** → First sail · **Bass** → Second sail · **Mids** → Third sail · **Treble** → Fourth sail

Try it Set Twist to 70 and Reach to 75 for a curved pinwheel. Assign two opposite sails to Kick for paired pulses.

Fine-tune If the tips disappear beyond the panel, lower Reach.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Twist** | 42 | 4 to 101 · step 1 | Curve the four sails around the middle. Lower this for straighter edges. |
| **Reach** | 83 | 32 to 115 · step 1 | Extend the sails towards the edges of the panel. Lower this to leave a dark border. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-grid_steps"></a>

## Step Lights

A bright pad walks around a grid with a trail of dimmer neighbours. Other pads glow even before the moving highlight reaches them.

Listen for Each fresh attack moves the highlight. Spectrum levels determine the light inside individual pads.

Try it Set Pads per side to four, Step length to three and Pad memory to two. The highlight will visit all sixteen positions.

Fine-tune If the same few pads keep repeating, use Step length one to visit every pad in sequence.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Pads per side** | 4 | 2 to 8 · step 1 | Try 4 for a grid of up to 16 pads. Smaller panels automatically fit fewer pads. |
| **Step length** | 1 pads | 1 to 7 pads · step 1 pads | Move this many places on each hit. Use 1 to visit each pad in turn. |
| **Pad memory** | 3 pads | 1 to 16 pads · step 1 pads | Leave a glow behind the active pad. Lower this to make the current step clearer. |
| **Round pads** | On | Off · On | Draw circles instead of squares. On a strip, round pads leave wider gaps. |

[Back to the effects index](#chapter-10)


<a id="fx-mix_road"></a>

## Switchback

A winding road widens towards the bottom of the panel. Paired lights move between reflective markers along the verges.

Listen for Kick drives the forward motion and bass widens the lane. Mids steer the bends while treble brings out the headlights.

**Kick** → Forward motion · **Bass** → Road width · **Mids** → Steering · **Treble** → Headlights

Try it Set Hairpins to one and Bollards to six for a broad sweeping bend on a modest panel.

Fine-tune If the lights look like stationary stripes, reduce Bollards to leave more space between marker pairs.


| Control | Default | Range or choices | How to use it |
|---|---|---|---|
| **Hairpins** | 2 | 1 to 5 · step 1 | Add more turns to the road. Try one for an easier route to follow on a small panel. |
| **Bollards** | 8 | 3 to 15 · step 1 | Place more pairs of markers along the road. Use fewer if the lights look like a continuous line. |
| **Accent strength** | 100% | 0 to 180% · step 1% | Emphasise sudden rises in each band. Raise this if new beats disappear behind sustained notes. |
| **Motion smoothing** | 28 ms | 0 to 140 ms · step 2 ms | At zero the position follows the meters directly. Soften changes in position without delaying the sound input. Lower this to follow quick notes more closely. |
| **Settle time** | 95 ms | 35 to 360 ms · step 5 ms | Set how quickly each shape settles after a note. Shorten it for clearer gaps between hits. |

[Back to the effects index](#chapter-10)


<a id="fx-wled-165"></a>

## Waverly

Uneven ribbons reach towards one another from opposite edges of a matrix. A strip shows the two textures superimposed.

Listen for The overall level controls how far the ribbons stretch. A sustained passage keeps the edges moving without requiring fresh beats.

Try it Use medium Intensity with a gradient that distinguishes the outside edges from the middle.

Fine-tune If the waves meet across the whole panel, reduce Intensity to keep a dark channel between them.

Use the shared Look, Sound mix and Advanced controls for this effect. It has no extra effect-specific sliders.

[Back to the effects index](#chapter-10)


<a id="chapter-13"></a>

# Palette book

In Studio, open Look → Palette. The five chips run from the first to the fifth colour. The codes below them follow the same order. Use the Gradient editor to recreate a colour exactly. On white-only hardware, compare the relative lightness of the chips.

## Studio

 - **Blue Hour**  `14135C 2952DB 718DFF A2DDFF FFBF9E`
 - **Radio City**  `420771 F94390 FF815F FDBF34 FFFBA5`
 - **Mint Glass**  `072349 087691 15E3C0 80FFD9 FBFFCB`
 - **Hot Steel**  `40131B 9D1E23 FF5533 FFD586 FFFCE3`
 - **Blacklight**  `25022E 5808C0 7148FD AB83FF EF52FC`
 - **Laser Lime**  `103745 007D68 42B852 CFFF39 FFFFBC`
 - **Solar Wind**  `26256D 1860DB 008CF9 20EDDD FFFDF4`
 - **Rose Quartz**  `480F39 B73568 F46CA9 FFACBB FFECD1`
 - **Afterglow**  `6352FF BF60FF FF719C FFA070 FFECA9`
 - **Glacier**  `105DC9 36BAFF 86FFEF 9C99FF C653EF`
 - **Citrus**  `EC335C FF648E FF9156 FFE8AC FF501F`
 - **Ultraviolet**  `2353FF 7649FF BD5DFF F396EA FFC589`
 - **Lagoon**  `00B987 23DFBA F9EA99 76BFFF 1C65EF`
 - **Electric**  `FA4759 F241CB AC78FF 3C85FF 65E5FF`
 - **Linen**  `FFF1C9 FFFBE5 FFFAFA F9FAFF DAEAFF`
 - **Spectrum**  `FF3152 FFCB27 45E96C 22BCFF A04EFF`

## Nature

 - **Northern Sky**  `0A174A 2466BC 00BF91 77FFA7 ECFFDC`
 - **Kingfisher**  `112149 0071BB 23DBDA FF7414 FFF0B5`
 - **Foxglove**  `2C0B31 681151 E43884 FF92BB FFF0DB`
 - **Salt Flats**  `122055 456E9E 57DADD F4D8BB FFFFFA`
 - **Fire Coral**  `42112A B72137 FF5841 FF9262 FFF2AB`
 - **Amazon Rain**  `081720 064433 038451 66CF47 E3FF96`
 - **Lava Lake**  `220813 700016 E82104 FF9311 FFFABC`
 - **Alpine Dawn**  `111944 473574 B0547D F8917F FFEDC4`
 - **Storm Petrel**  `090D18 273553 5783C4 89BEFF F0FBFF`
 - **Honeycomb**  `32200F 8D3800 C76A08 FBB02D FFF5B5`
 - **Tidal Pool**  `02163E 084993 0381B6 2BFFC5 EDFFF6`
 - **Moon Garden**  `121437 454797 6F76D5 B6BCFF F5FFFB`

## Cinema

 - **Neon Noir**  `150A26 501786 D92065 00B6CA 88FCFF`
 - **Desert Planet**  `24131E 803425 D26727 F7BD67 FFF1CA`
 - **Late Showing**  `270819 73061B D11A32 F4AC6F FFE5CC`
 - **Submarine**  `040D12 063228 0E8769 ED461F FFD783`
 - **Ghost Light**  `0A1333 1F6681 73B9A3 CAD677 F8FFF2`
 - **Signal Red**  `260000 6E0016 E40724 FF2425 FFD2AD`
 - **Super Eight**  `372037 8A3A52 F07A53 F8CD6B 9EDCD1`
 - **Chase Scene**  `08142B 07588D 12BBDD FE6320 FFE898`
 - **Deep Orbit**  `0B061E 261461 5949D3 E188EC F7FBFF`
 - **Monochrome**  `111215 373A43 838995 BFC9D1 FFFFFF`
 - **Last Train**  `070F13 104056 777C73 F88922 FFEE9E`
 - **Velvet Rope**  `200A23 5A145C C73768 EE8226 FFF4CD`

## Animation

 - **Arcade Pop**  `301485 2832ED 00EBFF FFE12D FF2992`
 - **Ink Splash**  `100D2B 381865 FF1378 FFF144 5DFFC8`
 - **Paper Lantern**  `451138 C42C59 FF5A30 FFD155 FFFCC8`
 - **Meadow Run**  `0B3F42 20B976 A9EC55 FFE957 FFFFF4`
 - **Bubble Tea**  `4B276B D35CA0 FFA894 FFDB93 B8FFF0`
 - **Cel Shading**  `07124C 1444F7 25B7FF FFB32C FF4639`
 - **Candy Cloud**  `66278E CF50FF FF78BE FFBED6 FFF9E1`
 - **Magic Carpet**  `1C094B 5237C4 12C4C1 FFBB43 FFF9C0`
 - **Star Sailor**  `301760 7046E6 36C6EE E6F7FF FFE34B`
 - **Dragon Fruit**  `390939 B5084E FF1C69 87E73A EAFF75`
 - **Watercolour**  `393371 787CDA 62E2BE FFBCA4 FFF2C8`
 - **City Sketch**  `160D21 8F1A4A EB444B 54BCE5 FFE9BD`

## Starter looks

Open Studio → Presets → Starter looks. These examples carry a full combination of settings. The list gives the base effect, speed and intensity, in that order. Load one as a draft to inspect the other settings.

 - **Soft focus**  `Wet Ink / 54% / 65%`
 - **Neon quay**  `Night Harbour / 54% / 65%`
 - **Energy · Smooth**  `Energy / 100% / 6%`
 - **Spectrum · Studio**  `Spectrum / 54% / 65%`
 - **Ember**  `Noisefire / 54% / 65%`
 - **New wave**  `Plasmoid / 54% / 65%`
 - **Floodlights**  `Floor Plan / 54% / 65%`
 - **Icefall**  `Gravcenter / 54% / 65%`
 - **Fracture**  `Crystal Fault / 54% / 65%`
 - **Flicker**  `Flipboard / 54% / 65%`


<a id="chapter-14"></a>

# Glossary & credits

## Signal and timing

| Term | What it means here |
|---|---|
| Host | The computer running the engine. A phone viewing Studio is a remote control for the Home Assistant edition. |
| Player and group | A named receiver and the collection of players that share timed audio. SpinFX turns the incoming audio into lighting data. It is not a speaker. |
| PCM and FLAC | PCM represents sound as a stream of numbers. FLAC packs audio losslessly and must be decoded before analysis. A healthy connection still needs fresh blocks of sound. |
| Hz, kHz, sample rate | Hertz counts cycles per second. One kHz is 1,000 Hz. A sample rate of 48,000 Hz means 48,000 samples per second per channel. |
| FFT | A way of breaking an audio window into frequencies. At 48 kHz, 2,048 samples span about 43 ms. This window length alone does not measure total delay. |
| RMS and dB | RMS describes the level over a window. Decibels describe a ratio. On an amplitude control, +6 dB is about twice the response and −6 dB about half, before any clipping or compression. |
| Transient, beat and bar | A sudden attack, a recurring pulse and a group of beats. A local hit can happen between musical beats. A server timing marker can represent a particular beat or bar start. |
| ms, offset and jitter | 1,000 ms is one second. A consistent early or late response can justify a timing adjustment. Jitter is the variation in arrival times and needs a different investigation. |
| FPS and gap | At 60 frames per second the nominal interval is 16.7 ms. At 30 it is 33.3 ms. A short stall can be visible even when the average rate looks good. |

## Picture and delivery

| Term | What to look for |
|---|---|
| Pixel and channel | One independently controlled light position and its component values. RGB carries three components. RGBW adds white. The controller and sender must agree. |
| Segment and zone | A segment is part of a controller’s mapping. A zone is the area a Creator layer can use. A layer can move within a zone without changing controller settings. |
| Gradient stop | A colour at a particular place in a gradient. Nearby stops form a fast change. Widely spaced stops give room to blend. |
| Envelope | How a light rises and falls around a sound. Hold delays the start of the fall. A long release can join successive notes together. |
| DDP | The pixel protocol used for WLED here. A sent frame records what left SpinFX. Only the receiving end can show what actually arrived. |
| UDP | A network transport without guaranteed delivery. A demanding stream can look uneven on a busy wireless link. |
| Ingress | Home Assistant opens the app interface through its own session. Use this for phone and tablet controls. |
| Realtime timeout | The controller’s wait after incoming frames cease. SpinFX’s silence hold and the WLED timeout are separate. |

## A useful beta report

Give the version, host platform, controller type, firmware, LED count, rows, input route, selected look and the shortest steps that reproduce the behaviour. Say whether it happens in the preview, on the physical light or both. For a timing issue include a short interval of readings before and during the change. Remove network addresses, device identifiers and personal names. Never post a full private backup.

## Credits and further reading

[LedFx](https://github.com/LedFx/LedFx) inspired SpinFX. Thank you to A. Hodges and the LedFx community for showing how much music you can bring out of a strip of lights. SpinFX has its own lighting engine and runs independently.

This edition describes SpinFX 1.4.0. The screen examples use an offline demonstration. The effect illustrations come from Studio. The reference pairs the released control definitions with listening notes and practical adjustments. Control availability can depend on the selected effect, host and controller.

The project includes its GNU GPL v3 licence and credits in LICENSE.txt and spinfx/NOTICE.md. Embedded ToothSpin includes its upstream licence and attribution. The manual uses Barlow Condensed, copyright 2017 The Barlow Project Authors, and a repacked IBM Plex Sans, copyright 2017 IBM Corp. Both are supplied under the SIL Open Font License 1.1. The font notices are included with the app.

- [Home Assistant community app repositories](https://contributors.home-assistant.io/apps/guides/repository/)
- [WLED realtime input](https://kno.wled.ge/interfaces/udp-realtime/)
- [Sendspin](https://www.sendspin-audio.com/)
- [Music Assistant](https://www.music-assistant.io/)
- [ToothSpin source and credits](https://github.com/eknoes/toothspin)

These links require internet access. The manual’s controls, effect artwork, search and screenshots work offline.

