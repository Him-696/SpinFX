# SpinFX · Community beta

Turn one music feed into a light show across WLED strips, matrices and compatible Govee LAN lamps. Make the kick fire a beam along a wall, let vocals change a lamp and add a little glitter on cymbal hits.

Choose from 100 effects, build your own in Creator and mix up to eight outputs independently. Check the live preview before turning on the lights.

SpinFX uses host networking for local audio and lights, host audio for the optional microphone and D-Bus for optional Bluetooth reception. See **Documentation** for setup and limitations.

**Already running SpinFX locally?** This experimental repository app has separate data. Back up and stop the previous copy before starting this one. Both use local port 8876. Test frame timing on your own hardware.

In **Outputs → Strip effects**, choose **Split into strips** to run different effects along one WLED controller. Give each section its own sound bands and direction. Use **Feedback** for ideas, questions or a bug report.

[LedFx](https://github.com/LedFx/LedFx) inspired SpinFX. Thank you to A. Hodges and the LedFx community for showing how much music you can bring out of a strip of lights. SpinFX has its own lighting engine and runs independently.

The Bluetooth input in the Home Assistant app uses [ToothSpin](https://github.com/eknoes/toothspin). Thanks to [eknoes](https://github.com/eknoes) and the ToothSpin contributors for making it possible to send audio from a phone, tablet or TV box to SpinFX over Bluetooth. See the [source credits and changes](NOTICE.md#embedded-toothspin-080).
