import asyncio
import secrets
import sys
from typing import NamedTuple

import httpx2
from hueify.errors import HueifyError
from hueify.onboarding import discover_bridges, register_app_key


class Pairing(NamedTuple):
    bridge_ip: str
    app_key: str


def pair(bridge_ip: str | None = None) -> int:
    try:
        pairing = asyncio.run(_pair(bridge_ip))
    except (HueifyError, httpx2.HTTPError, RuntimeError, TimeoutError) as error:
        print(f"Pairing failed: {str(error) or type(error).__name__}", file=sys.stderr)
        return 1
    print(f"HUERISE_API_KEY={secrets.token_urlsafe(32)}")
    print(f"HUE_BRIDGE_IP={pairing.bridge_ip}")
    print(f"HUE_APP_KEY={pairing.app_key}")
    print("Paired.", file=sys.stderr)
    return 0


async def _pair(bridge_ip: str | None) -> Pairing:
    if bridge_ip is None:
        found = [bridge.internalipaddress for bridge in await discover_bridges()]
        if len(found) > 1:
            raise RuntimeError(
                f"Found several bridges. Choose one with --bridge: {', '.join(found)}"
            )
        bridge_ip = found[0]
    print(
        f"Press the link button on the Hue Bridge at {bridge_ip} within 60 seconds.",
        file=sys.stderr,
        flush=True,
    )
    app = await register_app_key(bridge_ip, device_type="huerise#server")
    return Pairing(bridge_ip, app.app_key)
