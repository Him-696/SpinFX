"""Effect-specific controls. The UI and the server share one catalogue."""

import re

SCHEMA = {}
DEFAULT = {}


def _number(key, label, default, lo, hi, step, unit, help):
    return default, dict(
        key=key, label=label, min=lo, max=hi, step=step, unit=unit, help=help
    )


def _amount(key, label, help, lo=0, hi=200):
    return _number(key, label, 100, lo, hi, 1, "%", help)


def _pick(key, label, default, options, help):
    return default, dict(key=key, label=label, options=options, help=help)


def _toggle(key, label, default, help):
    return default, dict(key=key, label=label, help=help)


def _register(key, title, *fields):
    DEFAULT[key] = {spec["key"]: default for default, spec in fields}
    SCHEMA[key] = [dict(spec, group=title) for _, spec in fields]


def validate(key, settings):
    """An empty object means use stock settings. Reject cross-effect keys."""
    if type(settings) is not dict:
        raise ValueError("Expected an effect settings object.")
    if not settings:
        return
    if settings.keys() != DEFAULT.get(key, {}).keys():
        raise ValueError("Check the settings for this effect.")
    for field in SCHEMA[key]:
        value = settings[field["key"]]
        if field.get("type") == "color":
            ok = type(value) is str and re.fullmatch(r"#[0-9a-fA-F]{6}", value)
        elif field.get("type") == "motion_route":
            ok = type(value) is str and re.fullmatch(r"[kbmh1-9]{4}", value)
        elif "options" in field:
            ok = type(value) is str and value in field["options"]
        elif "min" in field:
            ok = (
                type(value) in (int, float)
                and field["min"] <= value <= field["max"]
                and (field["step"] != 1 or int(value) == value)
            )
        else:
            ok = type(value) is bool
        if not ok:
            raise ValueError("Check " + field["label"].lower() + ".")


_ORIGINS = dict(left="Left", centre="Centre", right="Right", edges="Both ends")
_BANDS = ("Bass", "Mids", "Treble")
_DRIVE = dict(
    kick="Sub & kick",
    bass="Bass",
    mid="Mids",
    high="Treble",
    level="Loudness",
    beat="Beat",
)
_REACT = _amount("react", "Music response", "Scale how much sound changes this motion.")
_WIDTH = _amount(
    "width", "Width", "Scale the width independently of intensity.", 15, 300
)
_PEAK = _amount(
    "peak", "Peak light", "Dim or emphasise the marker at the leading edge."
)
_TAIL = _amount("tail", "Trail length", "Control how long the light lingers.", 10, 400)
_CONTRAST = _amount(
    "contrast", "Contrast", "Higher values hide quieter parts of the pattern.", 15, 300
)
_SCALE = _amount(
    "scale", "Pattern density", "Raise this for more, smaller shapes.", 20, 350
)
_CURVE = _number(
    "curve",
    "Response curve",
    1,
    0.25,
    3,
    0.05,
    "×",
    "Below one lifts quiet notes. Above one isolates the peaks.",
)
_SEP = _number(
    "gap", "Gap", 0, 0, 24, 1, " px", "Reserve dark pixels at the end of each section."
)
_HITS = _amount(
    "accent", "Beat accent", "Emphasise or remove the light triggered on each hit."
)
_SPEED = _amount(
    "travel",
    "Travel rate",
    "Adjust the speed of the front without changing its decay.",
    10,
    350,
)


_HUES = _toggle(
    "fix_hues",
    "Even colour spacing",
    False,
    "Redistribute the gradient by perceptual colour distance in OKLab.",
)
_BOUNCE = _toggle(
    "bounce",
    "Bounce at ends",
    True,
    "Turn off for a continuous sweep that wraps across both ends.",
)


_register(
    "energy",
    "Energy",
    *[
        _pick(
            "origin" + str(i),
            name + " origin",
            default,
            _ORIGINS,
            "Choose where this meter starts growing.",
        )
        for i, (name, default) in enumerate(zip(_BANDS, ["left", "centre", "right"]))
    ],
    _amount(
        "sensitivity",
        "Meter sensitivity",
        "Adjust the reach of all three fills.",
        10,
        300,
    ),
    _CURVE,
    _amount("fall", "Fall time", "Stretch the return after a peak.", 10, 500),
    _number(
        "edge", "Edge softness", 1, 1, 32, 1, " px", "Feather the end of each meter."
    ),
    _toggle(
        "dynamic",
        "Brightness follows sound",
        True,
        "Turn off for solid colour at every meter length.",
    ),
    _pick(
        "blend",
        "Mix style",
        "basic",
        dict(basic="Use Look setting", screen="Screen", average="Average"),
        "Use the overlap switch in Look or override it with a softer blend.",
    ),
)


_register(
    "spectrum",
    "Spectrum",
    _pick(
        "rgb_mix",
        "Output channels",
        "RGB",
        {v: v for v in ("RGB", "RBG", "GRB", "GBR", "BRG", "BGR")},
        "Swap the three colour channels in the rendered spectrum.",
    ),
    _amount(
        "raw",
        "Direct signal",
        "Weight of the first colour, following the current spectrum.",
    ),
    _amount(
        "slow",
        "Smoothed signal",
        "Weight of the third colour, following the recent average.",
    ),
    _amount("hit", "Transient signal", "Weight of the fifth colour on rising peaks."),
    _amount("hold", "Peak memory", "Weight of the fifth colour after a peak."),
    _amount(
        "lag", "Smoothing time", "Lengthen the response of the average layer.", 10, 500
    ),
    _TAIL,
)
_register(
    "wavelength",
    "Wavelength",
    _CONTRAST,
    _TAIL,
    _toggle(
        "by_level",
        "Colour by strength",
        False,
        "Let every frequency move through the palette with its level.",
    ),
)
_COUNT = _number(
    "bands",
    "Display bands",
    0,
    0,
    64,
    1,
    "",
    "Zero fits the layout. Above 16 bands, intermediate levels are interpolated.",
)
_SUMMARY = _pick(
    "summary",
    "Frequency grouping",
    "sample",
    dict(sample="Interpolate", peak="Peak", mean="Average", rms="RMS"),
    "Combine nearby frequencies into one displayed level. Select fewer bands to group more frequencies.",
)
_IMPULSE = _number(
    "impulse_decay",
    "Impulse release",
    0,
    0,
    2000,
    5,
    " ms",
    "Hold recent peaks as they fade. Zero follows the original input.",
)
_register(
    "equalizer2d",
    "Equalizer",
    _COUNT,
    _SUMMARY,
    _toggle(
        "center",
        "Grow from centre",
        False,
        "Fill both ways from the middle of a bar or ring.",
    ),
    _toggle(
        "ring",
        "Radial bars",
        False,
        "Arrange the bars around an ellipse. A strip shows the ring as a circle of folded meters.",
    ),
    _pick(
        "power_gradient",
        "Bar colours",
        "height",
        dict(
            height="By height",
            solid="By level",
            progressive="Height and level",
            stretch="Fit to fill",
            frequency="By frequency",
        ),
        "Choose how each bar uses the gradient as its level changes.",
    ),
    _number(
        "filter_ms",
        "Bar smoothing",
        0,
        0,
        800,
        5,
        " ms",
        "Smooth this meter before detecting peaks. Zero follows each sample.",
    ),
    _CURVE,
    _PEAK,
    (
        "#ffffff",
        dict(
            key="peak_color",
            label="Peak colour",
            type="color",
            help="Tint the markers at the ends of the bars. Enable Peak markers under Look.",
        ),
    ),
    _number(
        "peak_percent",
        "Peak thickness",
        0,
        0,
        50,
        1,
        "%",
        "Added thickness as a percentage of the bar height. Zero uses a one-pixel tip.",
    ),
    _toggle(
        "spin",
        "Spin spectrum",
        False,
        "Rotate the radial bars or scroll the flat spectrum.",
    ),
    _pick(
        "frequency_range",
        "Spin trigger",
        "bass",
        _DRIVE,
        "Choose the signal that drives Spin spectrum.",
    ),
    _number(
        "spin_multiplier",
        "Spin speed",
        90,
        -360,
        360,
        1,
        "°/s",
        "Rotation at full signal when Spin spectrum is on. Negative reverses it.",
    ),
    _number(
        "spin_decay",
        "Spin release",
        175,
        0,
        2500,
        5,
        " ms",
        "How long the rotation coasts after the signal falls.",
    ),
    _amount("drop", "Peak fall rate", "Set how fast the peak markers drop.", 5, 350),
    _toggle("order", "Treble first", False, "Swap the frequency order."),
)

# Extension catalogues define their controls next to the matching renderer.
import fx_linear, fx_panel, fx_ensemble

for module in (fx_linear, fx_panel, fx_ensemble):
    module.register_controls(_register, _number, _amount, _pick, _toggle)
