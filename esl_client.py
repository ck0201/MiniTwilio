"""Minimal async FreeSWITCH Event Socket (ESL) client using Python asyncio."""

import asyncio
import os
from collections.abc import Awaitable, Callable


class ESLClient:
    """Connects to FreeSWITCH ESL on 127.0.0.1:8021 and runs API commands."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 8021,
        password: str | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.password = password or os.getenv("ESL_PASSWORD", "ClueCon")

    async def _read_headers(self, reader: asyncio.StreamReader) -> dict[str, str]:
        headers: dict[str, str] = {}
        while True:
            line = await reader.readline()
            if not line or line == b"\n":
                break
            decoded = line.decode("utf-8", errors="replace").strip()
            if ":" in decoded:
                key, value = decoded.split(":", 1)
                headers[key.strip()] = value.strip()
        return headers

    async def send_api(self, command: str) -> str:
        """Connect, authenticate, execute `api <command>`, and return the body."""
        reader, writer = await asyncio.open_connection(self.host, self.port)
        try:
            # 1. Read auth/request prompt
            await self._read_headers(reader)

            # 2. Authenticate
            writer.write(f"auth {self.password}\n\n".encode("utf-8"))
            await writer.drain()
            auth_headers = await self._read_headers(reader)
            if auth_headers.get("Reply-Text") != "+OK accepted":
                raise RuntimeError(f"ESL auth failed: {auth_headers}")

            # 3. Send API command
            writer.write(f"api {command}\n\n".encode("utf-8"))
            await writer.drain()
            resp_headers = await self._read_headers(reader)

            content_length = int(resp_headers.get("Content-Length", "0"))
            if content_length > 0:
                body = await reader.readexactly(content_length)
                return body.decode("utf-8", errors="replace").strip()
            return resp_headers.get("Reply-Text", "")
        finally:
            writer.close()
            await writer.wait_closed()

    async def listen_events(
        self,
        on_event: Callable[[dict[str, str]], Awaitable[None]],
        events: str = "CHANNEL_CREATE CHANNEL_ANSWER CHANNEL_HANGUP",
    ) -> None:
        """Subscribe to FreeSWITCH ESL plain events and invoke `on_event` for each."""
        while True:
            try:
                reader, writer = await asyncio.open_connection(self.host, self.port)
                try:
                    await self._read_headers(reader)
                    writer.write(f"auth {self.password}\n\n".encode("utf-8"))
                    await writer.drain()
                    auth_headers = await self._read_headers(reader)
                    if auth_headers.get("Reply-Text") != "+OK accepted":
                        raise RuntimeError(f"ESL auth failed: {auth_headers}")

                    writer.write(f"event plain {events}\n\n".encode("utf-8"))
                    await writer.drain()
                    await self._read_headers(reader)

                    while True:
                        headers = await self._read_headers(reader)
                        if not headers:
                            break
                        content_length = int(headers.get("Content-Length", "0"))
                        if content_length > 0:
                            body = await reader.readexactly(content_length)
                            event_data: dict[str, str] = {}
                            for line in body.decode("utf-8", errors="replace").splitlines():
                                if ":" in line:
                                    k, v = line.split(":", 1)
                                    event_data[k.strip()] = v.strip()
                            await on_event(event_data)
                finally:
                    writer.close()
                    await writer.wait_closed()
            except asyncio.CancelledError:
                raise
            except Exception:
                await asyncio.sleep(3)
