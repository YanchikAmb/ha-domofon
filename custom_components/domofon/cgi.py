"""Dahua ASI CGI: unlock + door status (digest)."""

from __future__ import annotations

import logging

import httpx

_LOGGER = logging.getLogger(__name__)


def _base(host: str) -> str:
    host = host.strip().removeprefix("http://").removeprefix("https://").rstrip("/")
    return f"http://{host}"


async def get_door_open(host: str, user: str, password: str) -> bool | None:
    url = f"{_base(host)}/cgi-bin/accessControl.cgi?action=getDoorStatus&channel=1"
    try:
        async with httpx.AsyncClient(timeout=8.0, verify=False) as client:
            resp = await client.get(url, auth=httpx.DigestAuth(user, password))
            resp.raise_for_status()
            return "status=Open" in resp.text
    except Exception as exc:
        _LOGGER.warning("door status failed: %s", exc)
        return None


async def open_door(host: str, user: str, password: str) -> bool:
    url = (
        f"{_base(host)}/cgi-bin/accessControl.cgi"
        "?action=openDoor&channel=1&UserID=101&Type=Remote"
    )
    try:
        async with httpx.AsyncClient(timeout=10.0, verify=False) as client:
            resp = await client.get(url, auth=httpx.DigestAuth(user, password))
            resp.raise_for_status()
            return "OK" in resp.text or resp.status_code == 200
    except Exception as exc:
        _LOGGER.error("open door failed: %s", exc)
        return False
