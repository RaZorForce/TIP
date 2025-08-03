from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
import logging

from .routers import contributors, contributions, distributions, leaderboard, revenue, redemptions
from .auth import verify_api_key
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

app.include_router(
    revenue.router,
    prefix=f"{settings.api_prefix}/revenue",
    tags=["revenue"],
    dependencies=[Depends(verify_api_key)]
)

app.include_router(
    redemptions.router,
    prefix=f"{settings.api_prefix}/redemptions",
    tags=["redemptions"],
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