"""Deterministic visual stimuli for the strip layout review."""
import numpy as np
import dsp
FRAMES = 180
RATE = 60


def stimulus(t):
    # Four test envelopes animate the existing band mixer. No playback.
    def p(positions, drop, rise=0.017):
        s = t - np.array(positions)
        return float(
            np.max(np.clip(s / rise, 0, 1) * np.exp(-np.maximum(s - rise, 0) / drop))
        )

    k = p(
        [0.04, 0.56, 1.07, 1.85, 2.10, 2.62, 3.13, 3.65, 4.17, 4.43, 4.94, 5.46], 0.138
    )
    b = p([0.13, 0.85, 1.36, 1.76, 2.25, 2.90, 3.5, 4.08, 4.67, 5.31], 0.32, 0.078)
    m = p(
        [0.32, 0.55, 1.18, 1.60, 2.0, 2.56, 3.17, 3.41, 3.8, 4.32, 4.70, 5.09],
        0.25,
        0.136,
    )
    h = p(
        [
            0.19,
            0.45,
            0.74,
            1.0,
            1.27,
            1.51,
            1.64,
            2.29,
            2.48,
            2.75,
            2.87,
            3.0,
            3.24,
            3.61,
            3.86,
            4.14,
            4.56,
            4.90,
            5.19,
            5.47,
            5.60,
        ],
        0.080,
    )
    edge = np.clip(min(t * 50, (5.82 - t) * 4), 0.0, 1.0)
    lanes = (0.055 + 0.87 * np.array([k, b, m, h])) * edge
    a = dict(
        dsp.reference(t, 1 / RATE),
        spectrum=np.repeat(lanes, (2, 3, 6, 5)),
        beat=k * edge,
        onset=k > 0.96,
        level=min(1.0, np.linalg.norm(lanes) * 0.70),
    )
    a.update(dict(zip(dsp.KEYS, lanes)))
    return a

INPUTS = [stimulus(i / RATE) for i in range(FRAMES * 2)]
