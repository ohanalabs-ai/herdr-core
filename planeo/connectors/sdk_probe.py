"""Optional independent client smoke using the official MCP Python SDK."""

import asyncio
from contextlib import contextmanager
from importlib.metadata import version
import secrets
import threading

import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

import gateway
import hashlib
import legacy


@contextmanager
def running(server):
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
    thread.start()
    try:
        yield
    finally:
        server.shutdown()
        thread.join()


async def check(streams, p, transport):
    async with ClientSession(*streams[:2]) as client:
        info = await client.initialize()
        await client.send_ping()
        names = [tool.name for tool in (await client.list_tools()).tools]
        ok = await client.call_tool(p["tool"], {"subject": p["subject"]})
        denied = await client.call_tool(p["tool"], {"subject": "cow-99"})
        expected = legacy.fixtures(p["tenant"])[p["subject"]]
        if (
            names != [p["tool"]]
            or ok.isError
            or ok.structuredContent != expected
            or not denied.isError
            or denied.structuredContent
            or denied.content[0].text != "Read denied"
        ):
            raise SystemExit("Unexpected MCP outcome")
        print("PASS", transport, p["tenant"], info.protocolVersion, "initialize ping list read deny")


async def main():
    print("mcp", version("mcp"))
    for p in legacy.catalog():
        launch = legacy.generate(p["tenant"], p["role"], p["subject"])["mcpServers"][p["tool"]]
        async with stdio_client(StdioServerParameters(**launch)) as streams:
            await check(streams, p, "stdio")
        key = secrets.token_hex(32)
        with gateway.server(p["tenant"], key) as http, running(http):
            async with httpx.AsyncClient(
                headers={"X-Planeo-Grant": key}, trust_env=False, timeout=5
            ) as client:
                url = f"http://127.0.0.1:{http.server_port}/mcp"
                async with streamable_http_client(url, http_client=client) as streams:
                    await check(streams, p, "streamable-http")

    p = legacy.profile("farm", "cow-03")
    key = secrets.token_hex(32)
    with (
        gateway.server(
            "farm", None, subject="cow-03", actor_digest=hashlib.sha256(key.encode()).hexdigest()
        ) as http,
        running(http),
    ):
        async with httpx.AsyncClient(headers={"X-Planeo-Grant": key}, trust_env=False, timeout=5) as client:
            base = f"http://127.0.0.1:{http.server_port}"
            assert (await client.get(base + "/readyz")).status_code == 200
            async with streamable_http_client(base + "/mcp", http_client=client) as streams:
                await check(streams, p, "actor-adapter-loopback")


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), 25))
