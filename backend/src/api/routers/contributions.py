from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from ..schemas import ContributionCreate, ContributionResponse
from ...scoring.scoring_engine import ScoringEngine
from ...wallet_registry.database import get_db

router = APIRouter()
scoring_engine = ScoringEngine()


@router.post("/", response_model=ContributionResponse)
async def record_contribution(
    contribution: ContributionCreate,
    db: Session = Depends(get_db)
):
    """Record a new contribution."""
    try:
        result = scoring_engine.record_contribution(
            contributor_id=contribution.contributor_id,
            activity_type=contribution.activity_type,
            description=contribution.description,
            extra_data=contribution.extra_data,
            custom_points=contribution.custom_points
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[ContributionResponse])
async def get_contributions(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    activity_type: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Get contributions within a time period."""
    if not end_date:
        end_date = datetime.utcnow()
    if not start_date:
        start_date = datetime(2020, 1, 1)  # Default to very old date
    
    contributions = scoring_engine.get_period_contributions(
        start_date=start_date,
        end_date=end_date,
        activity_type=activity_type
    )
    
    # Apply limit
    contributions = contributions[:limit]
    
    return contributions


@router.get("/statistics")
async def get_contribution_statistics(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    db: Session = Depends(get_db)
):
    """Get contribution statistics."""
    stats = scoring_engine.get_contribution_statistics(
        start_date=start_date,
        end_date=end_date
    )
    return stats


@router.get("/activity-types")
async def get_activity_types():
    """Get available activity types and their point values."""
    return scoring_engine.scoring_weights