from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from ..schemas import DistributionCreate, DistributionResponse
from ...distribution.distributor import TokenDistributor
from ...wallet_registry.database import get_db

router = APIRouter()
distributor = TokenDistributor()


@router.post("/execute")
async def execute_distribution(
    distribution: DistributionCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Execute a token distribution cycle."""
    try:
        if distribution.dry_run:
            # Dry run - calculate allocations without executing
            result = await distributor.execute_distribution(
                dry_run=True,
                start_date=distribution.start_date,
                end_date=distribution.end_date
            )
            return result
        else:
            # Real distribution - execute in background
            background_tasks.add_task(
                distributor.execute_distribution,
                dry_run=False,
                start_date=distribution.start_date,
                end_date=distribution.end_date
            )
            return {
                "message": "Distribution started in background",
                "start_date": distribution.start_date,
                "end_date": distribution.end_date
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/calculate")
async def calculate_distribution(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    db: Session = Depends(get_db)
):
    """Calculate distribution allocations without executing."""
    try:
        result = await distributor.execute_distribution(
            dry_run=True,
            start_date=start_date,
            end_date=end_date
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[DistributionResponse])
async def get_distributions(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Get distribution history."""
    distributions = distributor.get_distribution_history(
        limit=limit,
        offset=offset
    )
    return distributions


@router.get("/{distribution_id}")
async def get_distribution_details(
    distribution_id: int,
    db: Session = Depends(get_db)
):
    """Get detailed information about a distribution."""
    try:
        details = distributor.get_distribution_details(distribution_id)
        return details
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))