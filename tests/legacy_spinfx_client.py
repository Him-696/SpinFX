"""Local SpinFX client."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from math import isfinite
from urllib.parse import quote

from aiohttp import ClientError, ClientSession, ClientTimeout
from yarl import URL


class SpinFXError(Exception):
    """The controller could not fulfil a request."""


def normalize_url(value: str) -> str:
    """Accept an HTTP(S) origin and reject ambiguous prefixes or credentials."""
    url = URL(value.strip())
    if (
        url.scheme not in {"http", "https"}
        or not url.host
        or url.user is not None
        or url.password is not None
        or url.path not in {"", "/"}
        or url.query_string
        or url.fragment
    ):
        raise ValueError("Use the address and port of the SpinFX web interface.")
    return str(url.origin())


@dataclass(frozen=True)
class Output:
    name: str
    enabled: bool
    effect: str | None
    configured: bool = True


@dataclass(frozen=True)
class Timing:
    host: str
    port: int
    destination_id: int
    fps: float | None
    max_gap_ms: float | None
    last_frame_age_s: float | None
    worker_nice: int | None
    output_id: str | None = None
    error: str = ""


@dataclass(frozen=True)
class Snapshot:
    outputs: dict[str, Output]
    paused: bool
    process_nice: int | None
    timing: dict[tuple[str, int, int], Timing]
    studio_ingress: bool | None = None

    @property
    def rates(self):
        # A change of IP, port or DDP destination is not a new logical output.
        return {
            row.output_id or f"legacy:{row.host}:{row.port}:{row.destination_id}": row
            for row in self.timing.values()
        }


def _measurement(value) -> float | None:
    if type(value) in (float, int) and isfinite(value) and value >= 0:
        return value
    return None


class SpinFXClient:
    """Uses Home Assistant's pooled HTTP session; no audio crosses this API."""

    def __init__(self, session: ClientSession, base_url: str):
        self.session = session
        self.base_url = normalize_url(base_url)

    async def _request(self, path: str, *, method="GET", json=None) -> dict:
        try:
            async with self.session.request(
                method,
                self.base_url + path,
                json=json,
                timeout=ClientTimeout(total=4),
                allow_redirects=False,
            ) as response:
                if response.status != 200:
                    raise SpinFXError(
                        f"SpinFX returned HTTP {response.status} for {path}"
                    )
                data = await response.json()
        except (ClientError, TimeoutError, ValueError) as err:
            raise SpinFXError(f"Unable to read {path} from SpinFX") from err
        if not isinstance(data, dict) or data.get("status", "success") != "success":
            raise SpinFXError(f"Unexpected response from {path}")
        return data

    async def identify(self) -> str:
        data = await self._request("/api/info")
        version = data.get("version")
        if data.get("name") != "SpinFX Controller" or not isinstance(version, str):
            raise SpinFXError("This address did not return a SpinFX controller")
        if data.get("ready", True) is not True:
            raise SpinFXError("SpinFX renderer unavailable")
        return version

    async def _timing(
        self,
    ) -> tuple[int | None, dict[tuple[str, int, int], Timing], bool | None]:
        try:
            data = await self._request("/api/timing")
        except SpinFXError:
            return None, {}, None
        rows = data.get("outputs")
        if not isinstance(rows, list):
            return None, {}, None
        timing = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            key = (row.get("host"), row.get("port"), row.get("destination_id"))
            if (
                not isinstance(key[0], str)
                or not key[0]
                or type(key[1]) is not int
                or type(key[2]) is not int
            ):
                continue
            timing[key] = Timing(
                *key,
                _measurement(row.get("frames_per_second")),
                _measurement(row.get("max_gap_ms")),
                _measurement(row.get("last_frame_age_s")),
                row.get("worker_nice") if type(row.get("worker_nice")) is int else None,
                row.get("id") if isinstance(row.get("id"), str) else None,
                row["error"][:256] if isinstance(row.get("error"), str) else "",
            )
        nice = data.get("process_nice")
        return (
            nice if type(nice) is int else None,
            timing,
            (
                data.get("studio_ingress")
                if type(data.get("studio_ingress")) is bool
                else None
            ),
        )

    async def snapshot(self) -> Snapshot:
        data, (nice, timing, studio_ingress) = await asyncio.gather(
            self._request("/api/outputs"), self._timing()
        )
        if "ready" not in data:
            await self.identify()  # Older controllers expose health separately.
        elif data["ready"] is not True:
            raise SpinFXError("SpinFX renderer unavailable")
        if type(data.get("studio_ingress")) is bool:
            studio_ingress = data["studio_ingress"]
        virtuals = data.get("virtuals")
        if not isinstance(virtuals, dict) or type(data.get("paused")) is not bool:
            raise SpinFXError("SpinFX did not return its outputs")
        outputs = {}
        for identifier, row in virtuals.items():
            if not isinstance(row, dict) or type(row.get("active")) is not bool:
                raise SpinFXError("Invalid SpinFX output state")
            config, effect = row.get("config"), row.get("effect")
            name = config.get("name") if isinstance(config, dict) else None
            effect_name = effect.get("name") if isinstance(effect, dict) else None
            outputs[identifier] = Output(
                name or identifier,
                row["active"],
                effect_name,
                row.get("configured", True) is True,
            )
        return Snapshot(outputs, data["paused"], nice, timing, studio_ingress)

    async def set_enabled(self, identifier: str, enabled: bool) -> None:
        if identifier in {"", ".", ".."} or "/" in identifier:
            raise SpinFXError("Invalid SpinFX output ID")
        data = await self._request(
            "/api/outputs/" + quote(identifier, safe=""),
            method="PUT",
            json={"active": enabled},
        )
        if data.get("active") is not enabled:
            raise SpinFXError("SpinFX did not apply the requested output state")
