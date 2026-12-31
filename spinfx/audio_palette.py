"""Audio-colour transforms. The underlying effect still determines the lit pixels."""
from math import expm1
import numpy as np

# These are the only additions to an existing motion block during an upgrade.
FIELDS = ("reactive_palette", "palette_mix", "palette_smooth_ms", "palette_lock")


class ReactivePalette:
    def __init__(self, options):
        self.mode = options["reactive_palette"]
        self.mix = options["palette_mix"] / 100
        self.tau = options["palette_smooth_ms"] / 1000
        self.lock = options["palette_lock"]
        self.levels = np.zeros(16)
        self.x = {n: np.linspace(0, 1, n) for n in (5, 401)}
        self.bins = np.linspace(0, 1, 16)

    def transform(self, original, sound, dt):
        # Each output uses its own filtered bands, including its mute mask.
        f = -expm1(-max(0, dt) / self.tau) if self.tau else 1.
        self.levels += f * (np.asarray(sound.get("colour_spectrum", sound["spectrum"])) - self.levels)
        s = self.levels
        peak = float(s.max())
        if peak < 1e-5 or not self.mix:
            return original
        x = self.x[len(original)]
        if self.mode == "spectrum":
            # A five-colour effect still needs every bin to have a voice.
            local = (np.maximum.reduceat(s, [0, 3, 6, 10, 13]) if len(x) == 5
                     else np.interp(x, self.bins, s))
            position = x * .58 + .42 * local
            weight = self.mix * np.minimum(1, 2 * local)[:, None]
        elif self.mode == "dominant":
            peak_bin = int(s.argmax())
            # Centroid of the local peak avoids jitter across neighbouring bins.
            region = slice(max(0, peak_bin-1), min(16, peak_bin+2))
            weights = s[region] ** 2
            centre = float(self.bins[region] @ weights) / max(1e-12, weights.sum())
            position = .8 * centre + .2 * x
            weight = self.mix * min(1, 2 * peak)
        elif self.mode == "ratio":
            # Blend low / middle / high energy into a pitch-independent colour centre.
            low, mid, high = s[:5].max(), s[5:11].max(), s[11:].max()
            centre = (high + .5 * mid) / (low + mid + high)
            position = .72 * centre + .28 * x
            weight = self.mix * min(1, 2 * peak)
        else:
            position = .60 * s[:5].max() + .22 * peak + .18 * x
            weight = self.mix * min(1, 2 * peak)
        if self.lock:
            # Interpolate only along the user's gradient, including uneven stops.
            target = np.stack([np.interp(position, x, y) for y in original.T], axis=1)
        else:
            # Map low notes through amber and middle voices to blue and violet.
            phase = (position[:, None] * .77 + .035) * 6
            wheel = np.abs((phase + (0, 4, 2)) % 6 - 3) - 1
            target = .055 + .945 * np.clip(wheel, 0, 1)
        return original + (target - original) * weight
