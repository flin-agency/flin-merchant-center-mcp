"""Extract a bundle and perform a real isolated stdio handshake without Google credentials."""

import argparse
import asyncio
import json
import os
import tempfile
import zipfile
from pathlib import Path

from anyio import fail_after
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(bundle: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flin-merchant-bundle-") as directory:
        root = Path(directory)
        with zipfile.ZipFile(bundle) as archive:
            for entry in archive.namelist():
                if Path(entry).is_absolute() or ".." in Path(entry).parts:
                    raise ValueError("Unsafe archive path.")
            archive.extractall(root)
        manifest = json.loads((root / "manifest.json").read_text())
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("GOOGLE_", "PYTHONPATH", "VIRTUAL_ENV"))
        }
        args = [
            "run",
            "--directory",
            str(root),
            "--locked",
            "--no-dev",
            "--python",
            "3.12",
            str(root / "server.py"),
        ]
        params = StdioServerParameters(command="uv", args=args, env=env)
        with fail_after(120):
            async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                assert {t.name for t in tools.tools} == {t["name"] for t in manifest["tools"]}
                status = await session.call_tool("connection_status", {})
                assert not status.isError
                data = json.loads(status.content[0].text)
                assert data["server_version"] == manifest["version"]
                assert data["live_access"] == "not_checked"
                assert data["configuration_status"] == "incomplete"
                read_result = await session.call_tool("list_accounts", {"page_size": 1})
                assert read_result.isError
                assert "invalid_configuration" in read_result.content[0].text
        print(f"Bundle {manifest['version']}: {len(tools.tools)} tools; stdio startup passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    asyncio.run(check(parser.parse_args().bundle))
