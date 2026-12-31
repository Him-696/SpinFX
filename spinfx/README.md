# SpinFX 1.5.0-beta.5 · Community beta

Turn one music feed into a light show across WLED strips, matrices and compatible Govee LAN lamps. Make the kick fire a beam along a wall, let vocals change a lamp and add a little glitter on cymbal hits.

Choose from 100 effects or build your own in Creator. Open **Studio → Sound mix** to combine Kick, Bass, Mids, Treble, Beat, Downbeat, Transient, Spectrum and Loudness. In **Creator → Sound** each layer can listen to its own mix. Try Bass + Beat on a beam and Treble + Transient on glitter.

## Finding your way around beta.5

- **Studio → Sound mix** has one set of nine source controls. **Solo** isolates a source. On 72 effects, choose the effect name in **Advanced** and open **Movement inputs** to make one movement follow a particular sound.
- **Connect → Connection guide** shows the route from your source to SpinFX. Select **Audio in** or **Lights**, read the steps and check the live status. **Audio** holds your settings. For Bluetooth, go straight to **Audio → ToothSpin**.
- **Studio → Look → After-effects** puts each layer’s On/Off switch, trigger, blend and detailed controls together. Switch on **Bass chase**, choose **Beat**, then open **Beam settings**. Watch **Activity** while the output is stopped.
- **Advanced → Pattern → Lit sections** puts gaps in the main effect. Use **Colour & movement** to change how it travels and **Sound response** to tune which notes move it. **Reset all advanced settings** leaves Studio after-effects and dynamic palettes unchanged.
- **Live → Signals** shows the five music signals. Choose **Try all five in Studio** to build a draft. **Live → Mixer** takes you to A/B, Automatic DJ and Playlist.

Open **Documentation** for the full guide. [See what changed since beta.3](https://github.com/Him-696/SpinFX/releases/tag/v1.5.0-beta.5). Older versions cannot read new direct movement assignments. Keep a backup with your app data for rollback.

**Already using SpinFX?** Save drafts, back up SpinFX and its data and keep your existing repository branch. In [Settings → System → Updates](https://my.home-assistant.io/redirect/updates/), choose **SpinFX** for the lighting app. Marketplace updates **SpinFX Companion** separately. Local source copies have their own settings and need manual updates. Run only one copy at a time. Both use port 8876.

SpinFX uses host networking for local audio and lights, host audio for the optional microphone and D-Bus for optional Bluetooth reception. See **Documentation** for setup and limitations.

In **Outputs → Strip effects**, choose **Split into strips** to run different effects along one WLED controller. Set the first strip’s inputs in Studio. Give the other sections their own inputs and direction here. Use **Feedback** for ideas, questions or a bug report.

[LedFx](https://github.com/LedFx/LedFx) inspired SpinFX. Thank you to A. Hodges and the LedFx community for showing how much music you can bring out of a strip of lights. SpinFX has its own lighting engine and runs independently.

The Bluetooth input in the Home Assistant app uses [ToothSpin](https://github.com/eknoes/toothspin). Thanks to [eknoes](https://github.com/eknoes) and the ToothSpin contributors for making it possible to send audio from a phone, tablet or TV box to SpinFX over Bluetooth. See the [source credits and changes](https://github.com/Him-696/SpinFX/blob/main/spinfx/NOTICE.md#embedded-toothspin-080).
