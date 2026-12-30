"""Launch the app in a disposable subprocess for synchronous browser tests.

Bind the local server to a free loopback port. Tests can run concurrently or
alongside a normal Studio without opening or changing the user's project.
"""

import asyncio
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))


@contextmanager
def isolated_studio(cfg=None, folder=None):
    """Return (server URL, scratch directory). Reuse folder for restart tests."""
    from engine import BASE

    with TemporaryDirectory() as temp:
        root = Path(folder or temp)
        project = root / "studio.json"
        if not project.exists():
            if cfg is None:
                cfg = deepcopy(BASE)
                cfg["audio"]["sendspin"] = False
            project.write_text(json.dumps(cfg))
        elif cfg is not None:
            raise ValueError("Refusing to overwrite an existing project.")
        ready = Path(temp) / "ready"
        with subprocess.Popen(
            [sys.executable, "-B", __file__, str(root), str(ready)],
            stdin=subprocess.PIPE,
        ) as child:
            try:
                deadline = time.monotonic() + 15
                while not ready.exists():
                    if child.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError("Isolated Studio failed to start")
                    time.sleep(0.025)
                yield ready.read_text(), root
            finally:
                child.stdin.close()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    raise
                if child.returncode:
                    raise RuntimeError(f"Isolated Studio exited with {child.returncode}")


async def serve(root, ready):
    from aiohttp.test_utils import TestServer
    from app import SpinFX, application

    client = SpinFX(root)
    if any(o["host"] or o["enabled"] for o in client.cfg["outputs"]) or any(
        client.cfg["audio"][k] for k in ("sendspin", "microphone", "toothspin", "udp")
    ):
        raise ValueError("Browser fixtures must boot with inputs and outputs off")
    async with TestServer(application(client), host="127.0.0.1") as srv:
        await client.start()
        try:
            tmp = ready.with_suffix(".tmp")
            tmp.write_text(str(srv.make_url("/")))
            tmp.replace(ready)
            await asyncio.to_thread(sys.stdin.read)
        finally:
            # Close websocket previews before aiohttp waits for active requests.
            await client.close()


if __name__ == "__main__":
    asyncio.run(serve(Path(sys.argv[1]), Path(sys.argv[2])))
