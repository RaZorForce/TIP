from fastapi import HTTPException, Header
from typing import Optional

from ..config.settings import settings


async def verify_api_key(x_api_key: Optional[str] = Header(None)):
    """Verify API key if configured."""
    if settings.api_keys:
        if not x_api_key or x_api_key not in settings.api_keys:
            raise HTTPException(
                status_code=401,
                detail="Invalid or missing API key"
            )
    return x_api_key


# Alias for use in other modules
get_api_key = verify_api_key