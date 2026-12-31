"""Signal timing, per-feature fallback and routing under synthetic inputs."""

from pathlib import Path
import sys
import unittest
from types import SimpleNamespace as NS

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import composer, dsp, engine
from music_signals import Rhythm
from music_timing import MusicTiming, visualizer_request


def signal(level=.5, **opts):
    x = np.zeros(16)
    x[1] = level
    return dict(kick=level, bass=0., mid=0., high=0., level=level, rms=level,
                beat=0., onset=False, spectrum=x, wave=np.zeros(128), **opts)


class Signals(unittest.TestCase):
    def test_wire_values_and_per_feature_fallback(self):
        request = visualizer_request()
        self.assertEqual(request.types, ["beat", "peak", "spectrum", "loudness"])
        self.assertEqual(request.spectrum.n_disp_bins, 16)
        timing = MusicTiming(True)
        timing.start(NS(types=request.types, tracks_downbeats=True))
        timing.receive([NS(timestamp_us=200000, loudness=32768),
                        NS(timestamp_us=200000, spectrum=[65535] + [0] * 15),
                        NS(timestamp_us=210000, spectrum=[123] * 4)])
        timing.play(199999)
        self.assertFalse(timing.snapshot["available"])
        timing.play(200000)
        clock = Rhythm()
        result = clock.update(signal(markers=timing.snapshot), .2)["music"]
        self.assertEqual(result["source"]["spectrum"], "Sendspin")
        self.assertEqual(result["source"]["loudness"], "Sendspin")
        self.assertEqual(result["source"]["beat"], "Local")
        self.assertEqual(result["spectrum"], [1] + [0] * 15)
        self.assertAlmostEqual(result["loudness"], .5, places=3)
        timing.play(360000)
        result = clock.update(signal(.1, markers=timing.snapshot), .36)["music"]
        self.assertEqual(result["source"]["loudness"], "Local")
        self.assertEqual(result["spectrum"][1], .1)
        self.assertAlmostEqual(result["loudness"], 2/3, places=3)

    def test_sender_events_have_priority_never_repeat_and_reset_on_seek(self):
        timing = MusicTiming(True)
        timing.start(NS(types=["beat", "peak"], tracks_downbeats=True))
        timing.receive([NS(timestamp_us=40000, is_downbeat=True),
                        NS(timestamp_us=65000, peak_strength=102)])
        clock = Rhythm()
        for t in range(0, 180000, 10000):
            timing.play(t)
            f = clock.update(signal(markers=timing.snapshot), t / 1e6)["music"]
            self.assertEqual(f["counts"]["beat"], int(t >= 40000))
            self.assertEqual(f["counts"]["downbeat"], int(t >= 40000))
            self.assertEqual(f["counts"]["transient"], int(t >= 65000))
            if t == 70000:
                self.assertAlmostEqual(f["transient"], .4)
        timing.clear()
        timing.play(180000)
        after = clock.update(signal(0, markers=timing.snapshot), .18)["music"]
        self.assertEqual((after["beat"], after["transient"], after["downbeat"]), (0,0,0))
        self.assertEqual(after["counts"], f["counts"])

    def test_scheduled_beat_does_not_run_twice_in_silence(self):
        clock = Rhythm()
        cues = dict(epoch=1, available=("beat",), beat=(10, 1.))
        for n in range(10):
            out = clock.update(signal(0, markers=cues), n / 60)
        self.assertEqual(out["music"]["counts"]["beat"], 1)
        look = engine.Look(dict(engine.DEFAULT))
        look.render(out, 1/60)
        self.assertEqual(look.mixed["pulse"], 0.)

    def test_local_cadence_separate_from_faster_attacks_and_stops_in_silence(self):
        clock = Rhythm()
        for i in range(301):
            frame = signal(.82 if i % 120 == 0 else .5 if i % 30 == 0 else .09)
            if i % 15 == 6:
                frame["spectrum"][14] = .86
            music = clock.update(frame, i / 60)["music"]
            if i < 90:
                self.assertEqual(music["source"]["downbeat"], "Waiting")
        self.assertEqual(music["source"]["downbeat"], "Estimated 4/4")
        self.assertEqual(music["bpm"], 120)
        self.assertEqual(music["counts"], dict(beat=11, downbeat=2, transient=31))
        for i in range(301, 440):
            quiet = clock.update(signal(0), i / 60)["music"]
        self.assertEqual(quiet["counts"], music["counts"])
        self.assertEqual(quiet["bpm"], 0.)
        self.assertEqual(set(quiet["source"].values()), {"Waiting"})

    def test_real_pcm_beat_and_treble_click_rates(self):
        for rate in (44100, 48000):
            for bpm in (75, 120, 174):
                with self.subTest(rate=rate, bpm=bpm):
                    a = dsp.Analyser()
                    clock = Rhythm()
                    t = np.arange(rate * 5) / rate
                    samples = np.sin(2*np.pi*65*t)*np.exp(-(t % (60/bpm))*24)*.55
                    samples += np.sin(2*np.pi*4500*t)*np.exp(-(t % (15/bpm))*140)*.04
                    for i, block in enumerate(samples.reshape(-1, rate // 60)):
                        a.accept(block, rate)
                        audio = a.read(a.last, 1 / 60)
                        music = clock.update(audio, i/60)["music"]
                    self.assertAlmostEqual(music["bpm"], bpm, delta=3)
                    self.assertGreater(music["counts"]["transient"], music["counts"]["beat"])

    def test_modulation_gate_mask_and_stale_attack(self):
        frame = Rhythm().update(signal(.6), 0.)
        for key in ("pulse", "transient", "downbeat", "loudness", "spectral"):
            o = dict(engine.DEFAULT, motion=dict(engine.DEFAULT["motion"], input1=key))
            engine.validate(o)
            active = engine.Look(o)
            active.render(frame, 1/60)
            if key != "downbeat":
                self.assertGreater(active.mixed[key], 0.)
            for muted in [dict(o, react_bands=8), dict(o, sound=dict(o["sound"], gate=92))]:
                look = engine.Look(muted)
                look.render(frame, 1/60)
                self.assertEqual(look.mixed[key], 0.)
            active.render(dict(frame, attack_expired=True), 1/60)
            self.assertEqual(active.mixed[key], 0.)

    def test_palette_and_creator_take_remote_continuous_signals_but_obey_masks(self):
        f = Rhythm().update(signal(.6), 0.)
        f["music"].update(spectrum=[0.] * 15 + [1.], loudness=.28)
        for src, expected in (("loudness",.28),("spectral",1.)):
            layer = dict(composer.describe()["layer"], source=src, trigger="level")
            recipe = dict(name="Levels",layout="strip",layers=[layer])
            look = engine.Look(dict(engine.DEFAULT, composition=recipe))
            look.render(f, 1/60)
            self.assertAlmostEqual(look.mixed[src],expected)
            self.assertEqual(look.mixed["colour_spectrum"][-1],1.)
            self.assertAlmostEqual(look.state["composer"][-1][0].previous[0],expected)
            look = engine.Look(dict(look.o, react_bands=8))
            look.render(f, 1/60)
            self.assertEqual(max(look.mixed["colour_spectrum"]),0.)
            self.assertEqual(look.state["composer"][-1][0].previous[0],0.)

    def test_creator_local_pulse_downbeat_transient_and_strict_mode(self):
        def look(trigger):
            layer = dict(composer.describe()["layer"], trigger=trigger)
            recipe = dict(name="Signals", layout="strip", layers=[layer])
            return engine.Look(dict(engine.DEFAULT, composition=recipe))
        clock = Rhythm()
        looks = [look(k) for k in ("beat", "bar", "peak", "beat_strict", "bar_strict", "peak_strict")]
        for i in range(145):
            f = signal(.9 if i % 120 == 0 else .6 if i % 30 == 0 else .21)
            if i % 15 == 8:
                f["spectrum"][14] = .85
            frame = clock.update(f, i / 60)
            for obj in looks:
                obj.render(frame, 1/60)
        self.assertEqual([o.state["composer"][-1][0].hits for o in looks], [5, 1, 15, 0, 0, 0])


if __name__ == "__main__":
    unittest.main()
