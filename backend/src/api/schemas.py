from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
from datetime import datetime
from decimal import Decimal
from solders.pubkey import Pubkey


class ContributorCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    wallet_address: str = Field(..., min_length=32, max_length=44)
    github_username: Optional[str] = Field(None, max_length=50)
    discord_id: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=100)
    
    @validator('wallet_address')
    def validate_wallet_address(cls, v):
        try:
            Pubkey.from_string(v)
        except:
            raise ValueError('Invalid Solana wallet address')
        return v


class ContributorUpdate(BaseModel):
    wallet_address: Optional[str] = Field(None, min_length=32, max_length=44)
    github_username: Optional[str] = Field(None, max_length=50)
    discord_id: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=100)
    
    @validator('wallet_address')
    def validate_wallet_address(cls, v):
        if v:
            try:
                Pubkey.from_string(v)
            except:
                raise ValueError('Invalid Solana wallet address')
        return v


class ContributorResponse(BaseModel):
    id: int
    username: str
    wallet_address: str
    github_username: Optional[str]
    discord_id: Optional[str]
    email: Optional[str]
    total_points: int
    total_tokens_received: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ContributionCreate(BaseModel):
    contributor_id: int
    activity_type: str = Field(..., min_length=1, max_length=50)
    description: str = Field(..., min_length=1, max_length=500)
    extra_data: Optional[Dict[str, Any]] = None
    custom_points: Optional[int] = Field(None, ge=0)


class ContributionResponse(BaseModel):
    id: int
    contributor_id: int
    activity_type: str
    description: str
    points: int
    extra_data: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True


class DistributionCreate(BaseModel):
    dry_run: bool = False
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class DistributionResponse(BaseModel):
    id: int
    distribution_date: datetime
    total_points: int
    total_tokens: int
    tokens_per_point: float
    status: str
    transaction_signatures: Optional[List[str]]
    created_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class LeaderboardEntry(BaseModel):
    contributor_id: int
    username: str
    wallet_address: str
    period_points: int
    contribution_count: int
    rank: int


class LeaderboardQuery(BaseModel):
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    limit: int = Field(100, ge=1, le=1000)


class ContributorStats(BaseModel):
    contributor: ContributorResponse
    contribution_breakdown: Dict[str, Dict[str, Any]]
    recent_contributions: List[ContributionResponse]
    total_points: int
    total_tokens_received: int


# Revenue Management Schemas

class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class RevenueEventCreate(BaseModel):
    project_id: int
    event_type: str = Field(..., min_length=1, max_length=50)
    total_revenue: float = Field(..., gt=0)
    contributor_allocation_percentage: float = Field(..., ge=0, le=100)
    currency: str = Field("USD", max_length=10)
    description: Optional[str] = Field(None, max_length=500)


class RevenueEventResponse(BaseModel):
    id: int
    project_id: int
    event_type: str
    total_revenue: float
    contributor_allocation_percentage: float
    contributor_pool_amount: float
    currency: str
    description: Optional[str]
    total_tokens_at_snapshot: int
    tokens_per_dollar: float
    status: str
    snapshot_date: datetime
    created_at: datetime
    processed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class TokenRedemptionCreate(BaseModel):
    revenue_event_id: int
    tokens_to_redeem: int = Field(..., gt=0)
    payout_currency: str = Field("USDC", max_length=10)


class TokenRedemptionResponse(BaseModel):
    id: int
    revenue_event_id: int
    contributor_id: int
    tokens_redeemed: int
    tokens_remaining: int
    payout_amount: float
    payout_currency: str
    wallet_address: str
    transaction_signature: Optional[str]
    status: str
    error_message: Optional[str]
    created_at: datetime
    processed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class TokenBalanceResponse(BaseModel):
    tokens_earned: int
    tokens_available: int
    tokens_redeemed: int
    unrealized_value: float
    total_payouts_received: float
    last_updated: datetime


class ContributorPortfolioResponse(BaseModel):
    contributor: ContributorResponse
    token_balance: TokenBalanceResponse
    redemption_history: List[TokenRedemptionResponse]
    available_revenue_events: List[RevenueEventResponse]


class VaultStatusResponse(BaseModel):
    total_tokens_minted: int
    tokens_distributed: int
    tokens_in_vault: int
    total_revenue_allocated: float
    vault_value_per_token: float
    last_updated: datetime


class RedemptionCalculationResponse(BaseModel):
    tokens_to_redeem: int
    estimated_payout: float
    tokens_remaining: int
    value_per_token: float
    payout_currency: str