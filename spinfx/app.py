"""SpinFX 1.4 • local application and optional Home Assistant ingress."""

import asyncio, json, os, copy, logging, time, base64
from pathlib import Path
from aiohttp import web, ClientSession, ClientTimeout, WSMsgType
import numpy as np
import routing as tune
from engine import (
    Engine,
    Look,
    EFFECTS,
    DEFAULT,
    AUDIO,
    BASE,
    validate,
    require,
    local,
    view,
)
from audio_input import _server_url
from bluetooth_bridge import BluetoothBridge
from receivers import Receivers, TOOTHSPIN_NAME
from dsp import KEYS
import composer, govee, companion, live_show
from discovery import discover_addresses
from retired import RETIRED
import collection
from latency import Latency

VERSION = "1.5.0-beta.5"
ROOT = Path(__file__).parent / "studio"
NAMES = {e["id"]: e["name"] for e in EFFECTS}
PRESET_KEYS = (
    "effect",
    "composition",
    "palette",
    "speed",
    "intensity",
    "gains",
    "signal_gains",
    "react_bands",
    "smoothing",
    "bands",
    "mirror",
    "flip",
    "align",
    "color_intensity",
    "use_grad",
    "release_ms",
    "peaks",
    "additive",
    "lane",
    *tune.EXTRAS,
)
reply = web.json_response
STARTERS = collection.build(PRESET_KEYS)


def validate_config(cfg):
    require(type(cfg) is dict and cfg.keys() == BASE.keys(), "Incomplete project.")
    require(type(cfg["revision"]) is int, "Check project revision.")
    tune.check_fields(cfg["analysis"], tune.ANALYSIS, tune.ANALYSIS_SCHEMA)
    rooms = cfg["outputs"]
    require(type(rooms) is list and 1 <= len(rooms) <= 8, "Use one to eight outputs.")
    for o in rooms:
        validate(o)
    require(len({o["id"] for o in rooms}) == len(rooms), "Duplicate output.")
    hosts = [o["host"] for o in rooms if o["host"]]
    require(len(set(hosts)) == len(hosts), "Use each controller address only once.")
    a = cfg["audio"]
    require(type(a) is dict and a.keys() == AUDIO.keys(), "Incomplete audio settings.")
    for k in ("sendspin", "microphone", "udp", "toothspin", "visualizer"):
        require(type(a[k]) is bool, "Check " + k)
    require(
        type(a["name"]) is str
        and 0 < len(a["name"].strip()) <= 48
        and a["name"].isprintable(),
        "Check player name.",
    )
    require(
        type(a["server_url"]) is str and len(a["server_url"]) <= 255,
        "Check Sendspin address.",
    )
    if a["server_url"]:
        _server_url(a["server_url"])
    require(type(a["udp_peer"]) is str, "Check audio sender.")
    if a["udp"] or a["udp_peer"]:
        try:
            local(a["udp_peer"])
        except ValueError:
            if a["udp"]:
                raise ValueError(
                    "Enter the local IPv4 address of the PCM audio sender."
                ) from None
            # The field is hidden when local PCM is disabled.
            a["udp_peer"] = ""
    for key in ("offset_ms", "toothspin_offset_ms"):
        require(
            type(a[key]) is int and -3000 <= a[key] <= 3000,
            "Offset must be between −3000 and 3000 ms.",
        )
    require(
        not a["toothspin"] or a["name"].strip().casefold() != TOOTHSPIN_NAME.casefold(),
        "Choose a different main player name. SpinFX · ToothSpin is reserved for lights only.",
    )
    require(
        type(cfg["presets"]) is dict and len(cfg["presets"]) <= 60,
        "Save up to 60 presets.",
    )
    for name, p in cfg["presets"].items():
        require(
            0 < len(name) <= 48
            and name.isprintable()
            and name not in ("__proto__", "constructor", "prototype")
            and type(p) is dict
            and set(p) in (set(PRESET_KEYS), set(PRESET_KEYS) | {"brightness"}),
            "Check preset name and controls.",
        )
        validate({**DEFAULT, **p})
    return cfg


def write_file(path, cfg):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w") as f:
        json.dump(cfg, f, allow_nan=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def load_project(path):
    """Leave the original in place until save. Keep a private recovery copy."""
    if not path.is_file():
        return copy.deepcopy(BASE), None
    original = path.read_bytes()
    cfg = tune.migrate(json.loads(original))
    paused = []
    for output in cfg["outputs"]:
        if output.get("effect") in RETIRED:
            paused.append(output["name"])
            output.update(effect=DEFAULT["effect"], enabled=False, details={})
    archived = [
        name for name, look in cfg["presets"].items() if look.get("effect") in RETIRED
    ]
    for name in archived:
        del cfg["presets"][name]
    validate_config(cfg)
    if not paused and not archived:
        return cfg, None
    import hashlib

    # Versioned and content-addressed so a different import never replaces
    # an existing archive. Fail closed if a recovery copy cannot be verified.
    target = path.with_name(
        "studio-before-0.9.5-" + hashlib.sha256(original).hexdigest()[:16] + ".json"
    )
    try:
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd, "wb") as f:
            f.write(original)
            f.flush()
            os.fsync(f.fileno())
    if target.is_symlink() or target.read_bytes() != original:
        raise ValueError("Unable to verify prior SpinFX project.")
    cfg["revision"] += 1
    return cfg, dict(paused=paused, archived=len(archived), copy=target.name)


def preview_strip(rgb, limit):
    """Choose a bright real LED from each contiguous interval, retaining isolated sparks."""
    n = len(rgb)
    if n <= limit:
        return rgb
    edges = np.arange(limit + 1) * n // limit
    # A short interval can be padded by repeating its own last LED.
    # Select whole pixels to avoid inventing white from adjacent RGB lights.
    offsets = np.arange((n + limit - 1) // limit)
    indices = np.minimum(edges[:-1, None] + offsets, edges[1:, None] - 1)
    power = rgb.sum(axis=1, dtype=np.uint16)
    choice = power[indices].argmax(axis=1)
    return rgb[indices[np.arange(limit), choice]]


class SpinFX:
    def __init__(self, root):
        root.mkdir(parents=True, exist_ok=True)
        self.path = root / "studio.json"
        self.cfg, self.migration = load_project(self.path)
        self.engine = Engine()
        self.latency = Latency(self.engine)
        self.audio = self.receiver(self.cfg)
        self.engine.markers = getattr(self.audio, "markers", None)
        self.bluetooth = BluetoothBridge(root, self.audio.from_bluetooth)
        self.lock = asyncio.Lock()
        self.ingress = False
        self.clients = set()
        self.tab_owner = None

    def audio_settings(self, cfg):
        return {**cfg["audio"], "data_dir": str(self.path.parent)}

    def receiver(self, cfg):
        return Receivers(self.engine.analyser.accept, self.audio_settings(cfg))

    async def start(self):
        self.engine.update(self.cfg["outputs"], self.cfg["analysis"])
        self.engine.worker.start()
        self.latency.start()
        await self.audio.start()
        if self.ingress:
            await self.bluetooth.resume(self.cfg["audio"]["server_url"])

    async def close(self):
        await self.latency.close()
        await self.bluetooth.shutdown()
        self.engine.close()
        await self.audio.stop()
        await asyncio.gather(
            *(c.close(code=1001) for c in list(self.clients)), return_exceptions=True
        )

    async def commit(self, data):
        async with self.lock:
            await self.commit_locked(data)

    async def commit_locked(self, data):
        """Serialise Studio drafts and companion read/modify/write operations."""
        validate_config(data)
        if self.cfg["revision"] != data["revision"]:
            raise web.HTTPConflict(
                text="This project changed in another tab. Reload and try again."
            )
        locked = [o for o in self.cfg["outputs"] if o["native"]]
        for o in data["outputs"]:
            for prev in locked:
                if o["id"] == prev["id"] or (o["host"] and o["host"] == prev["host"]):
                    require(not o["enabled"], "Leave WLED native mode before starting output.")
                    require(o["host"] == prev["host"] and o["protocol"] == "wled",
                            "Leave WLED native mode before changing the controller.")
        data["revision"] += 1
        await asyncio.to_thread(write_file, self.path, data)
        old = self.cfg
        self.cfg = data
        self.migration = None
        self.engine.update(data["outputs"], data["analysis"])
        if data["audio"] != old["audio"]:
            await self.audio.reconfigure(self.audio_settings(data))
            if self.ingress:
                await self.bluetooth.change_server(data["audio"]["server_url"])

    async def bluetooth_control(self, r):
        if not self.ingress or r.remote != "172.30.32.2" or not r.app[INGRESS]:
            raise web.HTTPForbidden()
        if r.method == "GET":
            return reply(self.bluetooth.status())
        return reply(await self.bluetooth.command(await r.json()))

    async def save(self, r):
        await self.commit(await r.json())
        return reply(self.cfg)

    async def state(self, r):
        return reply(
            dict(
                config=self.cfg,
                effects=EFFECTS,
                retired=list(RETIRED),
                migration=self.migration,
                version=VERSION,
                studio_ingress=self.ingress and r.remote == "172.30.32.2",
                default=DEFAULT,
                preset_keys=PRESET_KEYS,
                starters=STARTERS,
                tuning=tune.describe(),
                composer=composer.describe(),
            )
        )

    async def info(self, r):
        return reply(
            dict(
                name="SpinFX Controller",
                version=VERSION,
                ready=self.engine.worker.is_alive(),
            ),
            status=200 if self.engine.worker.is_alive() else 503,
        )

    def live_outputs(self):
        now = time.monotonic()
        return [
            dict(room.status(now), latency=self.latency.status(room, now))
            for room in self.engine.rooms.values()
        ]

    async def timing(self, r):
        return reply(dict(outputs=self.live_outputs(), studio_ingress=self.ingress))

    async def outputs(self, r):
        return reply(
            dict(
                paused=False,
                ready=self.engine.worker.is_alive(),
                studio_ingress=self.ingress,
                virtuals={
                    o["id"]: dict(
                        active=o["enabled"],
                        configured=bool(o["host"]),
                        config=dict(name=o["name"]),
                        effect=dict(name=o["composition"].get("name", NAMES[o["effect"]])),
                    )
                    for o in self.cfg["outputs"]
                },
            )
        )

    async def enable(self, r):
        data = copy.deepcopy(self.cfg)
        val = (await r.json())["active"]
        for o in data["outputs"]:
            if o["id"] == r.match_info["id"]:
                o["enabled"] = val
                await self.commit(data)
                return reply(dict(active=val))
        raise web.HTTPNotFound()

    async def audio_sync(self, r):
        """Arm sound data only for a saved, reserved WLED. Never persist it."""
        body = await r.json()
        require(type(body) is dict and set(body) == {"active", "revision"}
                and type(body["active"]) is bool and type(body["revision"]) is int,
                "Check the Audio Sync request.")
        async with self.lock:
            room = self.engine.rooms.get(r.match_info["id"])
            if room is None:
                raise web.HTTPNotFound(text="Unknown output.")
            if body["active"]:
                if body["revision"] != self.cfg["revision"]:
                    raise web.HTTPConflict(text="The project changed. Reload before starting Audio Sync.")
                o = room.o
                require(o["native"] and not o["enabled"] and o["protocol"] == "wled",
                        "Reserve this WLED controller first.")
                room.audio_sync.start(local(o["host"]))
            else:
                room.audio_sync.stop()
            return reply(room.audio_sync.status())

    async def check(self, r):
        ip = local((await r.json())["host"])
        start = time.monotonic()
        try:
            async with ClientSession(timeout=ClientTimeout(total=3)) as client:
                async with client.get(
                    f"http://{ip}/json/info", allow_redirects=False
                ) as resp:
                    require(resp.status == 200, "WLED request failed.")
                    d = await resp.json(content_type=None)
                    return reply(
                        dict(
                            host=ip,
                            pixels=int(d["leds"]["count"]),
                            name=str(d.get("name", "WLED"))[:48],
                            ver=str(d.get("ver", "?")),
                            live=bool(d.get("live", False)),
                            receiver_fps=d["leds"].get("fps"),
                            sender=d.get("lip") if d.get("live") else None,
                            protocol=d.get("lm") if d.get("live") else None,
                            wifi=d.get("wifi", {}).get("signal"),
                            ms=round(1000 * (time.monotonic() - start)),
                        )
                    )
        except Exception as exc:
            raise ValueError(
                "No WLED response. Check the address or enter the LED count manually."
            ) from exc

    async def discover(self, r):
        try:
            return reply(dict(hosts=await discover_addresses()))
        except OSError:
            return reply(dict(hosts=[]))

    async def performance(self,r):
        payload=await r.json()
        async with self.lock:
            room=self.engine.rooms.get(r.match_info['id'])
            require(room is not None, 'Select a saved output.')
            action=payload['action']
            if action=='stop':
                room.show=None
                return reply(dict(active=False))
            require(type(payload.get('revision')) is int, 'Check the project revision.')
            if self.cfg['revision']!=payload.get('revision'):
                raise web.HTTPConflict(text='Settings changed. Reload the page first.')
            require(room.o['enabled'] and not room.o['native'] and room.o['protocol']=='wled',
                    'Start a WLED direct output first, or use Preview.')
            if action=='start':
                show=live_show.create(room.o,payload['show'],self.cfg['presets'],STARTERS,PRESET_KEYS)
                require(room.show is None, 'End the previous show first.')
                room.show=show
            else:
                show=room.show
                require(show is not None, 'Start a show first.')
                if action=='fade':
                    pos=payload['mix']
                    require(show.mode=='manual' and type(pos) is int and 0<=pos<=100, 'Check slider.')
                    show.target=pos/100
                elif action=='next':
                    require(show.mode!='manual','Select a playlist first.')
                    show.requested=True
                else:
                    raise ValueError('Unknown performance action.')
            return reply(dict(active=True,status=show.status()))

    async def monitor(self, r):
        require(len(self.clients) < 8, "Too many active previews.")
        ws = web.WebSocketResponse(heartbeat=25, max_msg_size=32768)
        await ws.prepare(r)
        self.clients.add(ws)
        ctx = {}

        async def send():
            try:
                while not ws.closed:
                    if ctx:
                        await ws.send_json(self.frame(ctx))
                    hz = self.cfg["analysis"]["monitor_fps"]
                    await asyncio.sleep(1 / (min(hz, 8) if ctx.get("compact") else hz))
            except (ConnectionError, asyncio.CancelledError):
                pass
            except Exception:
                logging.exception("Preview interrupted")
                await ws.close(code=1011)

        task = asyncio.create_task(send())
        try:
            async for msg in ws:
                if msg.type != WSMsgType.TEXT:
                    break
                d = json.loads(msg.data)
                if "bins" in d:
                    if self.tab_owner is not None and self.tab_owner != ws:
                        await ws.send_json(dict(error="Another tab is sharing audio."))
                        continue
                    if d["bins"] is None:
                        self.tab_owner = None
                        self.engine.tab = None
                        continue
                    x = np.asarray(d["bins"], dtype=float)
                    require(x.shape == (16,) and np.isfinite(x).all(), "Invalid bands")
                    self.tab_owner = ws
                    self.engine.tab = (time.monotonic(), np.clip(x, 0, 1))
                    continue
                if "fade" in d or "next" in d:
                    show=ctx.get('show')
                    if show and d.get("preview_id")==ctx.get("preview_id"):
                        if "fade" in d and type(d["fade"])==int and 0<=d["fade"]<=100:
                            show.target=d["fade"]/100
                        if d.get("next") is True and show.mode!="manual":
                            show.requested=True
                    continue
                # Drafts only reach this socket. There is no physical output on this path.
                opt = {**d["output"], "enabled": False, "host": ""}
                look = Look(opt)
                preview_show = None
                if d.get("show"):
                    try:
                        preview_show = live_show.create(
                            opt, d["show"], self.cfg["presets"], STARTERS, PRESET_KEYS)
                    except (ValueError, KeyError, TypeError):
                        # A preset can disappear in another tab. Keep tab audio running.
                        await ws.send_json(dict(preview_issue="Check the looks in your set. A preset may have changed.",
                                                preview_id=int(d.get("preview_id", 0))))
                ctx.update(
                    look=look, show=preview_show,
                    compact=d.get("compact") is True,
                    preview_id=int(d.get("preview_id", 0)),
                    last=time.monotonic() - 0.04,
                    onset=-1e10,
                )
        except (ValueError, KeyError, TypeError):
            await ws.close(code=1007)
        finally:
            if self.tab_owner == ws:
                self.tab_owner = None
                self.engine.tab = None
            self.clients.discard(ws)
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        return ws

    def frame(self, ctx):
        t = time.monotonic()
        dt = min(0.22, t - ctx["last"])
        ctx["last"] = t
        look = ctx["look"]
        audio = self.engine.data
        compact = ctx.get("compact", False)
        if compact:
            a = audio
        else:
            last = (
                self.engine.tabonset
                if t - self.engine.tabstamp < 0.22
                else self.engine.analyser.last_onset
            )
            a = dict(audio, onset=last > ctx["onset"] and t - last < 0.14)
            ctx["onset"] = last
        look.master = self.cfg["analysis"]["master"] * 0.01
        limit = self.cfg["analysis"]["monitor_pixels"]
        original = self.engine.rooms.get(look.o["id"])
        # While Live monitors the real sender there is no visible second deck.
        # Skip its renderer, but leave ordinary Studio draft previews independent.
        monitoring = ctx.get("show") and original and original.show is not None
        # A separate preview Look is owned by this websocket, never a live output.
        # For split outputs match the first strip, as with the Studio meters.
        layer_levels, preview_palette = {}, None
        if compact or monitoring:
            look.mixed = audio
            rgb = np.empty((0, 3), dtype=np.uint8)
        else:
            show=ctx.get('show')
            if show:
                rgb=view(show.render(a,dt,look.o,look.master,preview=True))
                look.mixed=show.mixed
            else:
                preview = look.parts[0][2] if look.parts else look
                preview.accents.preview_levels = layer_levels
                rgb = view(look.render(a, dt, preview=True))
                if preview.motion.reactive is not None:
                    preview_palette = np.rint(preview.params["palette"] * 255).astype(np.uint8).tolist()
        ambient = None
        if not compact and look.o.get("protocol") == "govee":
            ambient = list(map(int, govee.representative(rgb)))
        if look.o["rows"] == 1:
            rgb = preview_strip(rgb, limit)
        wire = original.previous if original else None
        tx = None
        if wire is not None and original.last is not None and t - original.last < 0.35:
            sent = view(wire)
            if original.o["rows"] == 1:
                sent = preview_strip(sent, 240)
            tx = base64.b64encode(sent.tobytes()).decode()
        if original and original.o.get("protocol") == "govee":
            color = original.status(t).get("last_rgb")
            tx = base64.b64encode(bytes(color)).decode() if color is not None else None
        status = self.audio.status()
        if t - self.engine.tabstamp < 0.22:
            if 'timing' in status:
                status['timing'] = dict(status['timing'], mode="Tab audio · local only", available=[])
            status.update(
                source="tab", title="", artist="", playing=True, codec="Bands"
            )
        return dict(
            compact=compact,
            layer_levels=layer_levels, preview_palette=preview_palette,
            performance=ctx['show'].status() if ctx.get('show') else None,
            ambient=ambient,
            preview_id=ctx.get("preview_id", 0),
            pixels=base64.b64encode(rgb.tobytes()).decode(),
            tx=tx,
            tx_rows=original.o["rows"] if original else 1,
            rows=look.o["rows"],
            bands=[round(float(look.mixed[k]), 3) for k in KEYS],
            tuned=[round(float(look.mixed[k]), 3) for k in KEYS],
            spectrum=np.round(look.mixed["spectrum"], 3).tolist(),
            pitch=round(float(look.mixed.get("pitch", 0)), 1),
            music=audio.get("music"),
            input=[round(audio[k], 3) for k in KEYS],
            audio=status,
            outputs=self.live_outputs(),
            revision=self.cfg["revision"],
        )


INGRESS = web.AppKey("ingress", bool)


def application(studio, ingress=False):
    @web.middleware
    async def guard(request, handler):
        if ingress:
            if request.remote != "172.30.32.2":
                raise web.HTTPForbidden()
        else:
            if request.host.split(":")[0] not in ("localhost", "127.0.0.1"):
                raise web.HTTPForbidden()
            if (
                request.headers.get("Origin")
                and request.headers["Origin"] != "http://" + request.host
            ):
                raise web.HTTPForbidden()
        if request.headers.get("Sec-Fetch-Site") == "cross-site":
            raise web.HTTPForbidden()
        if (
            request.method in ("PUT", "POST")
            and request.content_type != "application/json"
        ):
            raise web.HTTPUnsupportedMediaType()
        try:
            resp = await handler(request)
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            return web.Response(
                text=(
                    str(error)[:200]
                    if isinstance(error, ValueError)
                    else "Invalid input"
                ),
                status=400,
            )
        if not resp.prepared:
            resp.headers["Cache-Control"] = "no-store"
            resp.headers["X-Content-Type-Options"] = "nosniff"
            resp.headers["Referrer-Policy"] = "no-referrer"
        return resp

    app = web.Application(middlewares=[guard], client_max_size=1024 * 1024)
    app[INGRESS] = ingress

    async def asset(r):
        target = r.match_info.get("asset", "index.html")
        if target not in (
            "index.html",
            "live.js", "live.css", "sound-mix.css", "advanced-nav.css", "layers.css", "polish.css", "workspace.js", "pixelmap.js", "pixelmap.css", "cli.js",
            "studio.css",
            "studio.js", "range.js",
            "plex-regular.woff2", "plex-bold.woff2", "barlow-bold.woff2",
            "console.css",
            "inspector.js", "inspector.css",
            "connections.js", "connections.css", "feedback.js", "feedback.css", "strips.js", "strips.css",
            "performance.js", "performance.css",
            "logo.svg",
            "gallery.js",
            "fieldguide.js",
            "palettes.js",
            "studio-one.css",
            "creator.js", "creator.css", "mixer.js", "mixer.css", "studio-next.css",
            "advanced.css",
            "design.css",
        ):
            raise web.HTTPNotFound()
        return web.FileResponse(ROOT / target)

    async def controller_report(request):
        from wled_inspect import inspect_controller
        return await inspect_controller(request)

    app.add_routes(
        [
            *companion.routes(studio, VERSION),
            web.get("/", asset),
            web.get("/{asset}", asset),
            web.get("/api/state", studio.state),
            web.post("/api/save", studio.save),
            web.post("/api/performance/{id}",studio.performance),
            web.get("/api/bluetooth", studio.bluetooth_control),
            web.post("/api/bluetooth", studio.bluetooth_control),
            web.get("/api/info", studio.info),
            web.get("/api/monitor", studio.monitor),
            web.get("/api/outputs", studio.outputs),
            web.put("/api/outputs/{id}", studio.enable),
            web.put("/api/outputs/{id}/audio-sync", studio.audio_sync),
            web.get("/api/timing", studio.timing),
            web.post("/api/check", studio.check),
            web.post("/api/wled-inspect", controller_report),
            web.post("/api/discover", studio.discover),
        ]
    )
    return app


async def main():
    import signal

    token = os.environ.pop("SUPERVISOR_TOKEN", None)
    root = Path(os.environ.get("SPINFX_DATA", str(Path.home() / ".spinfx")))
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    port = 0
    if token:
        for attempt in range(3):
            try:
                async with ClientSession(timeout=ClientTimeout(total=6)) as client:
                    async with client.get(
                        "http://supervisor/addons/self/info",
                        headers={"Authorization": "Bearer " + token},
                        allow_redirects=False,
                    ) as res:
                        port = (await res.json())["data"]["ingress_port"]
                        require(
                            type(port) is int and 1024 <= port <= 65535,
                            "Invalid ingress port.",
                        )
                break
            except Exception:
                if attempt == 2:
                    raise
                await asyncio.sleep(2)
    if (
        hasattr(os, "geteuid")
        and os.geteuid() == 0
        and os.environ.get("SPINFX_CONTAINER")
    ):
        import pwd

        owner = pwd.getpwnam("spinfx")
        # Keep existing private data readable across a base image UID change.
        import stat

        previous = root.stat().st_uid
        if previous != owner.pw_uid:
            for child in root.rglob("*"):
                info = child.lstat()
                if info.st_uid == previous and (
                    stat.S_ISDIR(info.st_mode)
                    or (stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
                ):
                    os.chown(child, owner.pw_uid, owner.pw_gid, follow_symlinks=False)
        os.chown(root, owner.pw_uid, owner.pw_gid)
        os.setgroups([])
        os.setgid(owner.pw_gid)
        os.setuid(owner.pw_uid)
        os.environ["HOME"] = str(root)
    studio = SpinFX(root)
    event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, event.set)
        except NotImplementedError:
            pass
    runners = []
    try:
        for ip, p, protected in [("127.0.0.1", 8876, False), ("0.0.0.0", port, True)]:
            if p:
                runner = web.AppRunner(application(studio, protected), access_log=None)
                await runner.setup()
                runners.append(runner)
                await web.TCPSite(runner, ip, p).start()
        studio.ingress = bool(port)
        await studio.start()
        print("SpinFX", VERSION, "ready • http://127.0.0.1:8876/", flush=True)
        await event.wait()
    finally:
        if studio.engine.worker.ident:
            await studio.close()
        for runner in runners:
            await runner.cleanup()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
