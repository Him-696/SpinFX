"""SpinFX renderer, white channel transforms and paced WLED DDP output."""

import errno, math, time, ipaddress, socket, struct, threading, re
from send_health import SendHealth
from native_sync import Sender as AudioSync
import numpy as np
import sound, finish, accents, routing as tune, composer
import fx_original, fx_wled, fx_studio, fx_linear, fx_panel, fx_ensemble, styling
from dsp import Analyser, mix
from music_signals import Rhythm, modulate

MODS = (fx_original, fx_studio, fx_wled, fx_linear, fx_panel, fx_ensemble)
EFFECTS = [e for m in MODS for e in m.EFFECTS]
DRAW = {e["id"]: m.render for m in MODS for e in m.EFFECTS}
STRIP_EFFECTS = frozenset(e["id"] for e in EFFECTS if e["layout"] == "strip")
assert len(DRAW) == len(EFFECTS)
COLOURS = ["#6352ff", "#bf60ff", "#ff719c", "#ffa070", "#ffeca9"]
DEFAULT = dict(
    id="main",
    name="Main lights",
    host="",
    protocol="wled",
    native=False,
    pixels=240,
    rows=1,
    mode="rgb",
    fps=60,
    effect="spectrum",
    composition={},
    enabled=False,
    brightness=0.35,
    speed=0.54,
    intensity=0.65,
    palette=COLOURS,
    react_bands=15,
    signal_gains=[1.0] * 5,
    gains=[1.0, 1.0, 1.0, 1.0],
    smoothing=18,
    bands=8,
    flip=False,
    serpentine=False,
    mirror=False,
    align="left",
    color_intensity=True,
    use_grad=False,
    release_ms=180,
    peaks=True,
    additive=True,
    lane="all",
    device=tune.DEVICE,
    **tune.EXTRAS,
)
AUDIO = dict(
    name="SpinFX",
    server_url="",
    sendspin=True,
    visualizer=False,
    toothspin=False,
    toothspin_offset_ms=0,
    udp=False,
    udp_peer="",
    microphone=False,
    offset_ms=0,
)
BASE = dict(
    outputs=[DEFAULT], audio=AUDIO, analysis=tune.ANALYSIS, presets={}, revision=0
)
PROFILES = ("rgb", "white", "w", "rgbw", "warm", "neutral", "cool")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def local(addr):
    try:
        ip = ipaddress.IPv4Address(addr)
    except Exception:
        raise ValueError("Use the local IPv4 address of your controller.") from None
    require(
        any(
            ip in ipaddress.ip_network(cidr)
            for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")
        )
        and int(ip) % 256 != 255,
        "Enter a private IPv4 address for one device.",
    )
    return str(ip)


def validate(o):
    require(
        type(o) is dict and o.keys() - {"strips"} == DEFAULT.keys(),
        "Incomplete output settings.",
    )
    require(
        type(o["protocol"]) is str and o["protocol"] in ("wled", "govee"),
        "Choose WLED or Govee LAN.",
    )
    require(type(o["native"]) is bool, "Check native mode.")
    require(
        not o["native"] or (o["protocol"] == "wled" and o["enabled"] is False),
        "Leave WLED native mode in Outputs before starting SpinFX or changing protocol.",
    )
    require(
        type(o["name"]) is str
        and 0 < len(o["name"].strip()) <= 48
        and o["name"].isprintable(),
        "Check output name.",
    )
    require(
        type(o["id"]) is str and re.fullmatch("[A-Za-z0-9_-]{1,48}", o["id"]),
        "Check output ID.",
    )
    for key, lo, hi in [
        ("pixels", 1, 4096),
        ("rows", 1, 256),
        ("fps", 15, 100),
        ("react_bands", 1, sound.ALL_SOURCES),
        ("bands", 1, 16),
        ("smoothing", 0, 250),
        ("release_ms", 30, 1200),
    ]:
        require(type(o[key]) is int and lo <= o[key] <= hi, f"Check {key} ({lo}–{hi}).")
    require(o["pixels"] % o["rows"] == 0, "Rows must divide the pixel count exactly.")
    require(
        type(o["effect"]) is str and o["effect"] in DRAW and o["mode"] in PROFILES,
        "Unknown effect or colour profile.",
    )
    require(
        o["align"] in ("left", "right", "center", "invert")
        and o["lane"] in ("all", "kick", "bass", "mid", "high"),
        "Check band settings.",
    )
    for k in (
        "enabled",
        "mirror",
        "flip",
        "serpentine",
        "color_intensity",
        "use_grad",
        "peaks",
        "additive",
    ):
        require(type(o[k]) is bool, "Check " + k)
    for k in ("brightness", "speed", "intensity"):
        require(type(o[k]) in (int, float) and 0 <= o[k] <= 1, "Check " + k)
    require(
        type(o["gains"]) is list
        and len(o["gains"]) == 4
        and all(type(g) in (int, float) and 0 <= g <= 3 for g in o["gains"]),
        "Check the four frequency gains.",
    )
    require(
        type(o["signal_gains"]) is list
        and len(o["signal_gains"]) == 5
        and all(type(g) in (int, float) and 0 <= g <= 3 for g in o["signal_gains"]),
        "Check the five music signal gains.",
    )
    require(
        type(o["palette"]) is list
        and len(o["palette"]) == 5
        and all(re.fullmatch("#[a-fA-F0-9]{6}", v) for v in o["palette"]),
        "Choose five colours.",
    )
    if o["host"] or o["enabled"]:
        require(
            type(o["host"]) is str and local(o["host"]) == o["host"],
            "Check IPv4 address.",
        )
    else:
        require(o["host"] == "", "Check host.")
    composer.validate(o["composition"])
    tune.validate(o)
    if "strips" in o:
        _validate_strips(o)
    return o


def _validate_strips(o):
    parts = o["strips"]
    require(type(parts) is list, "Check the strip list.")
    if not parts:
        return
    require(2 <= len(parts) <= 8, "Use two to eight strips or turn off the split.")
    require(
        o["protocol"] == "wled" and not o["native"] and o["rows"] == 1,
        "Split strips require a single row in WLED streaming mode.",
    )
    require(not o["device"]["segments"].strip(), "Clear the existing strip ranges first.")
    used = []
    for i, part in enumerate(parts):
        require(
            type(part) is dict and part.keys() == {"start", "end", "effect", "bands"},
            "Each strip needs two endpoints, an effect and a band selection.",
        )
        require(
            all(type(part[k]) is int and 1 <= part[k] <= o["pixels"] for k in ("start", "end")),
            f"Check both endpoints for strip {i+1}.",
        )
        lo, hi = sorted((part["start"], part["end"]))
        require(
            all(hi < left or lo > right for left, right in used),
            f"Strip {i+1} overlaps another strip.",
        )
        used.append((lo, hi))
        require(
            type(part["bands"]) is int and 1 <= part["bands"] <= sound.ALL_SOURCES,
            f"Select at least one sound source for strip {i+1}.",
        )
        key = part["effect"]
        if i == 0:
            require(key == "studio", "The first strip follows Studio.")
        else:
            require(type(key) is str and key in STRIP_EFFECTS,
                    f"Choose an LED strip effect for strip {i+1}.")


def _strip_fade_ok(old, new):
    """Never replay a split frame across a remap, mute or lower brightness."""
    before, after = old.get("strips", ()), new.get("strips", ())
    if not before and not after:
        return True
    return (
        len(before) == len(after)
        and new["brightness"] >= old["brightness"]
        and new["gains"] == old["gains"]
        and new["signal_gains"] == old["signal_gains"]
        and all(
            a[k] == b[k]
            for a, b in zip(before, after)
            for k in ("start", "end", "bands")
        )
    )


def colour(o):
    return (
        np.array([list(bytes.fromhex(v[1:])) for v in o["palette"]], dtype=float) / 255
    )


def display(rgb, mode):
    if mode == "rgb":
        return rgb
    if mode == "rgbw":
        # All frames have exactly three colour lanes. Reduce them directly
        # into W, avoiding a second allocation and concatenation per range.
        out = np.empty((len(rgb), 4), dtype=rgb.dtype)
        white = out[:, 3]
        np.minimum(rgb[:, 0], rgb[:, 1], out=white)
        np.minimum(white, rgb[:, 2], out=white)
        np.subtract(rgb, white[:, None], out=out[:, :3])
        return out
    # Preserve a bright part of every saturated colour in white-only mode.
    # Neutral RGB leaves WLED's white extraction to the controller. W uses explicit RGBW.
    y = (0.75 * rgb.max(axis=1) + 0.25 * rgb.mean(axis=1))[:, None]
    if mode == "w":
        return y * np.array([0, 0, 0, 1.0])
    balance = {
        "white": [1, 1, 1],
        "warm": [1, 0.22, 0.02],
        "neutral": [0.08, 1, 0.08],
        "cool": [0.03, 0.24, 1],
    }
    return y * np.array(balance[mode])


def view(frame):
    if frame.shape[1] == 3:
        return frame
    return np.minimum(frame[:, :3].astype(int) + frame[:, 3:4], 255).astype(np.uint8)


class Look:
    def __init__(self, o):
        self.o = validate(o)
        self.master = 1.0
        self.elapsed = 0.0
        self.parts = []
        if o.get("strips"):
            # Each range has its own motion, detector, delay, trails and RNG.
            # Plan slices once. All ranges share one device and one DDP clock.
            base = dict(o)
            del base["strips"]
            for part in o["strips"]:
                start, end = part["start"], part["end"]
                lo, hi = sorted((start, end))
                local = dict(base, pixels=hi - lo + 1, react_bands=part["bands"])
                if part["effect"] != "studio":
                    local.update(effect=part["effect"], composition={}, details={})
                self.parts.append((slice(lo - 1, hi), start > end, Look(local)))
            return
        self.params = {**o, "palette": colour(o)}
        self.state = {}
        self.mirror_index = None
        if o["mirror"]:
            width = o["pixels"] // o["rows"]
            index = np.arange(width)
            self.mirror_index = np.minimum(index, index[::-1]) * 2
        self.sound = sound.Response(o["sound"], o["react_bands"], o["gains"], o["signal_gains"])
        # Creator layers own their mix. Four-motion effects instead honour
        # the local strip's mask. Both share one detector per distinct input.
        mask = (composer.input_mask(o["composition"]) if o["composition"]
                else fx_ensemble.input_mask(o))
        self.layer_inputs = {
            i: self.sound if o["react_bands"] == 1 << i else
            sound.Response(o["sound"], 1 << i, o["gains"], o["signal_gains"])
            for i in range(9) if mask & (1 << i)
        }
        self.filtered = (self.sound.focused or self.sound.eq is not None
                         or any(g != 1 for g in o["gains"]))
        self.fx = finish.Finish(o["finish"])
        self.style = styling.Style(o["style"])
        self.accents = accents.Accents(o)
        self.motion = tune.Motion(o, self.params["palette"])
        self.mapping = tune.indices(o)
        self.turns = int(o["device"]["rotate"]) // 90 if o["rows"] > 1 else 0

    def controls(self, o):
        """Apply live control changes without resetting any animation."""
        self.o = o
        controls = dict(brightness=o["brightness"], fps=o["fps"], device=o["device"])
        if self.parts:
            for _, _, look in self.parts:
                look.controls(dict(look.o, **controls))
        else:
            self.params.update(controls)

    def skip(self, seconds):
        if self.parts:
            for _, _, look in self.parts:
                look.skip(seconds)
        else:
            self.sound.skip(seconds)
            for response in self.layer_inputs.values():
                if response is not self.sound:
                    response.skip(seconds)
            self.accents.skip(seconds)

    def render(self, a, dt, preview=False):
        o = self.o
        if self.parts:
            image = None
            for section, reverse, look in self.parts:
                look.master = self.master
                pixels = look.render(a, dt, preview)
                if image is None:
                    # Keep the Studio meters local to the first strip. Never
                    # reuse the previous frame as the background for gaps.
                    self.mixed, self.elapsed = look.mixed, look.elapsed
                    image = np.zeros((o["pixels"], pixels.shape[1]), dtype=np.uint8)
                image[section] = pixels[::-1] if reverse else pixels
            return image
        n, r, key = o["pixels"], o["rows"], o["effect"]
        tuned = self.sound.apply(a, dt)
        # With a custom selection the gains have already been applied to
        # the active bins, before level and accents are reconstructed.
        mixed = tuned if self.sound.focused else mix(tuned, o["gains"])
        m = self.mixed = modulate(mixed, self.filtered)
        rt, multiplier, shift = self.motion.apply(m, dt, self.params)
        render_rows = n // r if self.turns % 2 else r
        if self.layer_inputs:
            inputs = [0.0] * 9
            for i, response in self.layer_inputs.items():
                sample = tuned if response is self.sound else response.apply(a, dt)
                inputs[i] = sample["level"]
            self.params["layer_inputs"] = tuple(inputs)
        if o["composition"]:
            self.params["composer_dt"] = dt
            cues = tuned.get("markers")
            if "local_cues" in tuned:
                cues = dict(cues or {}, local=tuned["local_cues"])
            self.params["markers"] = cues
            frame = composer.render(n, render_rows, self.elapsed, rt, m, self.params, self.state)
        else:
            frame = DRAW[key](
                key, n, render_rows, self.elapsed, rt, m, self.params, self.state
            )
        self.elapsed += rt
        frame = self.fx.apply(frame, m, dt, render_rows)
        frame = self.style.apply(frame, m, dt, render_rows)
        frame = self.accents.apply(frame, m, dt, render_rows, self.params["palette"])
        if self.turns:
            frame = np.rot90(frame.reshape(render_rows, -1, 3), -self.turns).reshape(
                n, 3
            )
        if frame.shape != (n, 3) or not np.isfinite(frame).all():
            raise ValueError("Invalid renderer result")
        z = frame.reshape(r, -1, 3)
        if o["device"]["vertical"]:
            z = z[::-1]
        if shift:
            z = np.roll(z, round(shift * z.shape[1]), axis=1)
        if self.mirror_index is not None:
            z = z[:, self.mirror_index]
        if o["flip"]:
            z = z[:, ::-1]
        if o["serpentine"] and not preview and r > 1:
            z = z.copy()
            z[1::2] = z[1::2, ::-1]
        frame = display(np.clip(z.reshape(n, 3), 0, 1), o["mode"])
        if self.mapping is not None:
            dest, source = self.mapping
            mapped = np.zeros_like(frame)
            mapped[dest] = frame[source]
            frame = mapped
        gain = (
            min(o["device"]["limit"] * 0.01, max(0.0, o["brightness"] * multiplier))
            * self.master
        )
        return (frame * (255 * gain) + 0.5).astype(np.uint8)


def packets(frame, sequence):
    payload = frame.tobytes()
    mode = 0x1B if frame.shape[1] == 4 else 0x0B
    for offset in range(0, len(payload), 1440):
        part = payload[offset : offset + 1440]
        last = offset + len(part) == len(payload)
        yield (
            struct.pack(
                "!BBBBIH", 0x40 | int(last), sequence, mode, 1, offset, len(part)
            )
            + part
        )
        sequence = sequence % 15 + 1


class Output:
    MAX_ATTACK_AGE = 0.08

    def __init__(self, o):
        self.show = None
        self._rendered_show = None
        self.look = Look(o)
        self.audio_sync = AudioSync()
        self.o = o
        self.reset()

    def reset(self):
        self.fading = None
        self.seq = 1
        self.ddp_backoff = 0.0
        self.previous = None
        self.next = self.ideal = self.draw_floor = 0.0
        self.last = None
        self.pending = None
        self.govee = None
        if self.o["protocol"] == "govee":
            from govee import Sender

            self.govee = Sender()
        self.health = SendHealth(event_driven=self.govee is not None)
        self.err = ""

    def release_after_ms(self):
        """Keep the stream open until delayed frames on both decks can play."""
        o, show = self.o, self.show
        delay = o["sound"]["delay_ms"]
        if show is not None:
            delay = max(delay, show.a.o["sound"]["delay_ms"])
            if show.b is not None:
                delay = max(delay, show.b.o["sound"]["delay_ms"])
        return o["device"]["hold_ms"] + delay

    def _switch_show(self, show):
        # Only the rendering thread owns live effects. A control request may
        # replace one show directly with another between two output ticks.
        if self._rendered_show is not None:
            # Studio wasn't advancing while the decks owned its range. Drop
            # the old delay queue, accents and pixels before it renders again.
            if self.look.parts:
                section, reverse, studio = self.look.parts[0]
                self.look.parts[0] = (section, reverse, Look(studio.o))
            else:
                fresh = Look(self.o)
                fresh.master = self.look.master
                self.look = fresh
        self.fading = None
        self.pending = None
        self._rendered_show = show

    def tick(self, sock, a, now, held):
        o = self.o
        if o["native"]:
            self.audio_sync.tick(sock, a, now)
            return
        if not o["enabled"]:
            return
        show = self.show
        if show is not self._rendered_show:
            self._switch_show(show)
        if held:
            self.pending = None
            if o.get("strips"):
                self.fading = self.previous = None
            self.health.release(now)
            return
        # A queued onset is useful between two output ticks, never as a
        # second beat after the host has paused. Keep a fresh onset at wake.
        if a["onset"]:
            # Analysis and earlier outputs can take time. The beat's age
            # starts at capture, even for the last controller in a group.
            self.pending = min(now, a.get("attack_at", now))
        if now < self.next:
            return
        # A control-only edit keeps the running animation, sequence and clock.
        # Swap the immutable options at a frame boundary on the render thread.
        if self.look.o is not o:
            if self.look.o["brightness"] != o["brightness"]:
                self.fading = None
            self.look.controls(o)
        a = dict(
            a,
            onset=self.pending is not None and now - self.pending <= self.MAX_ATTACK_AGE,
            attack_expired=now - a.get("attack_at", now) > self.MAX_ATTACK_AGE,
        )
        self.pending = None
        gap = now - self.last if self.last is not None else None
        interval = 1 / (min(30, o["fps"]) if show and show.throttle else o["fps"])
        # Keep a phase clock separate from the guard on actual dispatch.
        # Never accumulate work when the host misses more than one frame.
        self.next = (self.ideal or now) + interval
        if self.next <= now:
            self.next = now + interval
            self.draw_floor = 0.0
        # Two independent 60 Hz clocks can straddle each other. Gently move
        # the *next* deadline toward the interior of the PCM block, away from
        # a delivery boundary. Never wait for PCM, queue a frame, or change
        # the speaker timeline. Ignore stale, irregular or unrelated sources.
        stamp = a.get("hop_time")
        if stamp is not None and o["fps"] == 60 and 0 <= now - stamp < 1.5 * interval:
            age = (self.next - stamp) % interval
            correction = (0.006 - age + interval / 2) % interval - interval / 2
            self.next += max(-0.00032, min(0.00032, correction * 0.075))
        self.ideal = self.next
        dt = min(0.08, gap) if gap is not None else interval
        if gap is not None and (gap >= 1 or (self.health.released and gap > 0.25)):
            # Reinitialise after a real stop or a long suspension, not a
            # brief scheduling stall in the middle of a continuous effect.
            fresh = Look(o)
            fresh.master = self.look.master
            self.look = fresh
            if show is not None:
                show.resume()
            self.previous = None
        elif gap is not None and gap > dt:
            # Bound the animation step, but keep audio delay in wall time.
            self.look.skip(gap - dt)
        try:
            started = time.monotonic()
            if show is not None:
                if gap and gap > dt:
                    show.skip(gap-dt)
                image = show.render(a, dt, o, self.look.master, base=self.look)
                self.look.mixed = show.mixed
                show.adapt(time.monotonic()-started,interval)
                self.fading = None
            else:
                image = self.look.render(a, dt)
            if self.fading is not None:
                source, start = self.fading
                u = (now - start) * 1000 / o["device"]["fade_ms"]
                if u < 1:
                    image = tune.transition(source, image, u, o["device"]["transition"])
                else:
                    self.fading = None
            wire = image
            rendered = time.monotonic()
            if self.govee is None:
                for part in packets(image, self.seq):
                    try:
                        sock.sendto(part, (o["host"], 4048))
                    except OSError as error:
                        if error.errno not in (errno.EAGAIN, errno.EWOULDBLOCK, errno.ENOBUFS):
                            raise
                        # Drop the whole frame, including any unsent PUSH.
                        # The next render overwrites from byte zero. Advance
                        # animation time, but keep the last complete image
                        # and count only datagrams the kernel accepted.
                        failed_at = time.monotonic()
                        self.health.failed(failed_at)
                        self.err = str(error)[:160]
                        self.last = now
                        self.ddp_backoff = min(1.0, max(interval, 2 * self.ddp_backoff))
                        self.ideal = self.next = failed_at + self.ddp_backoff
                        return
                    self.seq = self.seq % 15 + 1
                self.ddp_backoff = 0.0
            else:
                wire = None
                # Render at normal cadence, including the selected bands, gate
                # and visual delay. Only sample a colour while this mix is live.
                if (
                    self.look.mixed["level"] > 0.012
                    and time.monotonic() >= self.govee.due
                ):
                    cap = int(
                        255 * self.look.master * o["device"]["limit"] * 0.01 + 0.5
                    )
                    before = self.govee.last_rgb
                    wire = self.govee.send(
                        sock,
                        o["host"],
                        view(image),
                        cap,
                        refresh=self.health.released or bool(self.err),
                    )
            sent_at = time.monotonic()
            # Guard against bursts after unusually costly frames. Learn
            # the usual render time slowly upwards and immediately down.
            # Charging the full cost on every frame penalises large matrices.
            cost = max(0.0, sent_at - started)
            excess = max(0.0, cost - self.draw_floor)
            self.next = max(self.ideal, now + excess + 0.75 * interval)
            self.draw_floor = min(
                cost, self.draw_floor + interval * 0.02, interval * 0.55
            )
            if wire is not None:
                if self.govee is not None:
                    self.govee.due = sent_at + 1 / self.govee.max_hz
                    same = self.govee.last_rgb == before
                else:
                    same = self.previous is not None and np.array_equal(
                        self.previous, image
                    )
                self.health.sent(sent_at, wire, same, started, rendered)
                self.err = ""
            self.previous = image
            self.last = now
        except Exception as error:
            self.health.failed(time.monotonic())
            self.err = str(error)[:160]
            self.ideal = self.next = now + 1

    def status(self, now):
        return dict(
            id=self.o["id"],
            host=self.o["host"],
            protocol=self.o["protocol"],
            port=self.govee.port if self.govee else 4048,
            destination_id=None if self.govee else 1,
            effect=self.o["effect"],
            composition_name=self.o["composition"].get("name"),
            performance=current.status() if (current:=self.show) else None,
            target_fps=self.govee.max_hz if self.govee else self.o["fps"],
            render_fps=self.o["fps"],
            **(dict(last_rgb=self.govee.last_rgb) if self.govee else {}),
            hold_ms=self.o["device"]["hold_ms"],
            error=self.err,
            audio_sync=self.audio_sync.status(),
            **self.health.snapshot(now, self.o["enabled"]),
        )


class Engine:
    def __init__(self):
        self.analyser = Analyser()
        self.rhythm = Rhythm()
        now = time.monotonic()
        self.data = self.rhythm.update(self.analyser.read(now, 0.016), now)
        self.rooms = {}
        self.finish = threading.Event()
        self.worker = threading.Thread(
            target=self.loop, name="SpinFX output", daemon=True
        )
        self.last_sound = -1e10
        self.tab = None
        self.tabstamp = -1e10
        self.tabonset = -1e10
        self.tabflux = 0.0

    @staticmethod
    def same_animation(a, b):
        if a.get("strips", []) != b.get("strips", []):
            return False
        mutable = {"brightness", "name", "fps", "device", "strips"}
        if any(a[k] != b[k] for k in a if k not in mutable):
            return False
        return all(
            a["device"][k] == b["device"][k]
            for k in a["device"]
            if k not in ("hold_ms", "watch_latency")
        )

    def update(self, outputs, analysis=None):
        opts = analysis or tune.ANALYSIS
        if getattr(self, "analysis", None) != opts:
            self.analyser.configure(opts)
            self.analysis = opts
        rooms = {}
        now = time.monotonic()
        for o in outputs:
            prior = self.rooms.get(o["id"])
            if prior and prior.o == o:
                room = prior
            elif prior and self.same_animation(prior.o, o):
                validate(o)
                room = prior
                room.o = o
            else:
                room = Output(o)
                same_target = prior and all(
                    prior.o[k] == o[k] for k in ("host", "protocol")
                )
                if same_target and o["native"] and prior.o["native"]:
                    room.audio_sync = prior.audio_sync
                if same_target and room.govee:
                    # Keep the physical rate limit even across a quick stop/start.
                    room.govee.due = prior.govee.due
                if same_target and prior.ddp_backoff and o["enabled"]:
                    # Changing effects must not bypass a busy destination's delay.
                    room.ddp_backoff = prior.ddp_backoff
                    room.ideal = room.next = prior.next
                if (
                    same_target
                    and prior.o["enabled"]
                    and o["enabled"]
                    and (
                        room.govee is not None
                        or all(prior.o[k] == o[k] for k in ("mode", "pixels"))
                    )
                ):
                    room.govee = prior.govee
                    room.health = prior.health
                    room.seq = prior.seq
                if (
                    same_target
                    and prior.previous is not None
                    and not prior.ddp_backoff
                    and prior.last
                    and now - prior.last < 0.25
                    and prior.look.master == opts["master"] * 0.01
                    and o["device"]["fade_ms"]
                    and _strip_fade_ok(prior.o, o)
                    and o["enabled"]
                    and prior.o["enabled"]
                    and all(
                        prior.o[k] == o[k]
                        for k in (
                            "device",
                            "mode",
                            "pixels",
                            "rows",
                            "serpentine",
                        )
                    )
                ):
                    room.fading = (prior.previous, now)
            # A newly created Look starts at 100%. Its prior master was checked
            # above. Only an existing fade needs cancelling on a master change.
            if room is prior and room.look.master != opts["master"] * 0.01:
                room.fading = None
            room.look.master = opts["master"] * 0.01
            rooms[o["id"]] = room
        for ident, old in self.rooms.items():
            if ident not in rooms or rooms[ident].audio_sync is not old.audio_sync:
                old.audio_sync.stop()
        self.rooms = rooms

    def status(self):
        now = time.monotonic()
        return [v.status(now) for v in self.rooms.values()]

    def loop(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setblocking(False)
            last = 0
            while not self.finish.is_set():
                now = time.monotonic()
                sample = self.tab
                tab_live = sample is not None and now - sample[0] < 0.22
                # Sample on a render deadline too, even if the last idle poll
                # was only a few milliseconds ago. Each input window is consumed
                # just once. Keep polling through silence for decay and release.
                if now - last >= 0.009 or (
                    not tab_live and self.analyser.pending_seconds
                ):
                    data = self.analyser.read(now, min(now - last, 0.08), clocked=True)
                    if data is not None and not tab_live and getattr(self, "markers", None):
                        markers = self.markers(now)
                        if markers:
                            data["markers"] = markers
                    if tab_live:
                        x = sample[1]
                        old = getattr(self, "previous_tab", np.zeros(16))
                        flux = float(np.mean(np.maximum(x - old, 0)))
                        self.previous_tab = x
                        hit = (
                            flux > max(0.032, 1.55 * self.tabflux)
                            and now - self.tabonset > 0.175
                        )
                        self.tabflux += 0.1 * (flux - self.tabflux)
                        if hit:
                            self.tabonset = now
                        self.tabstamp = now
                        data = dict(
                            onset=hit,
                            attack_at=sample[0],
                            beat=math.exp(-(now - self.tabonset) * 6.7),
                            level=float(x.mean()),
                            kick=float(x[:2].max()),
                            bass=float(x[2:5].max()),
                            mid=float(x[5:11].mean()),
                            high=float(x[11:].mean()),
                            spectrum=x,
                            wave=np.zeros(128),
                        )
                    if data is not None:
                        # Publish features and source audio together. Readers can
                        # never observe a new FFT with the previous music clock.
                        self.data = self.rhythm.update(data, now, tab=tab_live)
                    if self.data["level"] > 0.012:
                        self.last_sound = now
                    tick = (
                        self.data
                        if tab_live or data is not None
                        else dict(self.data, onset=False)
                    )
                    last = now
                else:
                    tick = dict(self.data, onset=False)
                rooms = self.rooms
                for obj in rooms.values():
                    # After silence let WLED's configured realtime timeout restore the normal scene.
                    # The output clock also wakes between analysis ticks. Compare
                    # two analysis timestamps so that a zero hold never suppresses
                    # an on-time frame while the latest reading contains sound.
                    held = last - self.last_sound > obj.release_after_ms() * 0.001
                    # An earlier controller may have taken time to render.
                    obj.tick(sock, tick, time.monotonic(), held)
                due = min(
                    [last + 0.010]
                    + [
                        o.next
                        for o in rooms.values()
                        if o.o["enabled"] and o.next > now
                    ]
                )
                self.finish.wait(max(0.00005, due - time.monotonic()))

    def close(self):
        self.finish.set()
        for room in self.rooms.values():
            room.audio_sync.stop()
        self.worker.join(timeout=3)
