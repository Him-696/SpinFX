# SpinFX 1.5.0-beta.1

This distribution is provided under the GNU General Public License version 3. See LICENSE.txt. The interface ships offline webfonts derived from IBM Plex Sans (repacked under the internal name Spin Console Text) and Barlow Condensed. The copyright notices and SIL Open Font License are in studio/ibm-plex-sans-OFL.txt and studio/barlow-condensed-OFL.txt.

SpinFX renders its own frames. The native WLED interpretations follow the concepts and effect numbers in [WLED 16.1.0](https://github.com/wled/WLED/tree/v16.1.0), published by WLED contributors under the [EUPL](https://github.com/wled/WLED/blob/v16.1.0/LICENSE). No firmware or compiled WLED objects are included. The remaining effect designs and the optional integration continue the SpinFX project. For references, per-mode differences and tests, see the complete distribution.

The separate Python packages, system utilities, codecs and container components installed at build time retain their respective licences and copyright notices.

## Inspiration and project history

[LedFx](https://github.com/LedFx/LedFx) inspired SpinFX. Thank you to A. Hodges and the LedFx community for showing how much music you can bring out of a strip of lights. SpinFX has its own lighting engine and runs independently.

Historical attribution retained from the predecessor distribution — LedFx, Copyright (C) 2018 A. Hodges. SpinFX 1.5.0-beta.1 has its own executable, renderer, scheduler, settings and UI. The predecessor's engine, build overlay, server and web app are absent. The project preserves the earlier SpinFX licence and attribution.

## Embedded ToothSpin 0.8.0

Copyright ToothSpin contributors, including eknoes. Distributed under GNU GPL 3.0 or later. See toothspin/LICENSE and [upstream source](https://github.com/eknoes/toothspin/tree/3af642861e6dcefa54c0af2463f3428d3216fbd1).

The unmodified files audio_stack.py, dbus.py and pipewire.py in toothspin/ come from src/toothspin at that revision. SpinFX modified toothspin/source.py on 29 December 2026 to re-discover automatic server addresses and release direct lighting on Stop. The original PipeWire and WirePlumber drop-ins are in toothspin/conf. SpinFX supplies its own package marker, Bluetooth agent, lifecycle, capture selection, PulseAudio reader, routing, UI, installation files and tests. Integration dated 29 December 2026. It uses the SpinFX version of aiosendspin (14.0.2). No upstream artwork, Home Assistant bridge, networking privileges, web server or notification features are bundled.

## Music signals and connections

The app uses the Sendspin visualizer interface through aiosendspin. Its optional native WLED sender implements the AudioSync v2 packet format in SpinFX. The separate [Sendspin WLED bridge](https://github.com/christianjuth/sendspin-wled-bridge) was a reference for this workflow. No bridge daemon is included. The [Sendspin Python CLI](https://github.com/Sendspin/sendspin-python-cli) and [Music Assistant Hue Lights Sync](https://www.music-assistant.io/plugins/hue-entertainment/) are external projects described in Connect.
