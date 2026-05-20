from fastapi import APIRouter
from cache import cache
from config import settings
import time

router = APIRouter()

@router.get("/health", summary="Health check")
async def health():
    return {
        "status": "ok",
        "timestamp": time.time(),
        "version": settings.API_VERSION,
        "mirror": settings.LIBGEN_MIRROR,
        "cache_entries": cache.size,
        "rate_limit": f"{settings.RATE_LIMIT} req/min",
    }
