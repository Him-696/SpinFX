"""Settings migration, gradient routing, pixel maps and transitions."""

import copy
import re
import numpy as np
import accents
import audio_palette
from tuning import *


def check_fields(data, default, fields):
    if type(data) != dict or data.keys() != default.keys():
        raise ValueError("Incomplete settings.")
    for item in fields:
        val = data[item["key"]]
        if "options" in item:
            ok = type(val) == str and val in item["options"]
        elif "min" in item:
            ok = (
                type(val) in ((int,) if item["step"] >= 1 else (int, float))
                and item["min"] <= val <= item["max"]
            )
        else:
            ok = type(val) == bool
        if not ok:
            raise ValueError("Check " + item["label"])


def validate(o):
    sound.validate(o["sound"])
    finish.validate(o["finish"])
    styling.validate(o["style"])
    details.validate(o["effect"], o["details"])
    check_fields(o["focus"], FOCUS, FOCUS_SCHEMA)
    check_fields(o["motion"], MOTION, MOTION_SCHEMA)
    check_fields(o["device"], DEVICE, DEVICE_SCHEMA)
    indices(o)
    stops = o["stops"]
    if type(stops) != list or (stops and not 2 <= len(stops) <= 24):
        raise ValueError("Choose 2 to 24 gradient stops.")
    last = -1
    for item in stops:
        if not (
            type(item) == list
            and len(item) == 2
            and type(item[0]) == int
            and last < item[0] <= 100
            and type(item[1]) == str
            and re.fullmatch("#[0-9a-fA-F]{6}", item[1])
        ):
            raise ValueError("Check gradient colours and stop positions.")
        last = item[0]
    if stops and (stops[0][0] != 0 or last != 100):
        raise ValueError("Keep stops at both ends.")


def migrate(cfg):
    """Add missing release fields in memory, without rewriting the original on load."""
    audio = cfg.get("audio")
    if isinstance(audio, dict):
        audio.setdefault("visualizer", False)
    if (
        isinstance(audio, dict)
        and not {"toothspin", "toothspin_offset_ms"} & audio.keys()
    ):
        audio.update(toothspin=False, toothspin_offset_ms=0)
    cfg.setdefault("analysis", copy.deepcopy(ANALYSIS))
    for o in cfg.get("outputs", []):
        if type(o) == dict and not o.keys() & EXTRAS.keys() and "device" not in o:
            o.update(copy.deepcopy(EXTRAS), device=copy.deepcopy(DEVICE))
        if isinstance(o, dict):
            o.setdefault("protocol", "wled")
            o.setdefault("native", False)
        if isinstance(o, dict) and isinstance(o.get("device"), dict):
            o["device"].setdefault("watch_latency", DEVICE["watch_latency"])
    for p in cfg.get("presets", {}).values():
        if type(p) == dict and not p.keys() & EXTRAS.keys():
            p.update(copy.deepcopy(EXTRAS))
    # 0.7 has a complete advanced schema except for the new lens settings.
    for item in [*cfg.get("outputs", []), *cfg.get("presets", {}).values()]:
        if (
            isinstance(item, dict)
            and (EXTRAS.keys() - {"style", "focus"}) <= item.keys()
        ):
            item.setdefault("style", copy.deepcopy(styling.DEFAULT))
            item.setdefault("focus", copy.deepcopy(FOCUS))
        if isinstance(item, dict):
            item.setdefault("react_bands", 15)
            item.setdefault("signal_gains", [1.0] * 5)
            item.setdefault("composition", {})
            if isinstance(item.get("focus"), dict):
                for _, key, *_ in accents.LAYER_FIELDS:
                    item["focus"].setdefault(key, FOCUS[key])
            if isinstance(item.get("motion"), dict):
                for key in audio_palette.FIELDS:
                    item["motion"].setdefault(key, MOTION[key])
    return cfg


def describe():
    return dict(
        sound=sound.SCHEMA,
        finish=finish.SCHEMA,
        style=styling.SCHEMA,
        focus=FOCUS_SCHEMA,
        # Advanced edits individual movement inputs. Keep the assignment in
        # detail_defaults, without sending a menu of all combinations.
        details={
            key: [
                s for s in specs if not (key.startswith("mix_") and s["key"] == "order")
            ]
            for key, specs in details.SCHEMA.items()
        },
        detail_defaults=details.DEFAULT,
        motion=MOTION_SCHEMA,
        analysis=ANALYSIS_SCHEMA,
        analysis_defaults=ANALYSIS,
        device=DEVICE_SCHEMA,
    )


def indices(o):
    s = o["device"]["segments"]
    if type(s)==str and s.startswith('map:'):
        n=o['pixels']
        values=s[4:].split(',')
        if o['protocol']!='wled' or len(values)!=n or len(s)>21000:
            raise ValueError('Use one physical address per logical LED on a WLED output.')
        seen=set()
        src=[]
        dest=[]
        for logical,item in enumerate(values):
            if item=='-':
                continue
            if not re.fullmatch(r'[1-9][0-9]{0,3}',item) or int(item)>n or item in seen:
                raise ValueError('Each LED address must be unique and in range.')
            seen.add(item)
            src.append(logical)
            dest.append(int(item)-1)
        if not src:
            raise ValueError('Map at least one LED.')
        return np.array(dest, dtype=int), np.array(src,dtype=int)
    if type(s) != str or len(s) > 384:
        raise ValueError("Check segment list.")
    if not s.strip():
        return None
    if o["rows"] != 1:
        raise ValueError("Clear strip ranges before switching to a panel.")
    n = o["pixels"]
    chunks = []
    for part in s.split(","):
        match = re.fullmatch(r"\s*([0-9]{1,4})\s*-\s*([0-9]{1,4})\s*", part)
        if not match or len(chunks) >= 32:
            raise ValueError("Use up to 32 ranges, for example 1-60,120-61.")
        i, j = map(int, match.groups())
        if min(i, j) < 1 or max(i, j) > n:
            raise ValueError("Segment outside this strip.")
        chunks.append(np.linspace(i - 1, j - 1, abs(j - i) + 1, dtype=int))
    dest = np.concatenate(chunks)
    if len(np.unique(dest)) != len(dest):
        raise ValueError("Strip ranges must not overlap.")
    if o["device"]["mapping"] == "span":
        chunks = [dest]
    return dest, np.concatenate(
        [np.rint(np.linspace(0, n - 1, len(c))).astype(int) for c in chunks]
    )


class Motion:
    def __init__(self, o, base):
        self.cfg = o["motion"]
        self.reactive = (
            audio_palette.ReactivePalette(self.cfg)
            if self.cfg["reactive_palette"] != "off" and self.cfg["palette_mix"]
            else None
        )
        self.paths = [
            (self.cfg["input" + s], self.cfg["dest" + s], self.cfg["depth" + s] * 0.01)
            for s in "1234"
            if self.cfg["input" + s] != "off"
        ]
        self.base = base
        self.stops = None
        if o["stops"]:
            pos, hexes = zip(*o["stops"])
            cols = np.array([list(bytes.fromhex(h[1:])) for h in hexes]) / 255
            self.stops = np.stack(
                [np.interp(np.linspace(0, 100, 401), pos, y) for y in cols.T], axis=1
            )
        self.roll = self.cfg["roll"] / 100
        self.time = 0.0
        self.hits = 0
        self.intensity = o["intensity"]

    def apply(self, m, dt, params):
        speed = self.cfg["rate"]
        shift = 0.0
        level = 1.0
        phase = self.roll * self.time
        amount = self.intensity
        for src, dest, depth in self.paths:
            if src == "lfo":
                signal = 0.5 - 0.5 * np.cos(2 * np.pi * self.time / self.cfg["cycle"])
            elif src == "pitch":
                signal = np.clip(np.log2(max(55, m.get("pitch", 0)) / 55) / 5, 0, 1)
            else:
                signal = m.get(src, 0.0)
            v = signal * depth
            if dest == "time":
                speed *= max(0.1, 1 + v * 2)
            elif dest == "amount":
                amount += v
            elif dest == "palette":
                phase += v
            elif dest == "dimmer":
                level += v
            elif dest == "shift":
                shift += v
        params["intensity"] = min(1, max(0, amount))
        ramp = self.stops
        base = self.base
        if self.cfg["cycle_beats"]:
            self.hits += int(bool(m["onset"]))
            step = (self.hits // self.cfg["cycle_beats"]) % 5
            if step:
                if self.stops is None:
                    base = np.roll(self.base, step, axis=0)
                else:
                    ramp = np.roll(self.stops, step * 80, axis=0)
        if phase:
            pal = base if ramp is None else ramp
            # Reflect at the ends so different end colours never jump at the seam.
            x = (1 - np.abs((np.linspace(0, 1, 401) + phase) % 2 - 1)) * (len(pal) - 1)
            i = np.minimum(x.astype(int), len(pal) - 2)
            ramp = pal[i] + (pal[i + 1] - pal[i]) * (x - i)[:, None]
        if self.reactive is not None:
            if ramp is None:
                base = self.reactive.transform(base, m, dt)
            else:
                ramp = self.reactive.transform(ramp, m, dt)
        if ramp is None:
            params["palette"] = base
            params.pop("ramp", None)
        else:
            params["palette"] = ramp[::100]
            params["ramp"] = ramp
        self.time += dt
        return dt * min(4, max(0.05, speed)), level, shift


def transition(old, new, progress, style):
    if progress >= 1:
        return new
    if progress <= 0:
        return old
    if style == "black":
        return ((old if progress < 0.5 else new) * abs(1 - 2 * progress) + 0.5).astype(
            np.uint8
        )
    if style == "fade":
        weight = progress
    else:
        x = np.linspace(0, 1, len(new))
        if style == "centre":
            x = np.abs(2 * x - 1)
        if style == "right":
            x = 1 - x
        if style == "dissolve":
            x = (np.arange(len(new)) * 0.61803398875) % 1
        weight = np.clip((progress * 1.1 - x) * 10, 0, 1)[:, None]
    return (old * (1 - weight) + new * weight + 0.5).astype(np.uint8)
