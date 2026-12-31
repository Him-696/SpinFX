# SpinFX 1.5.0-beta.3 · Community beta

**New in beta.3** · Slider tracks are back. Open **Studio → Look** to check your effect palette and see which after-effects are active. Choose **Dynamic palettes → Off** to keep the original gradient. Select **Apply look** to send a draft to the selected output.

Turn one music feed into a light show across WLED strips, matrices and compatible Govee LAN lamps. Make the kick fire a beam along a wall, let vocals change a lamp and add a little glitter on cymbal hits.

Choose from 100 effects or build your own in Creator. Open **Studio → Sound mix** to combine Kick, Bass, Mids, Treble, Beat, Downbeat, Transient, Spectrum and Loudness. In **Creator → Sound** each layer can listen to its own mix. Try Bass + Beat on a beam and Treble + Transient on glitter.

**Audio → Connection guide** has individual buttons for apps, speakers, devices and input routes. Select a button to read the setup steps and check the incoming signal. Keep outputs stopped while you preview.

**Already using SpinFX?** Save drafts, back up SpinFX and its data and keep your existing repository branch. In [Settings → System → Updates](https://my.home-assistant.io/redirect/updates/), choose **SpinFX** for the lighting app. Marketplace updates **SpinFX Companion** separately. Local source copies have their own settings and need manual updates. Run only one copy at a time. Both use port 8876.

SpinFX uses host networking for local audio and lights, host audio for the optional microphone and D-Bus for optional Bluetooth reception. See **Documentation** for setup and limitations.

Open **Live → Music signals** to see the beat, downbeat, transient, spectrum and loudness meters. Select **Try all five in Studio** for a draft on the current effect. Advanced groups are visible on mobile. The new WLED audio bridge is experimental. See **Documentation** for limitations.

In **Outputs → Strip effects**, choose **Split into strips** to run different effects along one WLED controller. Give each section its own input selection and direction. Use **Feedback** for ideas, questions or a bug report.

[LedFx](https://github.com/LedFx/LedFx) inspired SpinFX. Thank you to A. Hodges and the LedFx community for showing how much music you can bring out of a strip of lights. SpinFX has its own lighting engine and runs independently.

The Bluetooth input in the Home Assistant app uses [ToothSpin](https://github.com/eknoes/toothspin). Thanks to [eknoes](https://github.com/eknoes) and the ToothSpin contributors for making it possible to send audio from a phone, tablet or TV box to SpinFX over Bluetooth. See the [source credits and changes](https://github.com/Him-696/SpinFX/blob/main/spinfx/NOTICE.md#embedded-toothspin-080).
