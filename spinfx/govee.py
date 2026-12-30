"""One whole-light RGB colour via Govee's documented LAN control command."""

import json

import numpy as np

PORT = 4003
MAX_HZ = 5


def representative(rgb):
    """Pick a strong hue family without flattening a multicolour strip into grey.

    Input is the final RGB view in byte values, including the look's dimmers.
    Prefer adjacent hues, even across the red seam. Keep neutrals separate so
    isolated white sparks don't bleach a strongly coloured background.
    """
    r, g, b = rgb.astype(float).T
    peak = np.maximum(np.maximum(r, g), b)
    total = peak.sum()
    if total == 0:
        return (0, 0, 0)
    energy = peak * peak
    span = peak - np.minimum(np.minimum(r, g), b)
    angle = np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)
    sector = np.rint(angle * (6 / np.pi)).astype(int) % 12
    neutral = span <= 0.12 * peak
    sector[neutral] = 12
    bins = np.bincount(sector, weights=energy, minlength=13)
    hues = bins[:12]
    score = hues + 0.5 * (np.roll(hues, 1) + np.roll(hues, -1))
    winner = int(score.argmax())
    if bins[12] >= score[winner]:
        selected = neutral
    else:
        selected = ~neutral & ((sector - winner + 1) % 12 <= 2)
    colour = energy[selected] @ rgb[selected]
    # A short bright pulse must still read on the lamp. Use both the level
    # of the lit pixels and how much of the virtual strip they occupy.
    level = 0.65 * energy.sum() / total + 0.35 * np.sqrt(energy.mean())
    scaled = np.rint(colour * (level / colour.max()))
    return tuple(map(int, scaled))


def packet(rgb):
    data = dict(color=dict(zip("rgb", rgb)), colorTemInKelvin=0)
    return json.dumps(
        dict(msg=dict(cmd="colorwc", data=data)), separators=(",", ":")
    ).encode("ascii")


class Sender:
    """Pace one unicast target without sleeping or queuing old colours."""

    port = PORT
    max_hz = MAX_HZ

    def __init__(self):
        self.last_rgb = None
        self.due = 0.0

    def send(self, sock, host, rgb, cap, refresh):
        colour = representative(rgb)
        peak = max(colour)
        if not peak or not cap:
            return None
        # RGBW reconstruction and transitions can round a channel up by one.
        if peak > cap:
            colour = tuple(round(x * cap / peak) for x in colour)
        if not refresh and self.last_rgb is not None and max(self.last_rgb) <= cap:
            # Suppress tiny fluctuations relative to the last *sent* colour.
            if max(abs(a - b) for a, b in zip(colour, self.last_rgb)) <= 2:
                return None
        sock.sendto(packet(colour), (host, PORT))
        self.last_rgb = colour
        return np.asarray([colour], dtype=np.uint8)
