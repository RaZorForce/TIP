import asyncio
from typing import Optional, Tuple
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.transaction import Transaction
from solana.rpc.types import TokenAccountOpts
from solders.compute_budget import set_compute_unit_price
from solders.instruction import Instruction
from solders.system_program import ID as SYSTEM_PROGRAM_ID
from spl.token.async_client import AsyncToken
from spl.token.constants import TOKEN_PROGRAM_ID
from spl.token.instructions import (
    create_associated_token_account,
    get_associated_token_address,
    transfer_checked,
    mint_to_checked,
    freeze_account,
    thaw_account,
    MintToCheckedParams,
    TransferCheckedParams,
    FreezeAccountParams,
    ThawAccountParams
)
import spl.token.instructions as spl_token

from ..config.settings import settings


class TokenManager:
    def __init__(self, admin_keypair: Keypair):
        self.client = AsyncClient(settings.solana_rpc_url)
        self.admin_keypair = admin_keypair
        self.token_mint: Optional[Pubkey] = None
        if settings.token_mint_address:
            self.token_mint = Pubkey(settings.token_mint_address)
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.close()
    
    async def create_token(
        self,
        decimals: int = 9,
        freeze_authority: Optional[Pubkey] = None
    ) -> Tuple[Pubkey, str]:
        """Create a new SPL token mint with freeze authority for non-transferable tokens."""
        mint_keypair = Keypair()
        
        # Use admin as freeze authority if not specified (for non-transferable tokens)
        if freeze_authority is None:
            freeze_authority = self.admin_keypair.pubkey()
        
        # Create mint account
        token = await AsyncToken.create_mint(
            self.client,
            self.admin_keypair,
            self.admin_keypair.pubkey(),
            decimals,
            TOKEN_PROGRAM_ID,
            freeze_authority,
            mint_keypair,
        )
        
        self.token_mint = token.pubkey
        return token.pubkey, str(token.pubkey)
    
    async def get_or_create_associated_token_account(
        self,
        owner: Pubkey
    ) -> Pubkey:
        """Get or create an associated token account for a wallet."""
        if not self.token_mint:
            raise ValueError("Token mint not set")
        
        ata = get_associated_token_address(owner, self.token_mint)
        
        # Check if account exists
        try:
            await self.client.get_account_info(ata, commitment=Confirmed)
            return ata
        except:
            # Create associated token account
            ix = create_associated_token_account(
                payer=self.admin_keypair.pubkey(),
                owner=owner,
                mint=self.token_mint
            )
            
            transaction = Transaction()
            transaction.add(set_compute_unit_price(5000))
            transaction.add(ix)
            
            response = await self.client.send_transaction(
                transaction,
                self.admin_keypair,
                opts={"skip_confirmation": False, "preflight_commitment": Confirmed}
            )
            
            return ata
    
    async def mint_tokens(
        self,
        destination: Pubkey,
        amount: int
    ) -> str:
        """Mint tokens to a wallet."""
        if not self.token_mint:
            raise ValueError("Token mint not set")
        
        # Ensure destination has token account
        token_account = await self.get_or_create_associated_token_account(destination)
        
        # Create mint instruction
        ix = mint_to_checked(
            MintToCheckedParams(
                program_id=TOKEN_PROGRAM_ID,
                mint=self.token_mint,
                dest=token_account,
                mint_authority=self.admin_keypair.pubkey(),
                amount=amount,
                decimals=settings.token_decimals
            )
        )
        
        transaction = Transaction()
        transaction.add(set_compute_unit_price(5000))
        transaction.add(ix)
        
        response = await self.client.send_transaction(
            transaction,
            self.admin_keypair,
            opts={"skip_confirmation": False, "preflight_commitment": Confirmed}
        )
        
        return str(response.value)
    
    async def transfer_tokens(
        self,
        sender_keypair: Keypair,
        destination: Pubkey,
        amount: int
    ) -> str:
        """Transfer tokens from one wallet to another."""
        if not self.token_mint:
            raise ValueError("Token mint not set")
        
        # Get token accounts
        source_ata = get_associated_token_address(
            sender_keypair.pubkey(),
            self.token_mint
        )
        dest_ata = await self.get_or_create_associated_token_account(destination)
        
        # Create transfer instruction
        ix = transfer_checked(
            TransferCheckedParams(
                program_id=TOKEN_PROGRAM_ID,
                source=source_ata,
                mint=self.token_mint,
                dest=dest_ata,
                owner=sender_keypair.pubkey(),
                amount=amount,
                decimals=settings.token_decimals
            )
        )
        
        transaction = Transaction()
        transaction.add(set_compute_unit_price(5000))
        transaction.add(ix)
        
        response = await self.client.send_transaction(
            transaction,
            sender_keypair,
            opts={"skip_confirmation": False, "preflight_commitment": Confirmed}
        )
        
        return str(response.value)
    
    async def get_token_balance(self, wallet: Pubkey) -> int:
        """Get token balance for a wallet."""
        if not self.token_mint:
            raise ValueError("Token mint not set")
        
        try:
            response = await self.client.get_token_accounts_by_owner(
                wallet,
                TokenAccountOpts(mint=self.token_mint),
                commitment=Confirmed
            )
            
            if response.value:
                account = response.value[0]
                balance_info = await self.client.get_token_account_balance(
                    account.pubkey,
                    commitment=Confirmed
                )
                return int(balance_info.value.amount)
            
            return 0
        except:
            return 0
    
    async def get_token_supply(self) -> int:
        """Get total token supply."""
        if not self.token_mint:
            raise ValueError("Token mint not set")
        
        response = await self.client.get_token_supply(
            self.token_mint,
            commitment=Confirmed
        )
        
        return int(response.value.amount)
    
    async def freeze_token_account(self, account: Pubkey) -> str:
        """Freeze a token account to prevent transfers (make non-transferable)."""
        if not self.token_mint:
            raise ValueError("Token mint not set")
        
        ix = freeze_account(
            FreezeAccountParams(
                program_id=TOKEN_PROGRAM_ID,
                account=account,
                mint=self.token_mint,
                authority=self.admin_keypair.pubkey()
            )
        )
        
        transaction = Transaction()
        transaction.add(set_compute_unit_price(5000))
        transaction.add(ix)
        
        response = await self.client.send_transaction(
            transaction,
            self.admin_keypair,
            opts={"skip_confirmation": False, "preflight_commitment": Confirmed}
        )
        
        return str(response.value)
    
    async def thaw_token_account(self, account: Pubkey) -> str:
        """Thaw a token account to allow transfers (temporary for redemptions)."""
        if not self.token_mint:
            raise ValueError("Token mint not set")
        
        ix = thaw_account(
            ThawAccountParams(
                program_id=TOKEN_PROGRAM_ID,
                account=account,
                mint=self.token_mint,
                authority=self.admin_keypair.pubkey()
            )
        )
        
        transaction = Transaction()
        transaction.add(set_compute_unit_price(5000))
        transaction.add(ix)
        
        response = await self.client.send_transaction(
            transaction,
            self.admin_keypair,
            opts={"skip_confirmation": False, "preflight_commitment": Confirmed}
        )
        
        return str(response.value)
    
    async def mint_and_freeze_tokens(
        self,
        destination: Pubkey,
        amount: int,
        freeze_after_mint: bool = True
    ) -> str:
        """Mint tokens to a wallet and optionally freeze the account to make them non-transferable."""
        if not self.token_mint:
            raise ValueError("Token mint not set")
        
        # Ensure destination has token account
        token_account = await self.get_or_create_associated_token_account(destination)
        
        # Create mint instruction
        mint_ix = mint_to_checked(
            MintToCheckedParams(
                program_id=TOKEN_PROGRAM_ID,
                mint=self.token_mint,
                dest=token_account,
                mint_authority=self.admin_keypair.pubkey(),
                amount=amount,
                decimals=settings.token_decimals
            )
        )
        
        transaction = Transaction()
        transaction.add(set_compute_unit_price(5000))
        transaction.add(mint_ix)
        
        # Optionally freeze the account after minting to prevent transfers
        if freeze_after_mint:
            freeze_ix = freeze_account(
                FreezeAccountParams(
                    program_id=TOKEN_PROGRAM_ID,
                    account=token_account,
                    mint=self.token_mint,
                    authority=self.admin_keypair.pubkey()
                )
            )
            transaction.add(freeze_ix)
        
        response = await self.client.send_transaction(
            transaction,
            self.admin_keypair,
            opts={"skip_confirmation": False, "preflight_commitment": Confirmed}
        )
        
        return str(response.value)