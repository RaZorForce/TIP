import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from solders.pubkey import Pubkey
import logging

from ..token_manager.spl_token import TokenManager
from ..token_manager.utils import get_admin_keypair
from ..wallet_registry.models import Distribution, DistributionDetail, ContributorTokenBalance
from ..wallet_registry.database import get_db_context
from ..scoring.scoring_engine import ScoringEngine
from ..config.settings import settings

logger = logging.getLogger(__name__)


class TokenDistributor:
    def __init__(self):
        self.scoring_engine = ScoringEngine()
        self.admin_keypair = get_admin_keypair()
    
    async def execute_distribution(
        self,
        dry_run: bool = False,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Execute a token distribution cycle."""
        # Default to last distribution period if dates not provided
        if not end_date:
            end_date = datetime.utcnow()
        if not start_date:
            start_date = end_date - timedelta(days=settings.distribution_frequency_days)
        
        # Calculate token allocation for the period
        total_tokens = int(
            settings.total_supply * 
            settings.contributor_allocation_percentage / 100 * 
            10**settings.token_decimals / 
            (365 / settings.distribution_frequency_days)  # Annual allocation divided by cycles
        )
        
        allocations = self.scoring_engine.calculate_distribution_allocations(
            total_tokens=total_tokens,
            start_date=start_date,
            end_date=end_date,
            min_points=1
        )
        
        if dry_run:
            return {
                'dry_run': True,
                'period': {
                    'start': start_date.isoformat(),
                    'end': end_date.isoformat()
                },
                'allocations': allocations
            }
        
        # Create distribution record
        with get_db_context() as db:
            distribution = Distribution(
                distribution_date=end_date,
                total_points=allocations['total_points'],
                total_tokens=allocations['total_tokens'],
                tokens_per_point=allocations['tokens_per_point'],
                status='processing'
            )
            db.add(distribution)
            db.commit()
            db.refresh(distribution)
            distribution_id = distribution.id
        
        # Execute token transfers
        results = await self._process_distribution(
            distribution_id=distribution_id,
            allocations=allocations['allocations']
        )
        
        # Update distribution status and vault
        with get_db_context() as db:
            distribution = db.query(Distribution).filter(
                Distribution.id == distribution_id
            ).first()
            
            if results['failed_count'] == 0:
                distribution.status = 'completed'
            else:
                distribution.status = 'partial'
            
            distribution.completed_at = datetime.utcnow()
            distribution.transaction_signatures = results['signatures']
            
            # Update vault after successful distribution
            if results['tokens_distributed'] > 0:
                from ..revenue.revenue_distributor import RevenueDistributor
                revenue_distributor = RevenueDistributor()
                revenue_distributor.update_vault_after_distribution(results['tokens_distributed'])
            
            db.commit()
        
        return {
            'distribution_id': distribution_id,
            'period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            },
            'summary': {
                'total_recipients': results['total_count'],
                'successful': results['success_count'],
                'failed': results['failed_count'],
                'total_tokens_distributed': results['tokens_distributed']
            },
            'allocations': allocations
        }
    
    async def _process_distribution(
        self,
        distribution_id: int,
        allocations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Process individual token transfers for a distribution."""
        results = {
            'total_count': len(allocations),
            'success_count': 0,
            'failed_count': 0,
            'tokens_distributed': 0,
            'signatures': []
        }
        
        async with TokenManager(self.admin_keypair) as token_manager:
            # Process transfers in batches to avoid rate limits
            batch_size = 5
            for i in range(0, len(allocations), batch_size):
                batch = allocations[i:i + batch_size]
                
                # Create tasks for concurrent processing
                tasks = []
                for allocation in batch:
                    task = self._send_tokens(
                        token_manager=token_manager,
                        distribution_id=distribution_id,
                        allocation=allocation
                    )
                    tasks.append(task)
                
                # Execute batch
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Process results
                for allocation, result in zip(batch, batch_results):
                    if isinstance(result, Exception):
                        results['failed_count'] += 1
                        logger.error(
                            f"Failed to send tokens to {allocation['username']}: {result}"
                        )
                    else:
                        results['success_count'] += 1
                        results['tokens_distributed'] += allocation['tokens']
                        if result:
                            results['signatures'].append(result)
                
                # Small delay between batches
                await asyncio.sleep(1)
        
        return results
    
    async def _send_tokens(
        self,
        token_manager: TokenManager,
        distribution_id: int,
        allocation: Dict[str, Any]
    ) -> Optional[str]:
        """Send tokens to a single contributor."""
        with get_db_context() as db:
            # Create distribution detail record
            detail = DistributionDetail(
                distribution_id=distribution_id,
                contributor_id=allocation['contributor_id'],
                points=allocation['points'],
                tokens=allocation['tokens'],
                wallet_address=allocation['wallet_address'],
                status='pending'
            )
            db.add(detail)
            db.commit()
            db.refresh(detail)
            detail_id = detail.id
        
        try:
            # Execute token transfer using new mint_and_freeze method for non-transferable tokens
            destination = Pubkey(allocation['wallet_address'])
            signature = await token_manager.mint_and_freeze_tokens(
                destination=destination,
                amount=allocation['tokens'],
                freeze_after_mint=True  # Make tokens non-transferable
            )
            
            # Update detail record with success
            with get_db_context() as db:
                detail = db.query(DistributionDetail).filter(
                    DistributionDetail.id == detail_id
                ).first()
                detail.transaction_signature = signature
                detail.status = 'sent'
                detail.sent_at = datetime.utcnow()
                
                # Update contributor total tokens
                from ..wallet_registry.models import Contributor
                contributor = db.query(Contributor).filter(
                    Contributor.id == allocation['contributor_id']
                ).first()
                if contributor:
                    contributor.total_tokens_received += allocation['tokens']
                
                # Update or create contributor token balance record
                balance = db.query(ContributorTokenBalance).filter(
                    ContributorTokenBalance.contributor_id == allocation['contributor_id']
                ).first()
                
                if not balance:
                    balance = ContributorTokenBalance(
                        contributor_id=allocation['contributor_id'],
                        tokens_earned=allocation['tokens'],
                        tokens_available=allocation['tokens']
                    )
                    db.add(balance)
                else:
                    balance.tokens_earned += allocation['tokens']
                    balance.tokens_available += allocation['tokens']
                    balance.last_updated = datetime.utcnow()
                
                db.commit()
            
            logger.info(
                f"Sent {allocation['tokens']} tokens to {allocation['username']} "
                f"({allocation['wallet_address']}): {signature}"
            )
            
            return signature
            
        except Exception as e:
            # Update detail record with failure
            with get_db_context() as db:
                detail = db.query(DistributionDetail).filter(
                    DistributionDetail.id == detail_id
                ).first()
                detail.status = 'failed'
                detail.error_message = str(e)
                db.commit()
            
            raise e
    
    def get_distribution_history(
        self,
        limit: int = 10,
        offset: int = 0
    ) -> List[Distribution]:
        """Get distribution history."""
        with get_db_context() as db:
            return db.query(Distribution).order_by(
                Distribution.distribution_date.desc()
            ).offset(offset).limit(limit).all()
    
    def get_distribution_details(
        self,
        distribution_id: int
    ) -> Dict[str, Any]:
        """Get detailed information about a distribution."""
        with get_db_context() as db:
            distribution = db.query(Distribution).filter(
                Distribution.id == distribution_id
            ).first()
            
            if not distribution:
                raise ValueError(f"Distribution {distribution_id} not found")
            
            details = db.query(DistributionDetail).filter(
                DistributionDetail.distribution_id == distribution_id
            ).all()
            
            return {
                'distribution': distribution,
                'details': details,
                'summary': {
                    'total_recipients': len(details),
                    'successful': len([d for d in details if d.status == 'sent']),
                    'failed': len([d for d in details if d.status == 'failed']),
                    'pending': len([d for d in details if d.status == 'pending'])
                }
            }