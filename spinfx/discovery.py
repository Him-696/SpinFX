import asyncio
from zeroconf import IPVersion, InterfaceChoice, ServiceStateChange
from zeroconf.asyncio import AsyncServiceBrowser, AsyncServiceInfo, AsyncZeroconf

_WLED_SERVICE = "_wled._tcp.local."


async def discover_addresses():
    """Find IPv4 addresses advertised by WLED. Always release the mDNS sockets."""
    found = set()

    def on_change(zeroconf, service_type, name, state_change):
        if state_change == ServiceStateChange.Removed:
            found.discard(name)
        else:
            found.add(name)

    try:
        aiozc = AsyncZeroconf(ip_version=IPVersion.V4Only)
    except PermissionError:
        # An app may have multicast access but lack access to interface enumeration.
        aiozc = AsyncZeroconf(
            interfaces=InterfaceChoice.Default, ip_version=IPVersion.V4Only
        )
    try:
        browser = AsyncServiceBrowser(
            aiozc.zeroconf, _WLED_SERVICE, handlers=[on_change]
        )
        try:
            await asyncio.sleep(2.5)
        finally:
            await browser.async_cancel()

        async def resolve(name):
            info = AsyncServiceInfo(_WLED_SERVICE, name)
            if await info.async_request(aiozc.zeroconf, 1500) and info.port == 80:
                addresses = info.parsed_addresses(IPVersion.V4Only)
                return addresses[0] if addresses else None

        addresses = await asyncio.gather(*(resolve(name) for name in sorted(found)))
        return sorted({address for address in addresses if address})
    finally:
        await aiozc.async_close()
