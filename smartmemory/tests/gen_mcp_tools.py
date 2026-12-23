"""Write mcp_tools.json: every tool of the SmartMemory MCP server and whether it only reads (its readOnlyHint).

Run from this plugin's repository, with the source of the server version that is live today:

    uv run --no-project --with 'fastmcp>=4.0,<5' --with httpx --with 'py-key-value-aio[redis]>=0.2' \
        python smartmemory/tests/gen_mcp_tools.py <path to the server source>

"local" is every tool the stdio server registers at its widest tier, on either backend (nothing hidden by
capability); "hosted" is what the hosted server lists. A tool with no readOnlyHint counts as writing, and so does a
tool in NOT_ONLY_READING, whatever its hint says.
Sends nothing anywhere.
"""

import asyncio
import json
import os
import sys
import tempfile
import tomllib
from pathlib import Path


# Tools the server marks as reading although they change, or have changed, what the user has stored. Found by
# following every tool with a readOnlyHint to what it does in the server's source. Counting how often a memory was
# read, and keeping logs, is not a change to the user's data.
NOT_ONLY_READING = {
    "memory_anchor_check_drift": "on a local store it marks a drifted anchor as needing review and saves its drift score",
    "evolution_dream": "does nothing in this version, but servers up to 1.4.38 turned working memories into new ones",
}


def read_only(tools) -> dict[str, bool]:
    hints = {t.name: bool(t.annotations and t.annotations.model_dump(by_alias=True).get("readOnlyHint")) for t in tools}
    return {name: hint and name not in NOT_ONLY_READING for name, hint in hints.items()}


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
    gone = sorted(set(NOT_ONLY_READING) - set(local) - set(hosted))
    if gone:
        sys.exit(f"NOT_ONLY_READING names tools this server does not have: {gone}")
    out = Path(__file__).with_name("mcp_tools.json")
    version = tomllib.loads((mcp_repo / "pyproject.toml").read_text())["project"]["version"]
    tools = {"made_from": f"smartmemory-mcp {version}", "local": local, "hosted": hosted}
    out.write_text(json.dumps(tools, indent=1, sort_keys=True) + "\n")
    print(f"{out}: local {len(local)}, hosted {len(hosted)}")


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]).resolve()))
