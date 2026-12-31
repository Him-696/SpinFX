"""Eight WLED receivers, different effects, one controller with four physical runs.

UDP listeners and the PCM source run on this machine. No app installation,
real WLED hardware or external network is needed.
"""
from copy import deepcopy
import json
from pathlib import Path
import tempfile

from eight_loopback import app, capture, count_ddp, engine, np


def main():
    keys = ["mix_ray_crossfire", "mix_keyhole", "line_flipboard", "wavelength",
            "mix_zone_bloom", "wled-132", "energy", "spectrum"]
    assert len(set(keys)) == 8
    cfg = deepcopy(engine.BASE)
    cfg["outputs"] = []
    cfg["audio"]["sendspin"] = False
    for index,key in enumerate(keys):
        o=deepcopy(engine.DEFAULT)
        o.update(id=f"demo{index}",name=f"Demo {index+1}",host=f"127.0.0.{170+index}",
                 enabled=True, pixels=248, brightness=.68, effect=key, react_bands=15)
        o["device"].update(watch_latency=False,hold_ms=500)
        cfg["outputs"].append(o)
    first = cfg["outputs"][0]
    first.update(strips=[
        dict(start=1,end=60,bands=1,effect="studio"),
        dict(start=120,end=61,bands=2,effect="energy"),
        dict(start=129,end=188,bands=4,effect="spectrum"),
        dict(start=189,end=248,bands=8,effect="mix_keyhole")], react_bands=1)
    with tempfile.TemporaryDirectory() as root:
        filename=Path(root)/"studio.json"
        app.write_file(filename,app.validate_config(cfg))
        loaded,_=app.load_project(filename)
        assert loaded==cfg
        packets, status, elapsed = capture(loaded)
        signatures=set()
        for o,stream,row in zip(loaded["outputs"], packets, status, strict=True):
            assert row["id"] == o["id"] and not row["error"] and not row["send_errors"]
            assert row["releases"] == 1 and row["send_state"] == "Released after silence"
            frames = count_ddp(o, stream)
            assert frames == row["sent_frames"]
            images=np.frombuffer(b"".join(data[10:] for data in stream),np.uint8).reshape(frames,-1,3)
            assert images.any()
            signature=images.max(axis=0).tobytes()
            assert signature not in signatures
            signatures.add(signature)
            if o.get("strips"):
                assert not images[:,120:128].any(), "Unexpected light in unassigned gap"
                for r in o["strips"]:
                    lo,hi=sorted((r["start"],r["end"]))
                    assert images[:,lo-1:hi].any(),r
            print(o["name"],o["effect"],frames,"frames")
        assert len(signatures)==8
        print("Eight independent effects, four sub-ranges including reversed bass, persistent routing and a dark gap passed.")


if __name__ == "__main__":
    main()
