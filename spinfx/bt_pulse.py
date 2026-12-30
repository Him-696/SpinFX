"""Read an incoming A2DP stream if HA's PulseAudio owns the transport.

Never change the host's modules, routing or volume. The parec command has
no PA_STREAM_DONT_MOVE flag, so a small, isolated libpulse reader binds the
stream to the exact source. Loss of the device must not select a room mic.
"""

import asyncio
import json
import re
import sys

if __name__ != "__main__":
    from audio_input import _end_child, _pulse


_NAME = re.compile(r"bluez_source\.(?:[0-9A-Fa-f]{2}_){5}[0-9A-Fa-f]{2}\.a2dp_source")
_BYTES = 960 * 2 * 2  # 20 ms of 48 kHz stereo signed 16-bit PCM


def _a2dp(info):
    if not isinstance(info, dict):
        return False
    props = info.get("properties")
    return (
        isinstance(props, dict)
        and isinstance(info.get("name"), str)
        and _NAME.fullmatch(info["name"])
        and info.get("driver") == "module-bluez5-device.c"
        and info.get("monitor_of_sink") in (None, "", "n/a", 4294967295)
        and props.get("bluetooth.protocol") == "a2dp_source"
        and props.get("device.api", "bluez") == "bluez"
        and props.get("device.bus", "bluetooth") == "bluetooth"
    )


async def find_pulse() -> str | None:
    try:
        sources = json.loads(await _pulse("--format=json", "list", "sources"))
    except (OSError, ValueError):
        return None
    if not isinstance(sources, list):
        return None
    names = [item["name"] for item in sources if _a2dp(item)]
    if len(names) > 1:
        raise RuntimeError("Several Bluetooth audio sources. Disconnect all but one.")
    return names[0] if names else None


async def record_pulse(name):
    if (
        not isinstance(name, str)
        or not _NAME.fullmatch(name)
        or name != await find_pulse()
    ):
        return
    proc = await asyncio.create_subprocess_exec(
        sys.executable,
        "-I",
        "-S",
        __file__,
        name,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        limit=5 * _BYTES,
    )
    try:
        while True:
            yield await proc.stdout.readexactly(_BYTES)
    except asyncio.IncompleteReadError:
        return
    finally:
        await _end_child(proc)


def _reader(name):
    """Dedicated subprocess. No Python callback from C and no app event loop."""
    import ctypes as c

    class Spec(c.Structure):
        _fields_ = [("format", c.c_int), ("rate", c.c_uint32), ("channels", c.c_uint8)]

    lib = c.CDLL("libpulse.so.0")
    ptr, integer, string = c.c_void_p, c.c_int, c.c_char_p

    def bind(symbol, result, *args):
        fn = getattr(lib, "pa_" + symbol)
        fn.argtypes, fn.restype = args, result
        return fn

    loop = bind("mainloop_new", ptr)()
    if not loop:
        return
    api = bind("mainloop_get_api", ptr, ptr)(loop)
    ctx = bind("context_new", ptr, ptr, string)(api, b"SpinFX Bluetooth")
    no_autospawn = 1
    if (
        not ctx
        or bind("context_connect", integer, ptr, string, integer, ptr)(
            ctx, None, no_autospawn, None
        )
        < 0
    ):
        return
    iterate = bind("mainloop_iterate", integer, ptr, integer, ptr)
    context_state = bind("context_get_state", integer, ptr)
    stream_state = bind("stream_get_state", integer, ptr)
    device = bind("stream_get_device_name", string, ptr)
    peek = bind("stream_peek", integer, ptr, ptr, ptr)
    drop = bind("stream_drop", integer, ptr)
    stream = None
    context_ready, stream_ready = 4, 2
    while iterate(loop, 1, None) >= 0:
        state = context_state(ctx)
        if state > context_ready:
            return
        if state < context_ready:
            continue
        if not stream:
            sample = Spec(3, 48000, 2)  # PA_SAMPLE_S16LE
            stream = bind("stream_new", ptr, ptr, string, ptr, ptr)(
                ctx, b"ToothSpin A2DP", c.byref(sample), None
            )
            # pa_buffer_attr with default limits and a 20 ms recording fragment.
            attr = (c.c_uint32 * 5)(-1, -1, -1, -1, _BYTES)
            dont_move, adjust_latency = 0x0200, 0x2000
            if (
                not stream
                or bind("stream_connect_record", integer, ptr, string, ptr, integer)(
                    stream, name, attr, dont_move | adjust_latency
                )
                < 0
            ):
                return
        state = stream_state(stream)
        if state < stream_ready:
            continue
        if state > stream_ready or device(stream) != name:
            return
        while True:
            data, size = ptr(), c.c_size_t()
            if peek(stream, c.byref(data), c.byref(size)) < 0:
                return
            if not size.value:
                break
            if data.value:
                sys.stdout.buffer.write(c.string_at(data, size.value))
                sys.stdout.buffer.flush()
            if drop(stream) < 0:
                return


if __name__ == "__main__" and len(sys.argv) == 2 and _NAME.fullmatch(sys.argv[1]):
    _reader(sys.argv[1].encode("ascii"))
