"""Run SpinFX's simulations sequentially in a disposable checkout.

Usage: python tests/verify_release.py --previous PATH_TO_PREVIOUS_RELEASE
Set SPINFX_CHROME to a Chromium binary. Keep all real light output stopped.
Choose --output to preserve the raw test logs outside the source tree.
"""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    previous = args.previous.resolve()
    if not (previous / "spinfx/app.py").is_file():
        parser.error("Point --previous at the extracted 1.3.0 release root")
    folder = args.output or Path(tempfile.mkdtemp(prefix="spinfx-checks-"))
    folder = folder.resolve()
    folder.mkdir(exist_ok=True, parents=True)
    if any(folder.iterdir()):
        parser.error("Choose an empty output directory")
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1",
               PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1")
    failed = []
    print("Writing results to", folder)

    def run(name, *parameters, timeout=1800):
        print(name, flush=True)
        start = time.monotonic()
        out = folder / (name + ".log")
        with out.open("wb") as log, (folder / (name+".stderr")).open("wb") as err:
            try:
                status = subprocess.run([sys.executable, *parameters], timeout=timeout,
                                        cwd=ROOT, env=env, stdout=log, stderr=err).returncode
            except subprocess.TimeoutExpired:
                status = 124
        if status:
            failed.append(name)
        with (folder / "results.jsonl").open("a",encoding="utf8") as index:
            print(json.dumps(dict(name=name, status=status,
                                  seconds=round(time.monotonic()-start, 2))), file=index)
        return out

    run("units","-m","unittest","discover","-s","tests","-v")
    for file in sorted([*ROOT.glob("tests/*_ui.py"),ROOT/"tests/browser_smoke.py"]):
        run(file.stem, file)
    sparse = run("sparse","tests/audio_review.py")
    dense = run("dense","tests/audio_review.py","--dense")
    run("starters","tests/audio_review.py","--starters")
    run("catalogue","tests/check_catalogue.py",sparse,dense)
    run("compatibility","tests/check_existing.py",previous)
    for name in ("control_sweep","band_review","role_review","space_review",
                 "ensemble_timing","timing_scheduler","cadence_review","strip_cpu",
                 "eight_loopback","multi_output","soak","direct_studio",
                 "closed_studio","trace_studio","timing_loopback"):
        run(name,"tests/"+name+".py")
    for n in (1,2):
        run(f"energy{n}","tests/track_gap.py")
        run(f"keyhole{n}","tests/receiver_check.py")
    run("no-markers","tests/receiver_check.py","--audio-only","--no-timing")
    run("separate","tests/separate_playback.py")
    run("short-hold","tests/track_gap.py","--short")
    if failed:
        raise SystemExit("Failed checks: " + ", ".join(failed))
    print("Automated simulations passed. Review frame gaps and the physical lights separately.")


if __name__=="__main__":
    main()
