from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from sqlalchemy.orm import Session

from ..schemas import (
    ContributorCreate, ContributorUpdate, ContributorResponse, ContributorStats
)
from ...wallet_registry.service import WalletRegistry
from ...wallet_registry.database import get_db

router = APIRouter()
wallet_registry = WalletRegistry()


@router.post("/", response_model=ContributorResponse)
async def create_contributor(
    contributor: ContributorCreate,
    db: Session = Depends(get_db)
):
    """Create a new contributor."""
    try:
        result = wallet_registry.add_contributor(
            username=contributor.username,
            wallet_address=contributor.wallet_address,
            github_username=contributor.github_username,
            discord_id=contributor.discord_id,
            email=contributor.email
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{contributor_id}", response_model=ContributorResponse)
async def get_contributor(
    contributor_id: int,
    db: Session = Depends(get_db)
):
    """Get a contributor by ID."""
    contributor = wallet_registry.get_contributor(contributor_id=contributor_id)
    if not contributor:
        raise HTTPException(status_code=404, detail="Contributor not found")
    return contributor


@router.patch("/{contributor_id}", response_model=ContributorResponse)
async def update_contributor(
    contributor_id: int,
    update: ContributorUpdate,
    db: Session = Depends(get_db)
):
    """Update a contributor's information."""
    contributor = wallet_registry.get_contributor(contributor_id=contributor_id)
    if not contributor:
        raise HTTPException(status_code=404, detail="Contributor not found")
    
    try:
        if update.wallet_address:
            contributor = wallet_registry.update_contributor_wallet(
                contributor_id=contributor_id,
                new_wallet_address=update.wallet_address
            )
        
        # Update other fields if needed
        # This would require extending the service
        
        return contributor
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[ContributorResponse])
async def list_contributors(
    active_only: bool = Query(True),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """List all contributors."""
    contributors = wallet_registry.list_contributors(
        active_only=active_only,
        offset=offset,
        limit=limit
    )
    return contributors


@router.delete("/{contributor_id}")
async def deactivate_contributor(
    contributor_id: int,
    db: Session = Depends(get_db)
):
    """Deactivate a contributor."""
    try:
        contributor = wallet_registry.deactivate_contributor(contributor_id)
        return {"message": f"Contributor {contributor.username} deactivated"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{contributor_id}/stats", response_model=ContributorStats)
async def get_contributor_stats(
    contributor_id: int,
    db: Session = Depends(get_db)
):
    """Get detailed statistics for a contributor."""
    try:
        stats = wallet_registry.get_contributor_stats(contributor_id)
        return stats
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))