"""Record wall, CPU and scheduler gaps without changing delivery or assertion thresholds.

Usage: python tests/profile_delivery.py [release root]
Uses the same loopback-only direct Bluetooth capture test for each engine.
"""
from pathlib import Path
from time import monotonic, thread_time
import json
import sys
import tempfile
import asyncio
import threading
import gc

BASE = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'spinfx'))
import app, dsp, engine, direct_studio, closed_studio
import numpy as np


def main():
    elapsed={k:[] for k in ("fft_and_levels","render","tick","ingest")}
    orig=[]
    def instrument(cls, attr, name):
        previous=getattr(cls,attr)
        orig.append((cls,attr,previous))
        def wrapped(*a,**kw):
            start=monotonic()
            cpu=thread_time()
            try:
                return previous(*a,**kw)
            finally:
                elapsed[name].append((start,monotonic(),thread_time()-cpu,threading.get_ident()))
        setattr(cls,attr,wrapped)

    instrument(dsp.Analyser,'read','fft_and_levels')
    instrument(dsp.Analyser,'accept','ingest')
    instrument(engine.Output,'tick','tick')
    instrument(engine.Look,'render','render')
    times=[]
    sendtimes=[]
    probe=[]
    cycles=[]
    def collect(phase,info):
        if phase=='start':collect.start=monotonic()
        elif hasattr(collect,'start'):cycles.append((collect.start,monotonic()))
    rx=closed_studio.Sink.datagram_received
    tx=engine.SendHealth.sent
    def arrival(self,data,addr):
        times.append(monotonic())
        return rx(self,data,addr)
    def sent(self,*args):
        sendtimes.append(monotonic())
        return tx(self,*args)
    closed_studio.Sink.datagram_received=arrival
    engine.SendHealth.sent=sent
    done=threading.Event()
    def clock():
        while not done.wait(.005):
            probe.append(monotonic())
    th=threading.Thread(target=clock,daemon=True)
    gc.callbacks.append(collect)
    th.start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            asyncio.run(direct_studio.run(Path(tmp)))
    finally:
        done.set()
        th.join()
        gc.callbacks.remove(collect)
        closed_studio.Sink.datagram_received=rx
        engine.SendHealth.sent=tx
        for obj,k,impl in orig:setattr(obj,k,impl)
        print("Engine",app.VERSION)
        if len(sendtimes)>3 and len(times)>3:
            i=int(np.argmax(np.diff(sendtimes)))
            s,e=sendtimes[i:i+2]
            def ms(x):return round(1000*x,3)
            def stats(seq):return [ms(x) for x in np.percentile(np.diff(seq),[50,95,99,100])]
            def overlap(entries):
                return max((min(b,e)-max(a,s) for a,b in entries if a<e and b>s), default=0.)
            local={}
            for name,entries in elapsed.items():
                relevant=[x for x in entries if x[0]<e and x[1]>s]
                local[name]=[len(relevant),ms(sum(b-a for a,b,c,t in relevant)),ms(sum(c for a,b,c,t in relevant))]
            print(json.dumps(dict(frames=len(times),send_ms=stats(sendtimes),receive_ms=stats(times),
                  probe_ms=stats(probe),at_s=round(e-sendtimes[0],2),timing_at_max_send_ms=local,
                  longest_clock_slip_during_gap_ms=ms(overlap(zip(probe,probe[1:]))),
                  longest_gc_during_gap_ms=ms(overlap(cycles)))),flush=True)


if __name__=="__main__":
    main()
