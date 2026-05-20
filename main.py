"""
📚 BookVault REST API
Advanced REST API for book search powered by libgen-api-enhanced.
"""

from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi
from typing import Optional, List
import time
import asyncio
from contextlib import asynccontextmanager

from routers import search, books, health
from middleware import RateLimitMiddleware, LoggingMiddleware
from config import settings

# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 BookVault API starting up...")
    yield
    print("🛑 BookVault API shutting down...")

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="BookVault API",
    description="""
## 📚 BookVault — Advanced Book Search REST API

A production-grade REST API for searching millions of books with powerful filters,
topics, download links, and pagination.

### Features
- 🔍 **Search** by title, author, or across all fields
- 🏷️ **Filter** by year, language, extension, publisher, and more
- 📂 **Topics**: Fiction, Comics, Articles, Magazines, Standards, Libgen
- 📥 **Download links**: Resolved HTTP links and Tor onion mirror links
- 📄 **Pagination**: page + results_per_page control
- ⚡ **Rate limiting** built-in
- 🩺 **Health check** endpoint

### Quick Start
```
GET /api/v1/search?q=dune&type=title&topic=fiction
GET /api/v1/search?q=frank+herbert&type=author&language=English&extension=epub
GET /api/v1/books/{md5}/download
```
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Custom Middleware ─────────────────────────────────────────────────────────
app.add_middleware(LoggingMiddleware)
app.add_middleware(RateLimitMiddleware, max_requests=settings.RATE_LIMIT, window_seconds=60)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(health.router, tags=["Health"])
app.include_router(search.router, prefix="/api/v1", tags=["Search"])
app.include_router(books.router, prefix="/api/v1", tags=["Books"])

# ── Root ──────────────────────────────────────────────────────────────────────
@app.get("/", tags=["Root"])
async def root():
    return {
        "name": "BookVault API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
        "endpoints": {
            "search": "/api/v1/search",
            "search_title": "/api/v1/search/title",
            "search_author": "/api/v1/search/author",
            "book_download": "/api/v1/books/{md5}/download",
            "topics": "/api/v1/topics",
            "extensions": "/api/v1/extensions",
            "languages": "/api/v1/languages",
        }
    }
