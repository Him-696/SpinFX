"""DDP queue pressure with a deterministic sender and no real network."""

import errno
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))

import dsp
import engine


class OutputRecovery(unittest.TestCase):
    def setUp(self):
        self.now = 10.0
        self.audio = dict(dsp.reference(1, 1 / 60), onset=False)
        self.options = dict(engine.DEFAULT, host="127.0.0.1", enabled=True, fps=60)
        clock = patch.object(engine, "time", SimpleNamespace(monotonic=lambda: self.now))
        clock.start()
        self.addCleanup(clock.stop)

    def draw(self, room, sock, held=False):
        room.tick(sock, self.audio, self.now, held)

    def test_sender_gap_breakdown_and_release(self):
        room = engine.Output(dict(self.options, pixels=180, mode="rgbw"))
        image = np.ones((180, 4), dtype=np.uint8)
        sock = Mock()
        self.draw(room, sock)
        self.now += .050
        def render(*args):
            self.now += .065
            return image
        def send(data, target):
            self.now += .005
            return len(data)
        room.look.render = render
        sock.sendto.side_effect = send
        self.draw(room, sock)
        parts = dict(before_ms=50., render_ms=65., dispatch_ms=5., errors=0)
        self.assertEqual(room.status(self.now)["last_stall_ms"], 120)
        self.assertEqual(room.status(self.now)["last_stall_parts"], parts)
        self.draw(room, sock, held=True)
        self.now += .75
        self.draw(room, sock)
        self.assertEqual(room.status(self.now)["stalls"], 1)
        self.assertEqual(room.status(self.now)["last_stall_parts"], parts)

    def test_gap_after_retries_includes_only_intervening_errors(self):
        room = engine.Output(self.options)
        sock = Mock()
        busy = BlockingIOError(errno.EAGAIN, "busy")
        sock.sendto.side_effect = [None, busy, busy, busy, None, None]
        for _ in range(5):
            self.draw(room, sock)
            self.now = room.next
        parts = room.status(self.now)["last_stall_parts"]
        self.assertEqual(parts["errors"], 3)
        self.assertEqual(parts["before_ms"], 133.33)
        self.now += .3
        self.draw(room, sock)
        self.assertEqual(room.status(self.now)["last_stall_parts"]["errors"], 0)

    def test_transient_error_drops_one_frame_and_keeps_animation_clock(self):
        for code in (errno.EAGAIN, errno.EWOULDBLOCK, errno.ENOBUFS):
            with self.subTest(code=code):
                room = engine.Output(self.options)
                sock = Mock()
                sock.sendto.side_effect = [None, OSError(code, "busy"), None]
                self.draw(room, sock)
                previous = room.previous
                self.now = room.next
                self.draw(room, sock)
                self.assertEqual(room.health.total, 1)
                self.assertIs(room.previous, previous)
                self.assertIn("busy", room.err)
                self.assertAlmostEqual(room.next - self.now, 1 / 60)
                self.now += 0.001
                self.draw(room, sock)
                self.assertEqual(sock.sendto.call_count, 2)
                self.now = room.next
                with patch.object(room.look, "render", wraps=room.look.render) as render:
                    self.draw(room, sock)
                self.assertAlmostEqual(render.call_args.args[1], 1 / 60)
                status = room.status(self.now)
                self.assertEqual(status["send_errors"], 1)
                self.assertEqual(status["sent_frames"], 2)
                self.assertEqual(status["max_gap_ms"], 33.33)
                self.assertFalse(room.err)

    def test_split_frame_restarts_at_zero_without_pushing_incomplete_pixels(self):
        for mode, channels in (("rgb", 3), ("rgbw", 4)):
            for fail_at in (0, 1, 2):
                with self.subTest(mode=mode, fail_at=fail_at):
                    room = engine.Output(dict(self.options, pixels=1000, mode=mode))
                    room.seq = 15
                    first = np.full((1000, channels), 33, dtype=np.uint8)
                    second = np.full_like(first, 77)
                    room.look.render = Mock(side_effect=[first, second])
                    accepted = []

                    def send(packet, addr):
                        if len(accepted) == fail_at and room.health.errors == 0:
                            raise BlockingIOError(errno.EAGAIN, "busy")
                        accepted.append(packet)
                        return len(packet)

                    sock = SimpleNamespace(sendto=send)
                    self.draw(room, sock)
                    self.assertEqual(room.health.total, 0)
                    self.assertIsNone(room.previous)
                    self.assertEqual(len(accepted), fail_at)
                    self.assertFalse(any(p[0] & 1 for p in accepted))
                    self.now += 1 / 60
                    self.draw(room, sock)
                    self.assertEqual(room.health.total, 1)
                    self.assertEqual(
                        accepted[fail_at:], list(engine.packets(second, (14 + fail_at) % 15 + 1))
                    )
                    self.assertIs(room.previous, second)

    def test_persistent_pressure_is_bounded_per_controller_and_resets(self):
        system = engine.Engine()
        other = dict(self.options, host="127.0.0.2", id="other")
        system.update([self.options, other])
        room, healthy = system.rooms.values()
        blocked = Mock()
        blocked.sendto.side_effect = OSError(errno.ENOBUFS, "busy")
        ok = Mock()
        for count in range(9):
            self.draw(room, blocked)
            self.draw(healthy, ok)
            self.assertAlmostEqual(room.next - self.now, min(1, 2**count / 60))
            # This target still has its normal phase guard even when
            # the fake clock jumps straight to a congested target's retry.
            self.assertTrue(0.012 <= healthy.next - self.now <= 0.017)
            self.now += 0.001
            self.draw(room, blocked)
            self.assertEqual(blocked.sendto.call_count, count + 1)
            self.now = room.next
        self.assertEqual(healthy.health.total, 9)
        system.update([dict(self.options, speed=0.45), other])
        room = system.rooms["main"]
        self.now -= 0.5
        self.draw(room, blocked)
        self.assertEqual(blocked.sendto.call_count, 9)
        self.now = room.next
        self.draw(room, ok, held=True)
        self.assertEqual(room.health.total, 0)
        self.draw(room, ok)
        self.assertEqual(room.health.total, 1)
        self.now = room.next
        self.draw(room, blocked)
        self.assertAlmostEqual(room.next - self.now, 1 / 60)

    def test_slow_failed_send_cannot_trigger_catch_up_burst(self):
        room = engine.Output(self.options)

        def slow(*_):
            self.now += 0.35
            raise OSError(errno.ENOBUFS, "busy")

        sock = Mock()
        sock.sendto.side_effect = slow
        self.draw(room, sock)
        self.assertAlmostEqual(room.next - self.now, 1 / 60)
        self.draw(room, sock)
        self.assertEqual(sock.sendto.call_count, 1)

    def test_other_failures_keep_existing_one_second_backoff(self):
        for case in ("render", "govee", "unreachable"):
            with self.subTest(case=case):
                protocol = "govee" if case == "govee" else "wled"
                room = engine.Output(dict(self.options, protocol=protocol))
                sock = Mock()
                code = errno.ENETUNREACH if case == "unreachable" else errno.EAGAIN
                error = OSError(code, "failed")
                if case == "render":
                    room.look.render = Mock(side_effect=error)
                else:
                    sock.sendto.side_effect = error
                self.draw(room, sock)
                self.assertEqual(room.health.errors, 1)
                self.assertEqual(room.next, self.now + 1)
                self.assertEqual(room.health.total, 0)


if __name__ == "__main__":
    unittest.main()
