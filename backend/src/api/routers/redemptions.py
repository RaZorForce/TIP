from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
import logging

from ..schemas import (
    TokenRedemptionCreate, TokenRedemptionResponse,
    ContributorPortfolioResponse, RedemptionCalculationResponse
)
from ...revenue.revenue_distributor import RevenueDistributor
from ...wallet_registry.models import Contributor, TokenRedemption
from ...wallet_registry.database import get_db_context
from ..auth import get_api_key

logger = logging.getLogger(__name__)

router = APIRouter()
revenue_distributor = RevenueDistributor()


@router.get("/contributors/{contributor_id}/portfolio", response_model=dict)
async def get_contributor_portfolio(
    contributor_id: int,
    api_key: str = Depends(get_api_key)
):
    """Get a contributor's complete token portfolio and redemption options."""
    try:
        portfolio = revenue_distributor.get_contributor_portfolio(contributor_id)
        return portfolio
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting contributor portfolio: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/contributors/{contributor_id}/calculate-redemption", response_model=RedemptionCalculationResponse)
async def calculate_redemption(
    contributor_id: int,
    revenue_event_id: int = Query(..., description="Revenue event ID"),
    tokens_to_redeem: int = Query(..., description="Number of tokens to redeem"),
    api_key: str = Depends(get_api_key)
):
    """Calculate the payout amount for a potential token redemption."""
    try:
        payout_amount, tokens_remaining = revenue_distributor.calculate_redemption_amount(
            contributor_id=contributor_id,
            tokens_to_redeem=tokens_to_redeem,
            revenue_event_id=revenue_event_id
        )
        
        # Get value per token for display
        with get_db_context() as db:
            from ...wallet_registry.models import RevenueEvent
            revenue_event = db.query(RevenueEvent).filter(RevenueEvent.id == revenue_event_id).first()
            value_per_token = float(revenue_event.contributor_pool_amount / revenue_event.total_tokens_at_snapshot)
        
        return {
            "tokens_to_redeem": tokens_to_redeem,
            "estimated_payout": float(payout_amount),
            "tokens_remaining": tokens_remaining,
            "value_per_token": value_per_token,
            "payout_currency": "USD"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error calculating redemption: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/contributors/{contributor_id}/redemptions", response_model=dict)
async def create_redemption_request(
    contributor_id: int,
    redemption: TokenRedemptionCreate,
    api_key: str = Depends(get_api_key)
):
    """Create a token redemption request."""
    try:
        # Validate contributor exists
        with get_db_context() as db:
            contributor = db.query(Contributor).filter(Contributor.id == contributor_id).first()
            if not contributor:
                raise HTTPException(status_code=404, detail="Contributor not found")
        
        result = revenue_distributor.create_redemption_request(
            contributor_id=contributor_id,
            revenue_event_id=redemption.revenue_event_id,
            tokens_to_redeem=redemption.tokens_to_redeem,
            payout_currency=redemption.payout_currency
        )
        
        return result
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating redemption request: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/redemptions/{redemption_id}/process", response_model=dict)
async def process_redemption(
    redemption_id: int,
    api_key: str = Depends(get_api_key)
):
    """Process a redemption request and send payout."""
    try:
        result = await revenue_distributor.process_redemption(redemption_id)
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error processing redemption: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/redemptions", response_model=List[dict])
async def list_redemptions(
    contributor_id: Optional[int] = Query(None, description="Filter by contributor ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, description="Maximum number of results"),
    offset: int = Query(0, description="Offset for pagination"),
    api_key: str = Depends(get_api_key)
):
    """List redemption requests with optional filtering."""
    try:
        with get_db_context() as db:
            query = db.query(TokenRedemption)
            
            if contributor_id:
                query = query.filter(TokenRedemption.contributor_id == contributor_id)
            if status:
                query = query.filter(TokenRedemption.status == status)
            
            redemptions = query.order_by(TokenRedemption.created_at.desc()).offset(offset).limit(limit).all()
            
            # Convert to dict format for JSON serialization
            result = []
            for redemption in redemptions:
                redemption_dict = {
                    "id": redemption.id,
                    "revenue_event_id": redemption.revenue_event_id,
                    "contributor_id": redemption.contributor_id,
                    "tokens_redeemed": redemption.tokens_redeemed,
                    "tokens_remaining": redemption.tokens_remaining,
                    "payout_amount": float(redemption.payout_amount),
                    "payout_currency": redemption.payout_currency,
                    "wallet_address": redemption.wallet_address,
                    "transaction_signature": redemption.transaction_signature,
                    "status": redemption.status,
                    "error_message": redemption.error_message,
                    "created_at": redemption.created_at.isoformat(),
                    "processed_at": redemption.processed_at.isoformat() if redemption.processed_at else None
                }
                result.append(redemption_dict)
            
            return result
            
    except Exception as e:
        logger.error(f"Error listing redemptions: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/redemptions/{redemption_id}", response_model=dict)
async def get_redemption(
    redemption_id: int,
    api_key: str = Depends(get_api_key)
):
    """Get a specific redemption request."""
    try:
        with get_db_context() as db:
            redemption = db.query(TokenRedemption).filter(TokenRedemption.id == redemption_id).first()
            if not redemption:
                raise HTTPException(status_code=404, detail="Redemption not found")
            
            return {
                "id": redemption.id,
                "revenue_event_id": redemption.revenue_event_id,
                "contributor_id": redemption.contributor_id,
                "tokens_redeemed": redemption.tokens_redeemed,
                "tokens_remaining": redemption.tokens_remaining,
                "payout_amount": float(redemption.payout_amount),
                "payout_currency": redemption.payout_currency,
                "wallet_address": redemption.wallet_address,
                "transaction_signature": redemption.transaction_signature,
                "status": redemption.status,
                "error_message": redemption.error_message,
                "created_at": redemption.created_at.isoformat(),
                "processed_at": redemption.processed_at.isoformat() if redemption.processed_at else None
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting redemption: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")