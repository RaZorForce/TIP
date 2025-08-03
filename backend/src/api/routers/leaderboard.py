from fastapi import APIRouter, Depends, Query
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from ..schemas import LeaderboardEntry, LeaderboardQuery
from ...scoring.scoring_engine import ScoringEngine
from ...wallet_registry.database import get_db

router = APIRouter()
scoring_engine = ScoringEngine()


@router.get("/", response_model=List[LeaderboardEntry])
async def get_leaderboard(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Get the contributor leaderboard."""
    leaderboard = scoring_engine.get_leaderboard(
        start_date=start_date,
        end_date=end_date,
        limit=limit
    )
    return leaderboard


@router.get("/current-period", response_model=List[LeaderboardEntry])
async def get_current_period_leaderboard(
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Get the leaderboard for the current distribution period."""
    from datetime import timedelta
    from ...config.settings import settings
    
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=settings.distribution_frequency_days)
    
    leaderboard = scoring_engine.get_leaderboard(
        start_date=start_date,
        end_date=end_date,
        limit=limit
    )
    return leaderboard


@router.get("/all-time", response_model=List[LeaderboardEntry])
async def get_all_time_leaderboard(
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Get the all-time leaderboard."""
    leaderboard = scoring_engine.get_leaderboard(
        start_date=None,
        end_date=None,
        limit=limit
    )
    return leaderboard