"""Offline model of WLED v16.1.0, Python 3 stdlib. No socket or device access.

Read wled00/e131.cpp lines 78-93, udp.cpp 529-541, FX_fcn.cpp 1815-1819.
SpinFX sends a whole 180-address RGBW frame in one 730-byte DDP datagram
(10-byte header + 720 data bytes), PUSH set. Model one newest pending frame.
Assume default or 62 fps WLED target, no overrides or other inputs, no loss,
fixed sender rate, no send jitter, and a 1 ms controller service opportunity.
The optional missed service opportunities are a stress assumption only.
No packet reordering, real scheduling, render costs, or LED bus emulation.
At 800 kHz 180 RGBW pixels take ~7.2 ms excluding latch, below the 16 ms
gate modelled. Count show calls, not light emission or WLED smoothed FPS.
"""
from random import Random
from math import ceil

def trial(rate, jitter_ms=0, hold_ms=0, missed_poll=0, target=62, seconds=60, seed=913):
    gate_ms = min(16, 1000 // target)
    delay, service = Random(seed), Random(seed+1)
    # Baseline one-way delay of 3 ms. Hold packets arriving halfway through
    # the run for one burst, then release FIFO at a minimum spacing of 1 ms.
    burst = seconds*500
    arrivals = []
    for frame in range(rate * seconds):
        a = frame*1000/rate + 3 + delay.uniform(-jitter_ms, jitter_ms)
        if burst <= a < burst + hold_ms:
            a = burst + hold_ms
        arrivals.append(max(a, arrivals[-1]+1) if arrivals else a)
    shown = []
    last_shown, received = 0, 0
    last_time = -gate_ms
    for tick in range(ceil(arrivals[-1])+1000):
        while received < len(arrivals) and arrivals[received] <= tick:
            received += 1
        available = service.random() >= missed_poll
        if available and received > last_shown and tick-last_time >= gate_ms:
            last_time, last_shown = tick, received
            shown.append((tick, tick - (received-1)*1000/rate))
        if last_shown == len(arrivals):
            break
    assert last_shown == len(arrivals)
    gaps = sorted(b[0]-a[0] for a,b in zip(shown,shown[1:]))
    ages = sorted(t[1] for t in shown)
    def p99(seq):
        return seq[ceil(len(seq)*.99)-1]
    skipped = len(arrivals)-len(shown)
    return (len(arrivals),skipped,round(100*skipped/len(arrivals),3),p99(gaps),max(gaps), round(p99(ages),2),round(max(ages),2))

if __name__ == '__main__':
    print("case senderfps sent coalesced pct gap99ms gapMaxMs age99ms ageMaxMs")
    for name,jitter,hold,miss in [('clean',0,0,0),('jitter',2,0,0),('burst',2,120,0),
                                  ('service_only',0,0,.25),('combined',2,0,.25)]:
        for rate in (62,60,40):
            print(name, rate,*trial(rate,jitter,hold,miss))
    import sys
    if '--repeat' in sys.argv:
        print('20 seeds, min/max per case. Sender FPS, coalesced count, max gap (ms).')
        for rate in (62,60,40):
            for name, hold, miss in (('jitter',0,0),('burst',120,0),('combined',0,.25)):
                runs = [trial(rate,2,hold,miss,seed=i) for i in range(20)]
                bounds = lambda col: (min(r[col] for r in runs),max(r[col] for r in runs))
                print(name, rate, bounds(1), bounds(4))
