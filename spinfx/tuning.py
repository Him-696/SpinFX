"""Studio advanced controls shared by the engine, editor and presets."""

import copy, re
import numpy as np
import sound, finish, details, styling


def fields(items):
    defaults, schema = {}, []
    for group, k, name, start, opt, helptext in items:
        defaults[k] = start
        s = dict(group=group, key=k, label=name, help=helptext)
        if isinstance(opt, tuple):
            s.update(min=opt[0], max=opt[1], step=opt[2], unit=opt[3])
        elif opt:
            s.update(options=opt)
        schema.append(s)
    return defaults, schema


ANALYSIS, ANALYSIS_SCHEMA = fields(
    [
        (
            "Analysis",
            "fft",
            "FFT size",
            "2048",
            {str(i): str(i) + " samples" for i in (1024, 2048, 4096, 8192)},
            "Long windows resolve bass but respond later. At 48 kHz, 2048 samples take 43 ms.",
        ),
        (
            "Analysis",
            "threshold",
            "Input floor",
            0.0006,
            (0, 0.1, 0.0001, "RMS"),
            "Ignore PCM below this level before automatic gain. For room noise try 0.003.",
        ),
        (
            "Analysis",
            "bank",
            "Band analysis",
            "peak",
            dict(
                peak="Classic peak",
                rms="Energy · RMS",
                mel="Mel spacing",
                log="Log spacing",
            ),
            "Peak preserves hits. RMS smooths peaks. Mel and Log resample the spectrum.",
        ),
        (
            "Analysis",
            "resolution",
            "Filter resolution",
            24,
            (12, 96, 1, "bins"),
            "Intermediate bands for Mel and Log.",
        ),
        (
            "Analysis",
            "isolation",
            "Peak isolation",
            0,
            (0, 100, 1, "%"),
            "Reduce energy from adjacent bands.",
        ),
        (
            "Pitch",
            "pitch_method",
            "Pitch tracking",
            "off",
            dict(off="Off", peak="Strongest partial", period="Fundamental estimate"),
            "Use with Pitch in modulation. Fundamental works best with single notes.",
        ),
        (
            "Pitch",
            "confidence",
            "Pitch confidence",
            0.55,
            (0, 1, 0.01, ""),
            "Ignore weak matches. Lower if pitch tracking drops out.",
        ),
        (
            "System",
            "master",
            "Master brightness",
            100,
            (0, 100, 1, "%"),
            "Scales all outputs, including active lights. Output ceilings still apply.",
        ),
        (
            "System",
            "monitor_fps",
            "Preview rate",
            22,
            (6, 30, 1, "fps"),
            "Reduce for slower phones. Does not affect DDP timing.",
        ),
        (
            "System",
            "monitor_pixels",
            "Strip preview limit",
            480,
            (60, 2048, 1, "px"),
            "Downsample long strips on the preview link. Panels retain their full shape.",
        ),
    ]
)
DEVICE, DEVICE_SCHEMA = fields(
    [
        (
            "Playback",
            "limit",
            "Brightness ceiling",
            100,
            (0, 100, 1, "%"),
            "Limits this controller independently of presets. Keep WLED power limits enabled.",
        ),
        (
            "Playback",
            "watch_latency",
            "Check controller latency",
            True,
            None,
            "Send an occasional local ping while music is driving this output. See Diagnostics for results.",
        ),
        (
            "Playback",
            "hold_ms",
            "Release after silence",
            1150,
            (0, 10000, 10, "ms"),
            "Keep sending through short silences. A quiet look may go dark. Look delay and WLED timeout add extra time. Static utilities stay on.",
        ),
        (
            "Playback",
            "transition",
            "Change effect",
            "fade",
            dict(
                fade="Crossfade",
                left="Sweep right",
                right="Sweep left",
                centre="From centre",
                dissolve="Dissolve",
                black="Dip to black",
            ),
            "Blend from the last sent frame when applying a new look.",
        ),
        (
            "Playback",
            "fade_ms",
            "Transition time",
            0,
            (0, 5000, 10, "ms"),
            "Zero switches immediately.",
        ),
        (
            "Wiring",
            "rotate",
            "Panel rotation",
            "0",
            {str(n): str(n) + "°" for n in [0, 90, 180, 270]},
            "Clockwise rotation on matrices. For a strip use Reverse.",
        ),
        (
            "Wiring",
            "vertical",
            "Flip rows",
            False,
            None,
            "Swap top and bottom on panels.",
        ),
        (
            "Wiring",
            "mapping",
            "Segment mapping",
            "span",
            dict(span="Span in sequence", copy="Repeat on each"),
            "Span joins ranges. Repeat fits the full effect to each range.",
        ),
    ]
)
DEVICE["segments"] = ""
sources = dict(
    off="Off",
    kick="Sub & kick",
    bass="Bass",
    mid="Mids",
    high="Treble",
    beat="Local attack",
    pulse="Beat",
    downbeat="Downbeat",
    transient="Transient",
    loudness="Loudness",
    spectral="Spectrum centre",
    level="Overall level",
    lfo="Slow wave",
    pitch="Pitch",
)
destinations = dict(
    time="Motion rate",
    amount="Intensity",
    palette="Gradient position",
    dimmer="Brightness",
    shift="Horizontal position",
)
paths = [
    (
        "Live colour", "reactive_palette", "Colour follows sound", "off",
        dict(off="Off", ratio="Ratio", hue="Hue", spectrum="Spectrum", dominant="Dominant frequency"),
        "Ratio compares lows and highs. Hue turns with bass strength. Spectrum changes individual colours from low to high. Choose an effect that uses the palette.",
    ),
    (
        "Live colour", "palette_mix", "Colour blend", 80, (0, 100, 1, "%"),
        "At zero you keep your original gradient. Start near 60% for subtle changes.",
    ),
    (
        "Live colour", "palette_smooth_ms", "Colour glide", 160, (0, 2000, 10, "ms"),
        "Lower for quick flashes. Raise towards 500 ms for slowly changing colour.",
    ),
    (
        "Live colour", "palette_lock", "Keep my colours", False, None,
        "Move through your own colour stops instead of introducing new hues. A single solid colour will stay the same.",
    ),
    (
        "Motion",
        "cycle_beats",
        "Colour cycle",
        0,
        (0, 16, 1, "hits"),
        "Rotate the five palette colours every N detected hits. Zero disables stepping.",
    ),
    (
        "Motion",
        "rate",
        "Time scale",
        1,
        (0.1, 3, 0.01, "×"),
        "Animation speed independent of audio analysis.",
    ),
    (
        "Motion",
        "cycle",
        "Wave period",
        4,
        (0.5, 30, 0.1, "s"),
        "Cycle time for Slow wave modulation.",
    ),
    (
        "Motion",
        "roll",
        "Gradient roll",
        0,
        (-100, 100, 1, "%/s"),
        "Move through the colour stops, turning back at the ends.",
    ),
]
for i, s in enumerate("1234"):
    g = "Modulation " + s
    paths.extend(
        [
            (
                g,
                "input" + s,
                "Source",
                "off",
                sources,
                "Beat follows the pulse, Downbeat follows a bar start and Transient catches sharp hits. Spectrum centre rises with brighter sounds. Pitch requires pitch tracking in Audio.",
            ),
            (
                g,
                "dest" + s,
                "Destination",
                list(destinations)[i],
                destinations,
                "Assign a sound or a wave to a control.",
            ),
            (
                g,
                "depth" + s,
                "Amount",
                50,
                (-100, 100, 1, "%"),
                "Negative amounts reverse the response. Brightness respects the output ceiling.",
            ),
        ]
    )
MOTION, MOTION_SCHEMA = fields(paths)
import accents

FOCUS, FOCUS_SCHEMA = fields(accents.FIELDS)
EXTRAS = dict(
    focus=FOCUS,
    sound=sound.DEFAULT,
    finish=finish.DEFAULT,
    details={},
    motion=MOTION,
    stops=[],
    style=styling.DEFAULT,
)
