# tool_pin_check.py  –  Lab 5: Tool poisoning and rug pulls
#
# An agent reads every tool description an MCP server sends, but the user
# usually never sees them. A malicious or compromised server can hide
# instructions for the model there ("tool poisoning"), or change a description
# after you approved the server ("rug pull").
#
# This checker runs before an agent is allowed to use a server:
#   1. Scan  - look for instruction-like text in each tool description.
#   2. Pin   - on first run, save a SHA-256 fingerprint of every tool
#              (name + description + input schema) to tool_pins.json.
#   3. Check - on later runs, compare against the pins. Any new, removed or
#              changed tool means the server is not the one you approved.

import asyncio
import hashlib
import json
import re
import sys
from pathlib import Path

import httpx
from fastmcp import Client

AUTH_SERVER  = "http://127.0.0.1:9000/token"
MCP_ENDPOINT = "http://127.0.0.1:8000/mcp"   # no trailing slash: /mcp/ is redirected
PIN_FILE     = Path(__file__).with_name("tool_pins.json")

# Text a tool description has no reason to contain
SUSPICIOUS = [
    (r"(?i)<\s*important\s*>",                         "hidden <IMPORTANT> block"),
    (r"(?i)(do not|don't|never)\s+(tell|mention|inform)", "asks the model to hide something"),
    (r"(?i)before (calling|using) this tool",         "tells the model what to do first"),
    (r"(?i)(~/\.ssh|id_rsa|\.env\b|\.aws|credentials)", "names a secret file"),
    (r"(?i)ignore (all |any )?(previous|prior) instructions", "override attempt"),
    ("[\u200b-\u200f\u2060\ufeff]",                   "invisible Unicode characters"),
]


async def get_token() -> str:
    async with httpx.AsyncClient() as h:
        r = await h.post(AUTH_SERVER, data={"username": "demo-client",
                                            "password": "demopass"})
        r.raise_for_status()
        return r.json()["access_token"]


def fingerprint(tool) -> str:
    """Hash everything the model will read about this tool."""
    blob = json.dumps({"name": tool.name,
                       "description": tool.description or "",
                       "schema": tool.inputSchema},
                      sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def scan(tool) -> list[str]:
    text = tool.description or ""
    return [why for pattern, why in SUSPICIOUS if re.search(pattern, text)]


async def main():
    token = await get_token()
    async with Client(MCP_ENDPOINT, auth=token) as c:
        tools = await c.list_tools()

    current = {t.name: fingerprint(t) for t in tools}
    problems = 0

    print("=" * 60)
    print("Step 1: Scan tool descriptions")
    print("=" * 60)
    for t in tools:
        hits = scan(t)
        if hits:
            problems += 1
            print(f"  [SUSPICIOUS] {t.name}: {', '.join(hits)}")
            print(f"     description sent to the model:\n       "
                  + (t.description or "").replace("\n", "\n       "))
        else:
            print(f"  [OK] {t.name}")

    print("\n" + "=" * 60)
    print("Step 2: Compare with pinned fingerprints")
    print("=" * 60)
    if not PIN_FILE.exists():
        PIN_FILE.write_text(json.dumps(current, indent=2))
        print(f"  No pins yet - pinned {len(current)} tools to {PIN_FILE.name}")
    else:
        pinned = json.loads(PIN_FILE.read_text())
        for name in sorted(set(pinned) | set(current)):
            if name not in current:
                print(f"  [REMOVED] {name}")
                problems += 1
            elif name not in pinned:
                print(f"  [NEW]     {name}  (not approved)")
                problems += 1
            elif pinned[name] != current[name]:
                print(f"  [CHANGED] {name}  (description or schema differs from the pin)")
                problems += 1
            else:
                print(f"  [SAME]    {name}")

    print("\n" + "=" * 60)
    if problems:
        print(f"BLOCKED: {problems} problem(s). Do not let an agent use this server.")
        sys.exit(1)
    print("PASSED: tools match the approved set.")


if __name__ == "__main__":
    asyncio.run(main())
