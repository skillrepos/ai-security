# hardened_client.py  –  Lab 5: Defense in Depth
# Tests the hardened MCP server's security controls.

import asyncio
import httpx
from fastmcp import Client

AUTH_SERVER   = "http://127.0.0.1:9000/token"
# No trailing slash: the server redirects /mcp/ to /mcp, and a redirected
# call would pass through the security checks (and the audit log) twice.
MCP_ENDPOINT  = "http://127.0.0.1:8000/mcp"
RAW_ENDPOINT  = MCP_ENDPOINT   # used for the raw HTTP requests in Scenarios 3-4
# Streamable HTTP requires the client to accept both content types.
RAW_HEADERS   = {"Content-Type": "application/json",
                 "Accept": "application/json, text/event-stream"}
CALL_TIMEOUT  = 5.0  # Timeout for tool calls (FastMCP client can hang)


async def get_token() -> str:
    """Obtain a JWT from the authorization server."""
    async with httpx.AsyncClient() as h:
        r = await h.post(AUTH_SERVER, data={
            "username": "demo-client",
            "password": "demopass"
        })
        r.raise_for_status()
        return r.json()["access_token"]


async def main():
    token = await get_token()
    print("Token acquired from auth server.\n")

    print("=" * 50)
    print("Lab 5: Defense in Depth - Security Controls Demo")
    print("=" * 50)

    # Scenarios 1 and 2 share one connection. None of these calls should be
    # refused, so one connection is enough for both.
    try:
        async with Client(MCP_ENDPOINT, auth=token) as c:
            # ── Scenario 1: Normal tool call ──
            print("\n" + "=" * 50)
            print("=" * 50)
            tools = await c.list_tools()
            print(f"Available tools: {[t.name for t in tools]}")

            try:
            except asyncio.TimeoutError:
                print("add(3, 4) -> TIMEOUT")

            print("\n" + "=" * 50)
            print("Scenario 2: Customer Lookup (Output Sanitization)")
            print("=" * 50)
            try:
            except asyncio.TimeoutError:
                print("Customer lookup -> TIMEOUT")

    except httpx.HTTPStatusError as e:
        # If the server refuses a call (429 or 403), the error can show up when
        # the connection closes at the end of the "async with" block, so it is
        # caught here.
        if e.response.status_code == 429:
            print(f"\n⚠️  Rate limit hit. The server limits requests to prevent abuse.")
            print("This is expected behavior - the defense is working!")
        elif e.response.status_code != 403:
            raise
    except Exception as e:
        print(f"Error: {e}")

    # ── Scenario 3: Rate limiting test (raw HTTP) ──
            status = "OK" if r.status_code == 200 else f"BLOCKED ({r.status_code})"
            print(f"  Request {i+1}: {status}")

    print("\n" + "=" * 50)
    print("Scenario 4: Input Validation (dangerous input)")
    print("=" * 50)
    async with httpx.AsyncClient(follow_redirects=True) as h:
        headers = {"Authorization": f"Bearer {raw_token}", **RAW_HEADERS}
        if r.status_code == 400:
            print(f"  Server says: {r.json().get('detail', '')}")

        print(f"  SQL injection attempt: status {r.status_code}")
        if r.status_code == 400:
            print(f"  Server says: {r.json().get('detail', '')}")


    # ── Scenario 5: View audit log (after the attacks) ──
    print("\n" + "=" * 50)
    print("Scenario 5: Audit Log")
    print("=" * 50)
    async with Client(MCP_ENDPOINT, auth=token) as c:
        try:
            result = await asyncio.wait_for(
                c.call_tool("get_audit_log", {"count": 12}),
                timeout=CALL_TIMEOUT
            )
            print(f"Recent audit entries:\n{result.data}")
        except asyncio.TimeoutError:
            print("get_audit_log -> TIMEOUT")

    print("\n" + "=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
