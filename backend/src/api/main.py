from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
import logging

from .routers import contributors, contributions, distributions, leaderboard
from ..config.settings import settings
from ..wallet_registry.database import init_db

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Token Incentive Program API",
    description="Backend API for managing SPL token rewards for contributors",
    version="0.1.0",
    docs_url=f"{settings.api_prefix}/docs",
    redoc_url=f"{settings.api_prefix}/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# API Key authentication dependency
async def verify_api_key(x_api_key: Optional[str] = Header(None)):
    """Verify API key if configured."""
    if settings.api_keys:
        if not x_api_key or x_api_key not in settings.api_keys:
            raise HTTPException(
                status_code=401,
                detail="Invalid or missing API key"
            )
    return x_api_key


# Include routers
app.include_router(
    contributors.router,
    prefix=f"{settings.api_prefix}/contributors",
    tags=["contributors"],
    dependencies=[Depends(verify_api_key)]
)

app.include_router(
    contributions.router,
    prefix=f"{settings.api_prefix}/contributions",
    tags=["contributions"],
    dependencies=[Depends(verify_api_key)]
)

app.include_router(
    distributions.router,
    prefix=f"{settings.api_prefix}/distributions",
    tags=["distributions"],
    dependencies=[Depends(verify_api_key)]
)

app.include_router(
    leaderboard.router,
    prefix=f"{settings.api_prefix}/leaderboard",
    tags=["leaderboard"],
    dependencies=[Depends(verify_api_key)]
)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialized successfully")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Token Incentive Program API",
        "version": "0.1.0",
        "docs": f"{settings.api_prefix}/docs"
    }


@app.get(f"{settings.api_prefix}/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}