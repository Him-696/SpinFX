"""Small local surface for the Home Assistant companion. No controller addresses."""
import copy
import time
from aiohttp import web
from engine import EFFECTS

EFFECTS_BY_NAME = {e["name"]: e for e in EFFECTS}
EFFECTS_BY_ID = {e["id"]: e for e in EFFECTS}
SOURCES = {"idle":"Idle", "sendspin":"Sendspin", "toothspin":"ToothSpin",
           "bluetooth":"Bluetooth", "microphone":"Microphone",
           "udp":"Local PCM", "tab":"Browser tab"}


def allowed(o, layout):
    return layout != "matrix" or (o["rows"] > 1 and o["protocol"] == "wled")


def presets_for(o, presets):
    return {name: preset for name, preset in presets.items()
            if allowed(o, preset["composition"].get("layout") or
                       EFFECTS_BY_ID[preset["effect"]]["layout"])}


def output_record(o, presets, stats):
    mapped = presets_for(o, presets)
    # A preset can omit brightness. Exact matches take priority over partial
    # matches, and ties have a stable, deterministic name.
    matches = [(len(preset), name) for name, preset in mapped.items()
               if all(o[k] == value for k, value in preset.items()
                      if not (k == "react_bands" and o.get("strips")))]
    latency = stats.get("latency", {})
    sending = bool(o["enabled"] and not o["native"] and not stats.get("error"))
    gap = stats.get("max_gap_ms") if sending and stats.get("frames", 0) >= 2 else None
    state = ("WLED native" if o["native"] else "Stopped" if not o["enabled"]
             else "Send error" if stats.get("error") else stats.get("send_state", "Waiting for audio"))
    return dict(id=o["id"], name=o["name"], protocol=o["protocol"],
                active=o["enabled"], custom=bool(o["composition"]), configured=bool(o["host"]), native=o["native"],
                brightness=round(o["brightness"]*100),
                effect=o["composition"].get("name", EFFECTS_BY_ID[o["effect"]]["name"]),
                effects=sorted((name for name, e in EFFECTS_BY_NAME.items()
                                if allowed(o, e["layout"])), key=str.casefold),
                preset=max(matches)[1] if matches else None,
                presets=sorted(mapped, key=str.casefold),
                state=state, fps=stats.get("frames_per_second") if sending else None,
                max_gap_ms=gap,
                latency_state=latency.get("state","off"),
                latency_ms=latency.get("median_ms") if sending and o["protocol"]=="wled" else None)


def snapshot(studio, version):
    status = studio.audio.status()
    tab = time.monotonic() - studio.engine.tabstamp < 0.22
    source = "tab" if tab else status.get("source","idle")
    route = status.get("toothspin",{}) if source == "toothspin" else status
    playing = bool(tab or status.get("playing"))
    if source in ("sendspin", "toothspin", "idle"):
        connected = bool(route.get("connected"))
        synced = connected and bool(route.get("synced"))
    else:
        connected, synced = playing, False
    stats = {line["id"]:line for line in studio.live_outputs()}
    cfg = studio.cfg
    return dict(version=version, ready=studio.engine.worker.is_alive(),
                source=SOURCES.get(source, "Idle"), connected=connected, synced=synced,
                receiving=playing, outputs=[output_record(o, cfg["presets"], stats.get(o["id"],{}))
                                           for o in cfg["outputs"]])


def change(cfg, ident, request):
    """Build a new project for one narrowly scoped edit, or leave it alone."""
    if type(request) is not dict or len(request) != 1:
        raise ValueError("Choose exactly one output setting.")
    o = next((row for row in cfg["outputs"] if row["id"] == ident), None)
    if o is None:
        raise LookupError("Unknown output.")
    if o["native"] or not o["host"]:
        raise PermissionError("Configure this output and release WLED native mode first.")
    key, value = next(iter(request.items()))
    if key == "active" and type(value) is bool:
        edits = {"enabled":value}
    elif key == "brightness" and type(value) is int and 0 <= value <= 100:
        edits = {"brightness":value / 100}
    elif key == "effect" and type(value) is str and value in EFFECTS_BY_NAME:
        effect = EFFECTS_BY_NAME[value]
        if not allowed(o, effect["layout"]):
            raise ValueError("Choose a strip effect for this output.")
        edits = {"effect":effect["id"], "composition":{}}
        if o["effect"] != effect["id"] or o["composition"]:
            edits["details"] = {}
    elif key == "preset" and type(value) is str and value in presets_for(o,cfg["presets"]):
        edits = dict(cfg["presets"][value])
        if o.get("strips"):
            # Studio saves the strip routing separately from the preset.
            edits.pop("react_bands", None)
    else:
        raise ValueError("Check the value, preset, effect and output layout.")
    if all(o[k] == v for k,v in edits.items()):
        return None
    data = copy.deepcopy(cfg)
    dest = next(row for row in data["outputs"] if row["id"] == ident)
    dest.update(copy.deepcopy(edits))
    return data


def routes(studio, version):
    async def status(request):
        return web.json_response(snapshot(studio,version))

    async def command(request):
        try:
            edits = await request.json()
            async with studio.lock:
                data = change(studio.cfg, request.match_info["id"], edits)
                if data is not None:
                    await studio.commit_locked(data)
            return web.json_response({"ok":True})
        except PermissionError as e:
            if e.errno is not None:
                raise
            return web.json_response({"error":str(e)}, status=409)
        except LookupError:
            return web.json_response({"error":"Unknown output."}, status=404)
        except (TypeError, ValueError, AttributeError) as e:
            return web.json_response({"error":str(e)[:160]}, status=400)

    return [web.get("/api/companion",status),web.put("/api/companion/{id}",command)]

