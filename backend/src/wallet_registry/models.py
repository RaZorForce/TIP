from datetime import datetime
from sqlalchemy import Column, String, DateTime, Integer, Float, Boolean, JSON, Text, Numeric
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class Contributor(Base):
    __tablename__ = "contributors"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    wallet_address = Column(String, unique=True, index=True, nullable=False)
    github_username = Column(String, unique=True, nullable=True)
    discord_id = Column(String, unique=True, nullable=True)
    email = Column(String, unique=True, nullable=True)
    
    total_points = Column(Integer, default=0)
    total_tokens_received = Column(Integer, default=0)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Contribution(Base):
    __tablename__ = "contributions"
    
    id = Column(Integer, primary_key=True, index=True)
    contributor_id = Column(Integer, index=True, nullable=False)
    activity_type = Column(String, nullable=False)  # bug_fix, new_feature, etc.
    description = Column(String, nullable=False)
    
    points = Column(Integer, nullable=False)
    extra_data = Column(JSON, nullable=True)  # Additional data like PR links, issue numbers
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Indexes for common queries
    __table_args__ = (
        {"mysql_engine": "InnoDB"},
    )


class Distribution(Base):
    __tablename__ = "distributions"
    
    id = Column(Integer, primary_key=True, index=True)
    distribution_date = Column(DateTime(timezone=True), nullable=False)
    total_points = Column(Integer, nullable=False)
    total_tokens = Column(Integer, nullable=False)
    tokens_per_point = Column(Float, nullable=False)
    
    status = Column(String, default="pending")  # pending, processing, completed, failed
    transaction_signatures = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)


class DistributionDetail(Base):
    __tablename__ = "distribution_details"
    
    id = Column(Integer, primary_key=True, index=True)
    distribution_id = Column(Integer, index=True, nullable=False)
    contributor_id = Column(Integer, index=True, nullable=False)
    
    points = Column(Integer, nullable=False)
    tokens = Column(Integer, nullable=False)
    wallet_address = Column(String, nullable=False)
    
    transaction_signature = Column(String, nullable=True)
    status = Column(String, default="pending")  # pending, sent, failed
    error_message = Column(String, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    sent_at = Column(DateTime(timezone=True), nullable=True)


class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class RevenueEvent(Base):
    __tablename__ = "revenue_events"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, index=True, nullable=False)
    event_type = Column(String, nullable=False)  # sale, licensing, exit, etc.
    
    total_revenue = Column(Numeric(20, 2), nullable=False)  # Total project revenue
    contributor_allocation_percentage = Column(Float, nullable=False)  # e.g., 10%
    contributor_pool_amount = Column(Numeric(20, 2), nullable=False)  # Amount for contributors
    
    currency = Column(String, default="USD", nullable=False)  # USD, SOL, USDC
    description = Column(Text, nullable=True)
    
    # Snapshot data for fair distribution
    total_tokens_at_snapshot = Column(Integer, nullable=False)
    tokens_per_dollar = Column(Float, nullable=False)  # How much each token is worth
    
    status = Column(String, default="pending")  # pending, processing, completed
    snapshot_date = Column(DateTime(timezone=True), nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)


class TokenRedemption(Base):
    __tablename__ = "token_redemptions"
    
    id = Column(Integer, primary_key=True, index=True)
    revenue_event_id = Column(Integer, index=True, nullable=False)
    contributor_id = Column(Integer, index=True, nullable=False)
    
    tokens_redeemed = Column(Integer, nullable=False)  # Number of tokens being redeemed
    tokens_remaining = Column(Integer, nullable=False)  # Tokens still held after redemption
    
    payout_amount = Column(Numeric(20, 2), nullable=False)  # Dollar amount of payout
    payout_currency = Column(String, nullable=False)  # SOL, USDC, etc.
    
    wallet_address = Column(String, nullable=False)  # Where to send payout
    transaction_signature = Column(String, nullable=True)  # Blockchain tx hash
    
    status = Column(String, default="pending")  # pending, processing, completed, failed
    error_message = Column(String, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)


class TokenVault(Base):
    __tablename__ = "token_vault"
    
    id = Column(Integer, primary_key=True, index=True)
    
    total_tokens_minted = Column(Integer, nullable=False)  # Total ever minted (e.g., 100k)
    tokens_distributed = Column(Integer, default=0)  # Tokens given to contributors
    tokens_in_vault = Column(Integer, nullable=False)  # Undistributed tokens
    
    # Track accumulated value from revenue events
    total_revenue_allocated = Column(Numeric(20, 2), default=0)  # Total $ allocated to vault
    vault_value_per_token = Column(Float, default=0)  # Current $ value per undistributed token
    
    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ContributorTokenBalance(Base):
    __tablename__ = "contributor_token_balances"
    
    id = Column(Integer, primary_key=True, index=True)
    contributor_id = Column(Integer, index=True, nullable=False)
    
    # Token tracking
    tokens_earned = Column(Integer, default=0)  # Total tokens ever earned
    tokens_redeemed = Column(Integer, default=0)  # Total tokens redeemed for payouts
    tokens_available = Column(Integer, default=0)  # Current available balance
    
    # Value tracking
    total_payouts_received = Column(Numeric(20, 2), default=0)  # Total $ received from redemptions
    unrealized_value = Column(Numeric(20, 2), default=0)  # Current value of held tokens
    
    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())