"""Optional catalogue and multi-layer checks, entirely in memory with synthetic signals."""
from copy import deepcopy
import numpy as np
from mix_audit import ALL, DT, track
from test_palette_path import KINGFISHER, SPECTRUM
from test_preview_accents import configuration
import dsp
import engine
from music_signals import Rhythm


def check_catalogue():
    for mode in ('off', 'spectrum'):
        unchanged = []
        for effect in engine.EFFECTS:
            matrix = effect['layout'] == 'matrix'
            images = []
            for palette in (KINGFISHER, SPECTRUM):
                opts = deepcopy(engine.DEFAULT)
                opts.update(effect=effect['id'], pixels=256 if matrix else 180, rows=16 if matrix else 1,
                            brightness=.8, palette=palette, react_bands=ALL)
                opts['motion'].update(reactive_palette=mode, palette_mix=76,
                                      palette_smooth_ms=1810, palette_lock=False)
                look = engine.Look(opts)
                images.append(np.stack([look.render(a, DT) for a in track(ALL)]))
            if np.array_equal(*images):
                unchanged.append(effect['id'])
        assert not unchanged, (mode, unchanged)
        print(mode, 'palette swap changed pixels for', len(engine.EFFECTS), 'effects', flush=True)


def signal():
    # Two short bursts per second, with higher-frequency attacks in between.
    rate = 44100
    t = np.arange(rate * 8) / rate
    pulses = np.sin(2*np.pi*65*t) * np.exp(-(t % .50)*24) * .55
    pulses += np.sin(2*np.pi*4500*t) * np.exp(-(t % .125)*140) * .04
    # Add midrange content to drive Voice trail in the same stack.
    pulses += np.sin(2*np.pi*620*t) * np.exp(-(t % .50)*9) * .09
    analyser, rhythm = dsp.Analyser(), Rhythm()
    for i, block in enumerate(pulses.reshape(-1, rate//60)):
        analyser.accept(block, rate)
        yield rhythm.update(analyser.read(analyser.last, 1/60), i/60)


def check_overlays():
    samples = list(signal())
    for effect in ('energy', 'mix_zone_gear'):
        for mask in (15, ALL):
            for hz in (60, 22):
                opts = configuration(effect)
                opts.update(react_bands=mask)
                opts["focus"].update(trail="mid", trail_mix=52, wash="pulse", wash_mix=22)
                layers = ['spark', 'chase', 'trail', 'islands', 'wash']
                inputs = [engine.Look(opts)]
                for name in layers:
                    disabled = deepcopy(opts)
                    disabled['focus'][name] = 'off'
                    inputs.append(engine.Look(disabled))
                peaks = np.zeros(len(layers))
                for i in range(8*hz):
                    data = samples[round(60*i/hz)]
                    frames = [look.render(data, 1/hz, preview=hz==22).astype(int) for look in inputs]
                    peaks = np.maximum(peaks, [abs(x-frames[0]).max() for x in frames[1:]])
                assert (peaks>10).all() and inputs[0].accents.hits == 16, (effect, mask, hz, peaks)
                print(effect, mask, hz, 'Hz, 16 chases, peak change per layer', dict(zip(layers,peaks.tolist())))


if __name__ == '__main__':
    check_catalogue()
    check_overlays()
