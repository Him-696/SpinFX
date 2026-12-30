"""Read a small, allow-listed subset of one WLED state snapshot.

The controller address is supplied by the user for this inspection only.
Do not read /json/cfg or relay arbitrary controller responses to the browser.
"""
from __future__ import annotations

import ipaddress
import json
import time

from aiohttp import ClientSession, ClientTimeout, web

from engine import local

MAX_BYTES = 96 * 1024
MAX_SEGMENTS = 64


def _int(value, low, high):
    return value if type(value) is int and low <= value <= high else None


def _text(value):
    if type(value) is not str:
        return ""
    return "".join(c for c in value[:48] if c.isprintable()).strip()


def _plain(segment):
    """Eligible for direct logical strip geometry, with no hidden transforms."""
    if any(
        type(segment.get(key, default)) != int or segment.get(key, default) != default
        for key, default in (("startY", 0), ("stopY", 1))
    ):
        return "Two-dimensional segment"
    for key, default, reason in (
        ("grp", 1, "Grouping"),
        ("spc", 0, "Spacing"),
        ("of", 0, "Offset"),
    ):
        value = segment.get(key, default)
        if type(value) is not int or value != default:
            return reason + " changes the pixel positions"
    for key, reason in (
        ("mi", "Mirroring"),
        ("rev", "Reverse direction"),
        ("rY", "Vertical reversal"),
        ("revY", "Vertical reversal"),
        ("mY", "Vertical mirror"),
        ("miY", "Vertical mirror"),
        ("tp", "Transposed layout"),
    ):
        if segment.get(key, False) is not False:
            return reason + " needs manual mapping"
    if segment.get("on", True) is not True:
        return "Off in WLED"
    if segment.get("frz", False) is not False:
        return "Frozen in WLED"
    return ""


def snapshot(data):
    """Return safe, typed display data, in WLED's half-open coordinate system."""
    bad = "The controller did not return complete WLED state and LED information."
    if type(data) is not dict:
        raise ValueError(bad)
    info, state = data.get("info"), data.get("state")
    if not isinstance(info, dict) or not isinstance(state, dict):
        raise ValueError(bad)
    leds, raw = info.get("leds"), state.get("seg")
    if not isinstance(leds, dict) or not isinstance(raw, list):
        raise ValueError(bad)
    count = _int(leds.get("count"), 1, 65535)
    if count is None or len(raw) > MAX_SEGMENTS:
        raise ValueError("Check the LED count and use up to 64 WLED segments.")
    reason = ""
    if count > 4096:
        reason = "The strip exceeds the 4,096 LED limit."
    elif leds.get("matrix") is not None or info.get("matrix") is not None:
        reason = "Use Creator’s Matrix layout for a 2D panel."
    elif any(
        key in obj and _int(obj[key], 0, 0) is None
        for obj in (info, state) for key in ("ledmap", "ledMap")
    ):
        reason = "A custom LED map needs manual layout."
    override = _int(state.get("lor"), 0, 2)
    if "lor" in state and override is None:
        reason = "Check the unknown Live override mode in WLED."
    elif override:
        reason = "WLED is overriding realtime data. Check Live override, then inspect again."
    rows, ids = [], set()
    for i, seg in enumerate(raw):
        if not isinstance(seg, dict):
            raise ValueError(bad)
        ident = _int(seg.get("id", i), 0, 255)
        start, stop = _int(seg.get("start"), 0, count - 1), _int(seg.get("stop"), 1, count)
        if ident is None or ident in ids or start is None or stop is None or stop <= start:
            raise ValueError("Invalid or duplicate WLED segment. Verify its start and stop in WLED.")
        ids.add(ident)
        rows.append(dict(
            id=ident, label=_text(seg.get("n")), start=start, stop=stop,
            problem=_plain(seg), main=ident == state.get("mainseg"),
        ))
    rows.sort(key=lambda s: (s["start"], s["stop"], s["id"]))
    if not rows:
        reason = "There are no segments to copy."
    active = info.get("live") if type(info.get("live")) is bool else None
    sender = ""
    if active and type(info.get("lip")) is str:
        try:
            ip = ipaddress.IPv4Address(info["lip"])
            if not ip.is_unspecified:
                sender = str(ip)
        except ValueError:
            pass
    return dict(
        name=_text(info.get("name")) or "WLED", version=_text(info.get("ver")),
        pixels=count, segments=rows, reason=reason, override=override,
        active=active, sender=sender, protocol=_text(info.get("lm")) if active else "",
        brightness=_int(state.get("bri"), 0, 255),
        power_ma=_int(leds.get("pwr"), 0, 10**7),
        limit_ma=_int(leds.get("maxpwr"), 1, 10**7),
        powered=state.get("on") if type(state.get("on")) is bool else None,
    )


async def _read(host):
    async with ClientSession(
        timeout=ClientTimeout(total=3), auto_decompress=False, trust_env=False
    ) as client:
        async with client.get(
            f"http://{host}/json/si", allow_redirects=False,
            headers={"Accept": "application/json", "Accept-Encoding": "identity"},
        ) as resp:
            if resp.status != 200:
                raise ValueError("No WLED state. Try Check for basic information.")
            buf = bytearray()
            async for chunk in resp.content.iter_chunked(8192):
                if len(buf) + len(chunk) > MAX_BYTES:
                    raise ValueError("WLED returned too much data. Try Check for basic information.")
                buf.extend(chunk)
            try:
                return json.loads(buf.decode("utf-8"))
            except (ValueError, RecursionError):
                raise ValueError("Unexpected WLED response. Verify the local address.") from None


async def inspect_controller(request):
    try:
        form = await request.json()
    except (ValueError, RecursionError):
        raise ValueError("A WLED address is required.") from None
    if type(form) is not dict or set(form) != {"host"} or type(form["host"]) is not str:
        raise ValueError("Enter a single WLED IPv4 address.")
    host = local(form["host"])
    if ipaddress.IPv4Address(host).is_loopback:
        raise ValueError("Enter the controller’s own local IPv4 address.")
    start = time.monotonic()
    try:
        data = await _read(host)
    except ValueError:
        raise
    except Exception:
        raise ValueError("No WLED reply. Check the local address and try again.") from None
    return web.json_response(dict(host=host, ms=round((time.monotonic() - start) * 1000),
                                  **snapshot(data)))
