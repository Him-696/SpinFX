"""Compare Studio frame bytes with a captured WLED packet, entirely in memory."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from copy import deepcopy
import numpy as np
from mix_audit import track, ALL, DT
import engine

SPECTRUM = ['#ff3152', '#ffcb27', '#45e96c', '#22bcff', '#a04eff']
KINGFISHER = ['#112149', '#0071bb', '#23dbda', '#ff7414', '#fff0b5']


class Capture:
    def __init__(self):
        self.payload = bytearray()

    def sendto(self, packet, dest):
        self.payload.extend(packet[10:])
        return len(packet)


class PalettePath(unittest.TestCase):
    def draw(self, fx, mask, palette, mode='rgb', dynamic='off', smooth=1810):
        opt=deepcopy(engine.DEFAULT)
        opt.update(effect=fx, pixels=180, mode=mode, brightness=1., fps=40,
                   react_bands=mask, palette=palette)
        opt['motion'].update(reactive_palette=dynamic, palette_mix=76,
                             palette_smooth_ms=smooth, palette_lock=False)
        preview=engine.Look(opt)
        room=engine.Output(dict(opt, enabled=True, host='127.0.0.1'))
        frames=[]
        for a in track(ALL):
            now=room.next
            a=dict(a,attack_at=now)
            sink=Capture()
            step=now-room.last if room.last is not None else DT
            # Match the simulated preview and sender clocks. Time spent waiting
            # on the test host must not become a simulated late packet.
            with patch.object(engine, "time", SimpleNamespace(monotonic=lambda: now)):
                room.tick(sink,a,now,False)
            self.assertAlmostEqual(step, DT)
            self.assertFalse(room.err, room.err)
            self.assertEqual(len(sink.payload),180*(4 if mode=='rgbw' else 3))
            frame=preview.render(a,step,preview=True)
            self.assertEqual(frame.tobytes(),sink.payload)
            frames.append(engine.view(frame))
        return np.stack(frames).astype(np.int16)

    def test_escapement_palette_reaches_preview_and_ddp(self):
        for mask in (15, ALL, *(1 << i for i in range(9))):
            with self.subTest(mask=mask):
                first=self.draw('mix_zone_gear',mask,SPECTRUM)
                second=self.draw('mix_zone_gear',mask,KINGFISHER)
                self.assertGreater(abs(first-second).max(),10)

    def test_unlocked_spectrum_and_rgbw(self):
        for fx in ('energy','mix_zone_gear'):
            with self.subTest(effect=fx):
                first=self.draw(fx,ALL,SPECTRUM,'rgbw','spectrum')
                second=self.draw(fx,ALL,KINGFISHER,'rgbw','spectrum')
                self.assertGreater(abs(first-second).max(),10)


if __name__=='__main__':
    unittest.main()
