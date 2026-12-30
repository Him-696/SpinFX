"""Sendspin transition regressions using the real decoders and a virtual clock."""

from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest

import numpy as np
from aiosendspin.audio.codecs import create_encoder
from aiosendspin.client.models import AudioFormat, PCMFormat
from aiosendspin.models import AudioCodec

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))

from audio_input import AudioInput


class StreamTransition(unittest.TestCase):
    def setUp(self):
        self.played = []
        self.clock = 0
        self.stream = AudioInput(
            lambda x, sr: self.played.append((x, sr)),
            dict(offset_ms=70, visualizer=True),
        )
        self.stream._running = True
        self.stream._client = NS(
            connected=True,
            is_time_synchronized=lambda: True,
            compute_play_time=lambda ts: ts + 5000,
            now_us=lambda: self.clock,
        )
        vis = NS(types=["peak"], tracks_downbeats=False)
        self.stream._stream_start(NS(payload=NS(player=True, visualizer=vis)))

    def packet(self, stamp, count, rate=48000, value=8192):
        fmt = AudioFormat(
            AudioCodec.PCM, PCMFormat(sample_rate=rate, channels=1, bit_depth=16)
        )
        self.stream._packet(stamp, np.full(count, value, "<i2").tobytes(), fmt)

    def peak(self, stamp):
        self.stream.timing.receive(
            [NS(timestamp_us=stamp, peak_strength=150, is_downbeat=None)]
        )

    def due(self, stamp):
        self.clock = stamp + 5000 + 70000
        return self.stream._deliver_due()

    def test_packet_format_change_preserves_one_second_and_marker(self):
        # aiosendspin 14 reports updates on the next packet without a second
        # stream/start callback. The old player silently discarded 60 hops.
        self.peak(1_100_000)
        for i in range(10):
            self.packet(1_000_000 + i * 100_000, 4410, 44100)
        decoder = self.stream._decoder
        self.packet(2_000_000, 4800, value=-8192)
        self.assertIsNot(self.stream._decoder, decoder)
        self.assertEqual(self.stream.status()["queued"], 66)
        self.assertAlmostEqual(self.due(999_999), 0.000001)
        self.assertFalse(self.played)
        for i in range(66):
            self.due(1_000_000 + round(i * 1e6 / 60))
            self.assertEqual(len(self.played), i + 1)
            self.assertEqual(self.stream.timing.totals["peaks"], int(i >= 6))
        self.assertEqual([sr for _, sr in self.played], [44100] * 60 + [48000] * 6)
        np.testing.assert_array_equal(np.concatenate([x for x, _ in self.played]),
                                      np.repeat([0.25, -0.25], [44100, 4800]))
        self.assertEqual(self.stream.status()["drops"], 0)
        self.assertEqual(self.stream.status()["decode_errors"], 0)

    def test_explicit_update_preserves_final_partial_flac_block(self):
        enc = create_encoder("flac", sample_rate=44100, channels=1, bit_depth=16)
        fmt = AudioFormat(
            AudioCodec.FLAC,
            PCMFormat(sample_rate=44100, channels=1, bit_depth=16),
            codec_header=enc.get_header(),
        )
        samples = np.arange(enc.frame_samples, dtype="<i2")
        [(frame, duration)] = enc.process(samples.tobytes(), 0, enc.frame_duration_us)
        self.stream._packet(0, frame, fmt)
        self.stream._stream_start(NS(payload=NS(player=True)))
        self.packet(duration, 800)
        for pos in range(0, len(samples), 735):
            self.due(round(pos * 1e6 / 44100))
        np.testing.assert_array_equal(
            np.concatenate([x for x, _ in self.played]), samples / 32768
        )
        self.assertIsNone(self.due(duration))
        self.assertEqual(self.played[-1][1], 48000)

    def test_clear_at_packet_seam_keeps_only_prior_samples_and_cues(self):
        self.packet(0, 480)
        self.packet(10000, 480, value=-8192)
        self.peak(0)
        self.peak(10000)
        self.stream._stream_clear(NS(payload=NS(roles=None, from_timestamp=10000)))
        self.assertIsNone(self.stream._decoder)
        self.packet(10000, 735, 44100, value=16384)
        self.assertEqual(self.due(0), 0.01)
        self.assertEqual(self.stream.intervals.results["resume_count"], 0)
        self.assertIsNone(self.due(10000))
        self.assertEqual(self.stream.intervals.results["resume_count"], 1)
        self.assertEqual(self.stream.timing.totals["peaks"], 1)
        np.testing.assert_array_equal(np.concatenate([x for x, _ in self.played]),
                                      np.repeat([0.25, 0.5], [480, 735]))

    def test_clear_retains_partial_hop_and_respects_independent_roles(self):
        self.packet(0, 240)
        self.packet(5000, 240)
        self.peak(5000)
        self.stream._stream_clear(
            NS(payload=NS(roles=["player@v1"], from_timestamp=5000))
        )
        self.assertEqual(len(self.stream.timing.pending), 1)
        self.stream._stream_clear(NS(payload=NS(roles=["visualizer"])))
        self.assertFalse(self.stream.timing.pending)
        self.assertIsNone(self.due(0))
        self.assertEqual(len(self.played[0][0]), 240)
        self.assertEqual(self.stream.intervals.results["resume_count"], 0)

    def test_short_tail_has_own_deadline_and_can_expire(self):
        self.stream._wake.clear()
        self.packet(0, 240)
        self.assertTrue(self.stream._wake.is_set())
        self.assertEqual(self.due(-1000), 0.001)
        self.packet(6000, 240)  # Real gap, cannot be joined to the first packet.
        self.assertEqual(self.due(0), 0.006)
        self.assertEqual(len(self.played[0][0]), 240)
        self.assertIsNone(self.due(11000))
        self.assertEqual(len(self.played), 1)
        self.assertEqual(self.stream.status()["late_drops"], 1)

    def test_seek_and_stop_cancel_scheduled_playout(self):
        self.packet(0, 960)
        self.peak(0)
        self.stream._stream_clear(NS(payload=NS(roles=None)))
        self.assertIsNone(self.due(0))
        self.assertFalse(self.stream.timing.pending)
        self.packet(10000, 960)
        self.assertAlmostEqual(self.due(10000), 0.016667)
        self.stream._stream_end()
        self.assertIsNone(self.due(26667))
        self.assertEqual(len(self.played), 1)
        self.assertIsNone(self.stream._decoder)
        self.assertFalse(self.stream.timing.types)
