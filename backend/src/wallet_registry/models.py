from datetime import datetime
from sqlalchemy import Column, String, DateTime, Integer, Float, Boolean, JSON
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