"""Asterisk AMI hangup."""

from __future__ import annotations

import asyncio
import logging
import socket

_LOGGER = logging.getLogger(__name__)

AMI_PORT = 5038


def _ami_hangup_sync(hosts: list[str], secret: str) -> None:
    last: Exception | None = None
    for host in hosts:
        try:
            s = socket.create_connection((host, AMI_PORT), timeout=3)
            s.settimeout(8)
            f = s.makefile("rwb", buffering=0)

            def send(block: str) -> None:
                f.write((block.strip() + "\r\n\r\n").encode())

            def read_packet() -> str:
                buf = b""
                while True:
                    chunk = f.readline()
                    if not chunk:
                        break
                    buf += chunk
                    if buf.endswith(b"\r\n\r\n"):
                        break
                    if b"--END COMMAND--" in buf:
                        break
                return buf.decode(errors="replace")

            f.readline()
            send(f"Action: Login\r\nUsername: admin\r\nSecret: {secret}\r\nEvents: off")
            login = read_packet()
            if "Success" not in login:
                s.close()
                last = RuntimeError(login)
                continue
            send("Action: Command\r\nCommand: channel request hangup all")
            read_packet()
            send("Action: Logoff")
            s.close()
            return
        except Exception as exc:
            last = exc
    raise RuntimeError(f"AMI hangup failed: {last}")


async def ami_hangup(hosts: list[str], secret: str) -> None:
    await asyncio.to_thread(_ami_hangup_sync, hosts, secret)
