from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
from datetime import datetime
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
            Pubkey(v)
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
                Pubkey(v)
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