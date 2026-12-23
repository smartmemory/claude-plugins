"""Write mcp_tools.json: every tool of the SmartMemory MCP server and whether it only reads (its readOnlyHint).

Run from this plugin's repository, with the source of the server version that is live today:

    uv run --no-project --with 'fastmcp>=4.0,<5' --with httpx --with 'py-key-value-aio[redis]>=0.2' \
        python smartmemory/tests/gen_mcp_tools.py <path to the server source>

"local" is every tool the stdio server registers at its widest tier, on either backend (nothing hidden by
capability); "hosted" is what the hosted server lists. A tool with no readOnlyHint counts as writing.
Sends nothing anywhere.
"""

import asyncio
import json
import os
import sys
import tempfile
import tomllib
from pathlib import Path


def read_only(tools) -> dict[str, bool]:
    return {t.name: bool(t.annotations and t.annotations.model_dump(by_alias=True).get("readOnlyHint")) for t in tools}


async def main(mcp_repo: Path) -> None:
    sys.path.insert(0, str(mcp_repo))
    # A throwaway home and a stand-in key: the widest tier registers without reading the user's sign-in.
    os.environ.update(HOME=tempfile.mkdtemp(), SMARTMEMORY_API_KEY="stand-in", SMARTMEMORY_MCP_FULL_TOOLS="true")

    from smartmemory_mcp import server
    from smartmemory_mcp.hosted.server import build_hosted_server
    from tests._hosted_fixtures import hosted_config, memory_store
    from smartmemory_mcp.hosted.exchange import ExchangeCache

    server._register_tools()
    local = read_only(await server.mcp.list_tools(run_middleware=False))
    hosted_server = build_hosted_server(hosted_config(), redis_store=memory_store(), exchange_cache=ExchangeCache())
    hosted = read_only(await hosted_server.list_tools(run_middleware=False))
    out = Path(__file__).with_name("mcp_tools.json")
    version = tomllib.loads((mcp_repo / "pyproject.toml").read_text())["project"]["version"]
    tools = {"made_from": f"smartmemory-mcp {version}", "local": local, "hosted": hosted}
    out.write_text(json.dumps(tools, indent=1, sort_keys=True) + "\n")
    print(f"{out}: local {len(local)}, hosted {len(hosted)}")


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]).resolve()))
