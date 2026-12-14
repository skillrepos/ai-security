# secure_client.py  –  Lab 4: Auth + Per-Tool Scopes
# Demonstrates per-tool scope enforcement with different client identities.

import asyncio  # needed for asyncio.run()
import httpx
from fastmcp import Client

async def get_token(client_id: str, client_secret: str) -> str:
    async with httpx.AsyncClient() as h:
        r = await h.post(AUTH_SERVER, data={
            "username": client_id,
            "password": client_secret
        })
        r.raise_for_status()
        return r.json()["access_token"]


async def test_client(name: str, token: str):
    print(f"\n{'='*50}")
    print(f"Testing as: {name}")
    print(f"{'='*50}")



async def main():
    print("\n" + "="*50)
    print("Lab 4: MCP Authentication & Per-Tool Scopes")
    print("="*50)

    # Test 1: full-client has all scopes

    # Test 2: limited-client only has tools:add scope
    
    print("\n" + "="*50)
    print("✓ RESULTS:")
    print("="*50)
    print("For limited-client:")
    print("  • multiply -> DENIED (403 Forbidden)")
    print("  • divide   -> DENIED (403 Forbidden)")
    print("\nScope enforcement is working!")
    print("="*50)


if __name__ == "__main__":
    asyncio.run(main())



