"""Clock gaps are evidence only. Keep packet gap measurements unchanged."""

import unittest

from clock_probe import compare


class ClockProbeTests(unittest.TestCase):
    def test_local_overlap_excludes_touching_or_unrelated_intervals(self):
        # Longest receipt gap is [4, 9]. The 6 s clock interval [3, 9]
        # overlaps it by 5 s. The 10 s interval starting at 9 only touches.
        result = compare([-100, 0, 1, 3, 9, 19, 50], [1, 4, 9, 10])
        self.assertEqual(result["max_interval_ms"], 10000)
        self.assertEqual(result["max_interval_at_worst_receive_ms"], 6000)
        self.assertEqual(result["max_overlap_ms"], 5000)

    def test_short_or_incomplete_observation(self):
        self.assertIsNone(compare([1, 2], [1]))
        with self.assertRaises(RuntimeError):
            compare([1, 2], [1, 3])
