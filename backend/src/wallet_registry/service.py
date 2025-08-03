from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
from solders.pubkey import Pubkey

from .models import Contributor, Contribution, Distribution, DistributionDetail
from .database import get_db_context


class WalletRegistry:
    def __init__(self):
        pass
    
    def add_contributor(
        self,
        username: str,
        wallet_address: str,
        github_username: Optional[str] = None,
        discord_id: Optional[str] = None,
        email: Optional[str] = None
    ) -> Contributor:
        """Add a new contributor to the registry."""
        # Validate wallet address (Pubkey constructor expects base58 string)
        try:
            Pubkey.from_string(wallet_address)
        except:
            raise ValueError(f"Invalid Solana wallet address: {wallet_address}")
        
        with get_db_context() as db:
            contributor = Contributor(
                username=username,
                wallet_address=wallet_address,
                github_username=github_username,
                discord_id=discord_id,
                email=email
            )
            db.add(contributor)
            db.commit()
            db.refresh(contributor)
            return contributor
    
    def get_contributor(
        self,
        contributor_id: Optional[int] = None,
        username: Optional[str] = None,
        wallet_address: Optional[str] = None,
        github_username: Optional[str] = None
    ) -> Optional[Contributor]:
        """Get a contributor by various identifiers."""
        with get_db_context() as db:
            query = db.query(Contributor)
            
            if contributor_id:
                return query.filter(Contributor.id == contributor_id).first()
            elif username:
                return query.filter(Contributor.username == username).first()
            elif wallet_address:
                return query.filter(Contributor.wallet_address == wallet_address).first()
            elif github_username:
                return query.filter(Contributor.github_username == github_username).first()
            
            return None
    
    def update_contributor_wallet(
        self,
        contributor_id: int,
        new_wallet_address: str
    ) -> Contributor:
        """Update a contributor's wallet address."""
        # Validate wallet address
        try:
            Pubkey(new_wallet_address)
        except:
            raise ValueError(f"Invalid Solana wallet address: {new_wallet_address}")
        
        with get_db_context() as db:
            contributor = db.query(Contributor).filter(
                Contributor.id == contributor_id
            ).first()
            
            if not contributor:
                raise ValueError(f"Contributor {contributor_id} not found")
            
            contributor.wallet_address = new_wallet_address
            contributor.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(contributor)
            return contributor
    
    def list_contributors(
        self,
        active_only: bool = True,
        offset: int = 0,
        limit: int = 100
    ) -> List[Contributor]:
        """List all contributors."""
        with get_db_context() as db:
            query = db.query(Contributor)
            
            if active_only:
                query = query.filter(Contributor.is_active == True)
            
            return query.offset(offset).limit(limit).all()
    
    def get_contributors_by_points(
        self,
        min_points: int = 0,
        limit: int = 100
    ) -> List[Contributor]:
        """Get contributors sorted by total points."""
        with get_db_context() as db:
            return db.query(Contributor).filter(
                Contributor.total_points >= min_points,
                Contributor.is_active == True
            ).order_by(
                Contributor.total_points.desc()
            ).limit(limit).all()
    
    def deactivate_contributor(self, contributor_id: int) -> Contributor:
        """Deactivate a contributor."""
        with get_db_context() as db:
            contributor = db.query(Contributor).filter(
                Contributor.id == contributor_id
            ).first()
            
            if not contributor:
                raise ValueError(f"Contributor {contributor_id} not found")
            
            contributor.is_active = False
            contributor.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(contributor)
            return contributor
    
    def get_contributor_stats(self, contributor_id: int) -> Dict[str, Any]:
        """Get detailed statistics for a contributor."""
        with get_db_context() as db:
            contributor = db.query(Contributor).filter(
                Contributor.id == contributor_id
            ).first()
            
            if not contributor:
                raise ValueError(f"Contributor {contributor_id} not found")
            
            # Get contribution breakdown
            contributions = db.query(
                Contribution.activity_type,
                func.count(Contribution.id).label('count'),
                func.sum(Contribution.points).label('total_points')
            ).filter(
                Contribution.contributor_id == contributor_id
            ).group_by(
                Contribution.activity_type
            ).all()
            
            contribution_breakdown = {
                c.activity_type: {
                    'count': c.count,
                    'total_points': c.total_points or 0
                }
                for c in contributions
            }
            
            # Get recent contributions
            recent_contributions = db.query(Contribution).filter(
                Contribution.contributor_id == contributor_id
            ).order_by(
                Contribution.created_at.desc()
            ).limit(10).all()
            
            return {
                'contributor': contributor,
                'contribution_breakdown': contribution_breakdown,
                'recent_contributions': recent_contributions,
                'total_points': contributor.total_points,
                'total_tokens_received': contributor.total_tokens_received
            }