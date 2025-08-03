from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from pathlib import Path


class Settings(BaseSettings):
    # Solana Network Configuration
    solana_rpc_url: str = Field(
        default="https://api.devnet.solana.com",
        description="Solana RPC endpoint URL"
    )
    network: str = Field(
        default="devnet",
        description="Solana network (devnet, testnet, mainnet-beta)"
    )
    
    # Token Configuration
    token_mint_address: Optional[str] = Field(
        default=None,
        description="SPL Token mint address"
    )
    token_decimals: int = Field(
        default=9,
        description="Token decimal places"
    )
    
    # Wallet Configuration
    admin_keypair_path: Optional[Path] = Field(
        default=None,
        description="Path to admin wallet keypair JSON file"
    )
    admin_private_key: Optional[str] = Field(
        default=None,
        description="Admin wallet private key (base58 encoded)"
    )
    
    # Tokenomics Configuration
    total_supply: int = Field(
        default=1_000_000,
        description="Total token supply"
    )
    contributor_allocation_percentage: float = Field(
        default=25.0,
        description="Percentage of tokens allocated to contributors"
    )
    distribution_frequency_days: int = Field(
        default=30,
        description="Days between distribution cycles"
    )
    
    # Scoring Configuration
    scoring_weights: dict = Field(
        default={
            "bug_fix": 10,
            "new_feature": 25,
            "documentation": 5,
            "community_support": 3,
            "referral": 15
        },
        description="Points awarded for different contribution types"
    )
    
    # Database Configuration
    database_url: str = Field(
        default="sqlite:///./token_incentive.db",
        description="Database connection URL"
    )
    
    # API Configuration
    api_host: str = Field(
        default="0.0.0.0",
        description="API host address"
    )
    api_port: int = Field(
        default=8000,
        description="API port"
    )
    api_prefix: str = Field(
        default="/api/v1",
        description="API route prefix"
    )
    
    # Security
    api_key_header: str = Field(
        default="X-API-Key",
        description="Header name for API key authentication"
    )
    api_keys: list[str] = Field(
        default=[],
        description="List of valid API keys"
    )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


settings = Settings()