import asyncio
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from decimal import Decimal
from solders.pubkey import Pubkey
import logging

from ..token_manager.spl_token import TokenManager
from ..token_manager.utils import get_admin_keypair
from ..wallet_registry.models import (
    RevenueEvent, TokenRedemption, TokenVault, ContributorTokenBalance,
    Contributor, Project
)
from ..wallet_registry.database import get_db_context
from ..config.settings import settings

logger = logging.getLogger(__name__)


class RevenueDistributor:
    """Handles revenue events and token redemptions for the TIP system."""
    
    def __init__(self):
        self.admin_keypair = get_admin_keypair()
    
    def create_revenue_event(
        self,
        project_id: int,
        event_type: str,
        total_revenue: Decimal,
        contributor_allocation_percentage: float,
        currency: str = "USD",
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new revenue event and calculate token values."""
        
        with get_db_context() as db:
            # Get current token supply and distribution data
            vault = db.query(TokenVault).first()
            if not vault:
                raise ValueError("Token vault not initialized")
            
            # Calculate contributor pool amount
            contributor_pool_amount = total_revenue * Decimal(contributor_allocation_percentage / 100)
            
            # Get total distributed tokens to calculate value per token
            total_distributed_tokens = vault.tokens_distributed
            if total_distributed_tokens == 0:
                raise ValueError("No tokens have been distributed yet")
            
            # Calculate value per token for this revenue event
            tokens_per_dollar = float(total_distributed_tokens / contributor_pool_amount)
            
            # Create revenue event
            revenue_event = RevenueEvent(
                project_id=project_id,
                event_type=event_type,
                total_revenue=total_revenue,
                contributor_allocation_percentage=contributor_allocation_percentage,
                contributor_pool_amount=contributor_pool_amount,
                currency=currency,
                description=description,
                total_tokens_at_snapshot=total_distributed_tokens,
                tokens_per_dollar=tokens_per_dollar,
                snapshot_date=datetime.utcnow(),
                status="pending"
            )
            
            db.add(revenue_event)
            db.commit()
            db.refresh(revenue_event)
            
            # Update vault with new revenue allocation
            vault_share = contributor_pool_amount * Decimal(vault.tokens_in_vault / total_distributed_tokens)
            vault.total_revenue_allocated += vault_share
            vault.vault_value_per_token = float(vault.total_revenue_allocated / vault.tokens_in_vault) if vault.tokens_in_vault > 0 else 0
            
            # Update all contributor token balances with new unrealized values
            self._update_contributor_values(db, revenue_event.id)
            
            db.commit()
            
            return {
                "revenue_event_id": revenue_event.id,
                "contributor_pool_amount": float(contributor_pool_amount),
                "tokens_per_dollar": tokens_per_dollar,
                "total_distributed_tokens": total_distributed_tokens,
                "vault_share": float(vault_share)
            }
    
    def _update_contributor_values(self, db, revenue_event_id: int):
        """Update unrealized token values for all contributors after a revenue event."""
        revenue_event = db.query(RevenueEvent).filter(RevenueEvent.id == revenue_event_id).first()
        if not revenue_event:
            return
        
        # Get all contributors with token balances
        contributors = db.query(Contributor).filter(Contributor.total_tokens_received > 0).all()
        
        for contributor in contributors:
            # Get or create token balance record
            balance = db.query(ContributorTokenBalance).filter(
                ContributorTokenBalance.contributor_id == contributor.id
            ).first()
            
            if not balance:
                balance = ContributorTokenBalance(
                    contributor_id=contributor.id,
                    tokens_earned=contributor.total_tokens_received,
                    tokens_available=contributor.total_tokens_received
                )
                db.add(balance)
            
            # Calculate new unrealized value
            if balance.tokens_available > 0:
                value_per_token = float(revenue_event.contributor_pool_amount / revenue_event.total_tokens_at_snapshot)
                balance.unrealized_value = Decimal(balance.tokens_available * value_per_token)
            
            balance.last_updated = datetime.utcnow()
    
    def calculate_redemption_amount(
        self,
        contributor_id: int,
        tokens_to_redeem: int,
        revenue_event_id: int
    ) -> Tuple[Decimal, int]:
        """Calculate the payout amount for a token redemption."""
        
        with get_db_context() as db:
            revenue_event = db.query(RevenueEvent).filter(
                RevenueEvent.id == revenue_event_id
            ).first()
            
            if not revenue_event:
                raise ValueError(f"Revenue event {revenue_event_id} not found")
            
            if revenue_event.status != "pending":
                raise ValueError("Revenue event is not available for redemptions")
            
            # Get contributor's current token balance
            balance = db.query(ContributorTokenBalance).filter(
                ContributorTokenBalance.contributor_id == contributor_id
            ).first()
            
            if not balance or balance.tokens_available < tokens_to_redeem:
                raise ValueError("Insufficient token balance")
            
            # Calculate payout amount
            value_per_token = float(revenue_event.contributor_pool_amount / revenue_event.total_tokens_at_snapshot)
            payout_amount = Decimal(tokens_to_redeem * value_per_token)
            
            tokens_remaining = balance.tokens_available - tokens_to_redeem
            
            return payout_amount, tokens_remaining
    
    def create_redemption_request(
        self,
        contributor_id: int,
        revenue_event_id: int,
        tokens_to_redeem: int,
        payout_currency: str = "USDC"
    ) -> Dict[str, Any]:
        """Create a token redemption request."""
        
        payout_amount, tokens_remaining = self.calculate_redemption_amount(
            contributor_id, tokens_to_redeem, revenue_event_id
        )
        
        with get_db_context() as db:
            # Get contributor wallet address
            contributor = db.query(Contributor).filter(Contributor.id == contributor_id).first()
            if not contributor:
                raise ValueError(f"Contributor {contributor_id} not found")
            
            # Create redemption record
            redemption = TokenRedemption(
                revenue_event_id=revenue_event_id,
                contributor_id=contributor_id,
                tokens_redeemed=tokens_to_redeem,
                tokens_remaining=tokens_remaining,
                payout_amount=payout_amount,
                payout_currency=payout_currency,
                wallet_address=contributor.wallet_address,
                status="pending"
            )
            
            db.add(redemption)
            db.commit()
            db.refresh(redemption)
            
            return {
                "redemption_id": redemption.id,
                "tokens_redeemed": tokens_to_redeem,
                "tokens_remaining": tokens_remaining,
                "payout_amount": float(payout_amount),
                "payout_currency": payout_currency,
                "status": "pending"
            }
    
    async def process_redemption(self, redemption_id: int) -> Dict[str, Any]:
        """Process a redemption by sending the payout and burning tokens."""
        
        with get_db_context() as db:
            redemption = db.query(TokenRedemption).filter(
                TokenRedemption.id == redemption_id
            ).first()
            
            if not redemption:
                raise ValueError(f"Redemption {redemption_id} not found")
            
            if redemption.status != "pending":
                raise ValueError("Redemption is not in pending status")
            
            # Update redemption status
            redemption.status = "processing"
            db.commit()
        
        try:
            # For now, we'll simulate the payout process
            # In a real implementation, you would:
            # 1. Convert USD amount to SOL/USDC based on current rates
            # 2. Send the payout to the contributor's wallet
            # 3. Thaw their token account temporarily
            # 4. Transfer tokens to a burn address or admin account
            # 5. Freeze the account again
            
            # Simulate payout transaction
            await asyncio.sleep(1)  # Simulate blockchain delay
            mock_transaction_signature = f"mock_tx_{redemption_id}_{int(datetime.utcnow().timestamp())}"
            
            # Update database records
            with get_db_context() as db:
                redemption = db.query(TokenRedemption).filter(
                    TokenRedemption.id == redemption_id
                ).first()
                
                # Update redemption
                redemption.transaction_signature = mock_transaction_signature
                redemption.status = "completed"
                redemption.processed_at = datetime.utcnow()
                
                # Update contributor token balance
                balance = db.query(ContributorTokenBalance).filter(
                    ContributorTokenBalance.contributor_id == redemption.contributor_id
                ).first()
                
                if balance:
                    balance.tokens_redeemed += redemption.tokens_redeemed
                    balance.tokens_available = redemption.tokens_remaining
                    balance.total_payouts_received += redemption.payout_amount
                    
                    # Recalculate unrealized value
                    if balance.tokens_available > 0:
                        revenue_event = db.query(RevenueEvent).filter(
                            RevenueEvent.id == redemption.revenue_event_id
                        ).first()
                        value_per_token = float(revenue_event.contributor_pool_amount / revenue_event.total_tokens_at_snapshot)
                        balance.unrealized_value = Decimal(balance.tokens_available * value_per_token)
                    else:
                        balance.unrealized_value = Decimal(0)
                    
                    balance.last_updated = datetime.utcnow()
                
                db.commit()
            
            logger.info(
                f"Processed redemption {redemption_id}: "
                f"{redemption.tokens_redeemed} tokens -> ${redemption.payout_amount} {redemption.payout_currency}"
            )
            
            return {
                "redemption_id": redemption_id,
                "status": "completed",
                "transaction_signature": mock_transaction_signature,
                "payout_amount": float(redemption.payout_amount),
                "tokens_redeemed": redemption.tokens_redeemed
            }
            
        except Exception as e:
            # Handle failure
            with get_db_context() as db:
                redemption = db.query(TokenRedemption).filter(
                    TokenRedemption.id == redemption_id
                ).first()
                redemption.status = "failed"
                redemption.error_message = str(e)
                db.commit()
            
            logger.error(f"Failed to process redemption {redemption_id}: {e}")
            raise e
    
    def get_contributor_portfolio(self, contributor_id: int) -> Dict[str, Any]:
        """Get a contributor's complete token portfolio and value."""
        
        with get_db_context() as db:
            contributor = db.query(Contributor).filter(Contributor.id == contributor_id).first()
            if not contributor:
                raise ValueError(f"Contributor {contributor_id} not found")
            
            balance = db.query(ContributorTokenBalance).filter(
                ContributorTokenBalance.contributor_id == contributor_id
            ).first()
            
            # Get redemption history
            redemptions = db.query(TokenRedemption).filter(
                TokenRedemption.contributor_id == contributor_id
            ).order_by(TokenRedemption.created_at.desc()).all()
            
            # Get available revenue events for redemption
            available_events = db.query(RevenueEvent).filter(
                RevenueEvent.status == "pending"
            ).all()
            
            return {
                "contributor": {
                    "id": contributor.id,
                    "username": contributor.username,
                    "wallet_address": contributor.wallet_address
                },
                "token_balance": {
                    "tokens_earned": balance.tokens_earned if balance else 0,
                    "tokens_available": balance.tokens_available if balance else 0,
                    "tokens_redeemed": balance.tokens_redeemed if balance else 0,
                    "unrealized_value": float(balance.unrealized_value) if balance else 0,
                    "total_payouts_received": float(balance.total_payouts_received) if balance else 0
                },
                "redemption_history": [
                    {
                        "id": r.id,
                        "revenue_event_id": r.revenue_event_id,
                        "tokens_redeemed": r.tokens_redeemed,
                        "payout_amount": float(r.payout_amount),
                        "payout_currency": r.payout_currency,
                        "status": r.status,
                        "created_at": r.created_at.isoformat(),
                        "processed_at": r.processed_at.isoformat() if r.processed_at else None
                    }
                    for r in redemptions
                ],
                "available_revenue_events": [
                    {
                        "id": e.id,
                        "project_id": e.project_id,
                        "event_type": e.event_type,
                        "contributor_pool_amount": float(e.contributor_pool_amount),
                        "tokens_per_dollar": e.tokens_per_dollar,
                        "snapshot_date": e.snapshot_date.isoformat()
                    }
                    for e in available_events
                ]
            }
    
    def initialize_vault(self, total_tokens_minted: int) -> Dict[str, Any]:
        """Initialize the token vault with the total minted supply."""
        
        with get_db_context() as db:
            # Check if vault already exists
            existing_vault = db.query(TokenVault).first()
            if existing_vault:
                raise ValueError("Token vault already initialized")
            
            vault = TokenVault(
                total_tokens_minted=total_tokens_minted,
                tokens_distributed=0,
                tokens_in_vault=total_tokens_minted,
                total_revenue_allocated=Decimal(0),
                vault_value_per_token=0
            )
            
            db.add(vault)
            db.commit()
            db.refresh(vault)
            
            return {
                "vault_id": vault.id,
                "total_tokens_minted": total_tokens_minted,
                "tokens_in_vault": total_tokens_minted,
                "status": "initialized"
            }
    
    def update_vault_after_distribution(self, tokens_distributed: int):
        """Update vault state after tokens are distributed to contributors."""
        
        with get_db_context() as db:
            vault = db.query(TokenVault).first()
            if not vault:
                raise ValueError("Token vault not initialized")
            
            vault.tokens_distributed += tokens_distributed
            vault.tokens_in_vault -= tokens_distributed
            vault.last_updated = datetime.utcnow()
            
            db.commit()