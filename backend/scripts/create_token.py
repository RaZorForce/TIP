#!/usr/bin/env python3
"""
Script to create a new SPL token for the incentive program.
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from src.token_manager.spl_token import TokenManager
from src.token_manager.utils import get_admin_keypair
from src.config.settings import settings


async def create_token():
    """Create a new SPL token."""
    print("Creating SPL token on Solana...")
    print(f"Network: {settings.network}")
    print(f"RPC URL: {settings.solana_rpc_url}")
    print(f"Decimals: {settings.token_decimals}")
    print()
    
    try:
        admin_keypair = get_admin_keypair()
        print(f"Admin wallet: {admin_keypair.pubkey()}")
        
        async with TokenManager(admin_keypair) as manager:
            mint_pubkey, mint_address = await manager.create_token(
                decimals=settings.token_decimals
            )
            
            print("\n✅ Token created successfully!")
            print(f"Token mint address: {mint_address}")
            print(f"\nAdd this to your .env file:")
            print(f"TOKEN_MINT_ADDRESS={mint_address}")
            
            # Get initial supply
            supply = await manager.get_token_supply()
            print(f"\nInitial supply: {supply / 10**settings.token_decimals} tokens")
            
    except Exception as e:
        print(f"\n❌ Error creating token: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(create_token())