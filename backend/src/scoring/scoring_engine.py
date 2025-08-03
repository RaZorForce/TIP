from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from sqlalchemy import func

from ..wallet_registry.models import Contributor, Contribution
from ..wallet_registry.database import get_db_context
from ..config.settings import settings


class ScoringEngine:
    def __init__(self):
        self.scoring_weights = settings.scoring_weights
    
    def record_contribution(
        self,
        contributor_id: int,
        activity_type: str,
        description: str,
        extra_data: Optional[Dict[str, Any]] = None,
        custom_points: Optional[int] = None
    ) -> Contribution:
        """Record a new contribution and update contributor points."""
        if activity_type not in self.scoring_weights and custom_points is None:
            raise ValueError(
                f"Unknown activity type: {activity_type}. "
                f"Valid types: {list(self.scoring_weights.keys())}"
            )
        
        points = custom_points or self.scoring_weights.get(activity_type, 0)
        
        with get_db_context() as db:
            # Verify contributor exists
            contributor = db.query(Contributor).filter(
                Contributor.id == contributor_id
            ).first()
            
            if not contributor:
                raise ValueError(f"Contributor {contributor_id} not found")
            
            if not contributor.is_active:
                raise ValueError(f"Contributor {contributor_id} is not active")
            
            # Create contribution record
            contribution = Contribution(
                contributor_id=contributor_id,
                activity_type=activity_type,
                description=description,
                points=points,
                extra_data=extra_data or {}
            )
            db.add(contribution)
            
            # Update contributor total points
            contributor.total_points += points
            
            db.commit()
            db.refresh(contribution)
            return contribution
    
    def get_period_contributions(
        self,
        start_date: datetime,
        end_date: datetime,
        activity_type: Optional[str] = None
    ) -> List[Contribution]:
        """Get all contributions within a time period."""
        with get_db_context() as db:
            query = db.query(Contribution).filter(
                Contribution.created_at >= start_date,
                Contribution.created_at <= end_date
            )
            
            if activity_type:
                query = query.filter(Contribution.activity_type == activity_type)
            
            return query.all()
    
    def get_leaderboard(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get contributor leaderboard for a time period."""
        with get_db_context() as db:
            # Base query for contributions with contributor info
            query = db.query(
                Contributor.id,
                Contributor.username,
                Contributor.wallet_address,
                func.sum(Contribution.points).label('period_points'),
                func.count(Contribution.id).label('contribution_count')
            ).join(
                Contribution,
                Contributor.id == Contribution.contributor_id
            ).filter(
                Contributor.is_active == True
            )
            
            # Apply date filters if provided
            if start_date:
                query = query.filter(Contribution.created_at >= start_date)
            if end_date:
                query = query.filter(Contribution.created_at <= end_date)
            
            # Group by contributor and order by points
            results = query.group_by(
                Contributor.id,
                Contributor.username,
                Contributor.wallet_address
            ).order_by(
                func.sum(Contribution.points).desc()
            ).limit(limit).all()
            
            return [
                {
                    'contributor_id': r.id,
                    'username': r.username,
                    'wallet_address': r.wallet_address,
                    'period_points': r.period_points,
                    'contribution_count': r.contribution_count,
                    'rank': idx + 1
                }
                for idx, r in enumerate(results)
            ]
    
    def calculate_distribution_allocations(
        self,
        total_tokens: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        min_points: int = 1
    ) -> Dict[str, Any]:
        """Calculate token distribution based on points earned."""
        leaderboard = self.get_leaderboard(start_date, end_date, limit=10000)
        
        # Filter by minimum points
        eligible_contributors = [
            c for c in leaderboard 
            if c['period_points'] >= min_points
        ]
        
        if not eligible_contributors:
            return {
                'total_points': 0,
                'total_tokens': total_tokens,
                'tokens_per_point': 0,
                'allocations': []
            }
        
        # Calculate total points
        total_points = sum(c['period_points'] for c in eligible_contributors)
        
        # Calculate tokens per point
        tokens_per_point = total_tokens / total_points if total_points > 0 else 0
        
        # Calculate individual allocations
        allocations = []
        allocated_tokens = 0
        
        for contributor in eligible_contributors:
            tokens = int(contributor['period_points'] * tokens_per_point)
            allocated_tokens += tokens
            
            allocations.append({
                'contributor_id': contributor['contributor_id'],
                'username': contributor['username'],
                'wallet_address': contributor['wallet_address'],
                'points': contributor['period_points'],
                'tokens': tokens,
                'percentage': (contributor['period_points'] / total_points) * 100
            })
        
        # Handle rounding errors by giving remainder to top contributor
        remainder = total_tokens - allocated_tokens
        if remainder > 0 and allocations:
            allocations[0]['tokens'] += remainder
        
        return {
            'total_points': total_points,
            'total_tokens': total_tokens,
            'tokens_per_point': tokens_per_point,
            'eligible_contributors': len(eligible_contributors),
            'allocations': allocations
        }
    
    def get_contribution_statistics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get overall contribution statistics."""
        with get_db_context() as db:
            query = db.query(Contribution)
            
            if start_date:
                query = query.filter(Contribution.created_at >= start_date)
            if end_date:
                query = query.filter(Contribution.created_at <= end_date)
            
            # Get activity type breakdown
            activity_stats = db.query(
                Contribution.activity_type,
                func.count(Contribution.id).label('count'),
                func.sum(Contribution.points).label('total_points'),
                func.avg(Contribution.points).label('avg_points')
            )
            
            if start_date:
                activity_stats = activity_stats.filter(
                    Contribution.created_at >= start_date
                )
            if end_date:
                activity_stats = activity_stats.filter(
                    Contribution.created_at <= end_date
                )
            
            activity_breakdown = activity_stats.group_by(
                Contribution.activity_type
            ).all()
            
            # Get overall stats
            total_contributions = query.count()
            total_points = db.query(
                func.sum(Contribution.points)
            ).scalar() or 0
            
            unique_contributors = db.query(
                func.count(func.distinct(Contribution.contributor_id))
            ).scalar() or 0
            
            return {
                'total_contributions': total_contributions,
                'total_points': total_points,
                'unique_contributors': unique_contributors,
                'activity_breakdown': [
                    {
                        'activity_type': a.activity_type,
                        'count': a.count,
                        'total_points': a.total_points or 0,
                        'average_points': float(a.avg_points or 0)
                    }
                    for a in activity_breakdown
                ]
            }