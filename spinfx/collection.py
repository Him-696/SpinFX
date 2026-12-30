"""Starter looks are independent of the user library and of every physical output."""

from copy import deepcopy
import details
from engine import DEFAULT, validate

# A colour ramp, per-instrument settings, then post-processing. No address, brightness or power state.
RECIPES = [
    (
        "Soft focus",
        "line_ink",
        "14285d 345fa7 807bfb f599bc ffd6ad",
        dict(dry=1060),
        dict(blur=2, audio_hue=25),
        dict(tint=35, shadows="#21218d", lights="#ffaf62"),
    ),
    (
        "Neon quay",
        "grid_harbour",
        "230d4c 5c52ff 00cdcd f982b1 ffdc90",
        dict(blocks=12),
        dict(audio_hue=22),
        dict(tint=23, lights="#ffbc86", shadows="#6b81ff"),
    ),
]


def build(keys):
    bank = {}
    for name, key, colours, edits, finish, style in RECIPES:
        output = deepcopy(DEFAULT)
        output.update(
            effect=key,
            palette=["#" + v for v in colours.split()],
            details={**details.DEFAULT[key], **edits},
        )
        output["style"].update(style)
        output["finish"].update(finish)
        validate(output)
        bank[name] = {k: output[k] for k in keys}
    # These are opt-in drafts. Existing saved looks and output limits stay intact.
    for name, kind, swatches in (
        ("Energy · Smooth", "energy", "ff00ff 8000ff 0000ff 4200ff 8400ff"),
        ("Spectrum · Studio", "spectrum", "1355ff 34a4ff 06ffff fffec9 ff5990"),
        ("Ember", "wled-143", "ef2a12 eb4756 fe7e19 ffb33a fff38d"),
        ("New wave", "wled-133", "8737dd 447bfc 59cdf9 2ae0bb abfff0"),
        ("Floodlights", "grid_plan", "7645ef 5e67ff 76a0fe 8deae6 b8fe82"),
        ("Icefall", "wled-156", "707afa 508cf7 45bdf2 81e4ff cbf2ff"),
        ("Fracture", "crystal-fault", "421db6 c243df fc5ba4 d23a51 ffca90"),
        ("Flicker", "line_flipboard", "174daa 405fec 776afe c6acff ffffea"),
    ):
        o = deepcopy(DEFAULT)
        o.update(
            effect=kind,
            palette=["#" + v for v in swatches.split()],
            details=deepcopy(details.DEFAULT.get(kind, {})),
        )
        if kind == "energy":
            o.update(
                speed=1.0,
                intensity=0.06,
                additive=False,
                gains=[0.47, 0.39, 0.49, 0.66],
            )
            o["details"]["edge"] = 5
            o["sound"].update(attack_ms=10, release_ms=20)
            o["finish"].update(blur=6, rise=15, trail=25)
        validate(o)
        bank[name] = {k: o[k] for k in keys}
    return bank
