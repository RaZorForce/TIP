from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from decimal import Decimal
import logging

from ..schemas import (
    ProjectCreate, ProjectResponse,
    RevenueEventCreate, RevenueEventResponse,
    TokenRedemptionCreate, TokenRedemptionResponse,
    ContributorPortfolioResponse, VaultStatusResponse,
    RedemptionCalculationResponse
)
from ...revenue.revenue_distributor import RevenueDistributor
from ...wallet_registry.models import Project, RevenueEvent, TokenVault
from ...wallet_registry.database import get_db_context
from ..auth import get_api_key

logger = logging.getLogger(__name__)

router = APIRouter()
revenue_distributor = RevenueDistributor()


@router.post("/projects", response_model=ProjectResponse)
async def create_project(
    project: ProjectCreate,
    api_key: str = Depends(get_api_key)
):
    """Create a new project for revenue tracking."""
    try:
        with get_db_context() as db:
            # Check if project name already exists
            existing = db.query(Project).filter(Project.name == project.name).first()
            if existing:
                raise HTTPException(status_code=400, detail="Project name already exists")
            
            new_project = Project(
                name=project.name,
                description=project.description
            )
            
            db.add(new_project)
            db.commit()
            db.refresh(new_project)
            
            return new_project
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating project: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/projects", response_model=List[ProjectResponse])
async def list_projects(
    active_only: bool = Query(True, description="Filter for active projects only"),
    api_key: str = Depends(get_api_key)
):
    """List all projects."""
    try:
        with get_db_context() as db:
            query = db.query(Project)
            if active_only:
                query = query.filter(Project.is_active == True)
            
            projects = query.order_by(Project.created_at.desc()).all()
            return projects
            
    except Exception as e:
        logger.error(f"Error listing projects: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/revenue-events", response_model=dict)
async def create_revenue_event(
    event: RevenueEventCreate,
    api_key: str = Depends(get_api_key)
):
    """Create a new revenue event and calculate token values."""
    try:
        # Validate project exists
        with get_db_context() as db:
            project = db.query(Project).filter(Project.id == event.project_id).first()
            if not project:
                raise HTTPException(status_code=404, detail="Project not found")
        
        result = revenue_distributor.create_revenue_event(
            project_id=event.project_id,
            event_type=event.event_type,
            total_revenue=Decimal(str(event.total_revenue)),
            contributor_allocation_percentage=event.contributor_allocation_percentage,
            currency=event.currency,
            description=event.description
        )
        
        return result
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating revenue event: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/revenue-events", response_model=List[RevenueEventResponse])
async def list_revenue_events(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    api_key: str = Depends(get_api_key)
):
    """List revenue events."""
    try:
        with get_db_context() as db:
            query = db.query(RevenueEvent)
            
            if project_id:
                query = query.filter(RevenueEvent.project_id == project_id)
            if status:
                query = query.filter(RevenueEvent.status == status)
            
            events = query.order_by(RevenueEvent.created_at.desc()).all()
            
            # Convert Decimal fields to float for JSON serialization
            result = []
            for event in events:
                event_dict = {
                    "id": event.id,
                    "project_id": event.project_id,
                    "event_type": event.event_type,
                    "total_revenue": float(event.total_revenue),
                    "contributor_allocation_percentage": event.contributor_allocation_percentage,
                    "contributor_pool_amount": float(event.contributor_pool_amount),
                    "currency": event.currency,
                    "description": event.description,
                    "total_tokens_at_snapshot": event.total_tokens_at_snapshot,
                    "tokens_per_dollar": event.tokens_per_dollar,
                    "status": event.status,
                    "snapshot_date": event.snapshot_date,
                    "created_at": event.created_at,
                    "processed_at": event.processed_at
                }
                result.append(event_dict)
            
            return result
            
    except Exception as e:
        logger.error(f"Error listing revenue events: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/revenue-events/{event_id}", response_model=RevenueEventResponse)
async def get_revenue_event(
    event_id: int,
    api_key: str = Depends(get_api_key)
):
    """Get a specific revenue event."""
    try:
        with get_db_context() as db:
            event = db.query(RevenueEvent).filter(RevenueEvent.id == event_id).first()
            if not event:
                raise HTTPException(status_code=404, detail="Revenue event not found")
            
            return {
                "id": event.id,
                "project_id": event.project_id,
                "event_type": event.event_type,
                "total_revenue": float(event.total_revenue),
                "contributor_allocation_percentage": event.contributor_allocation_percentage,
                "contributor_pool_amount": float(event.contributor_pool_amount),
                "currency": event.currency,
                "description": event.description,
                "total_tokens_at_snapshot": event.total_tokens_at_snapshot,
                "tokens_per_dollar": event.tokens_per_dollar,
                "status": event.status,
                "snapshot_date": event.snapshot_date,
                "created_at": event.created_at,
                "processed_at": event.processed_at
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting revenue event: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/vault/status", response_model=VaultStatusResponse)
async def get_vault_status(api_key: str = Depends(get_api_key)):
    """Get current vault status and statistics."""
    try:
        with get_db_context() as db:
            vault = db.query(TokenVault).first()
            if not vault:
                raise HTTPException(status_code=404, detail="Vault not initialized")
            
            return {
                "total_tokens_minted": vault.total_tokens_minted,
                "tokens_distributed": vault.tokens_distributed,
                "tokens_in_vault": vault.tokens_in_vault,
                "total_revenue_allocated": float(vault.total_revenue_allocated),
                "vault_value_per_token": vault.vault_value_per_token,
                "last_updated": vault.last_updated
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting vault status: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/vault/initialize")
async def initialize_vault(
    total_tokens: int = Query(..., description="Total tokens minted"),
    api_key: str = Depends(get_api_key)
):
    """Initialize the token vault (one-time operation)."""
    try:
        result = revenue_distributor.initialize_vault(total_tokens)
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error initializing vault: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")