"""
Books router — GET /api/v1/books/{md5}/download
Returns a real resolved HTTP direct download link.
"""

from fastapi import APIRouter, HTTPException, Path
from models import DownloadResponse, ErrorResponse
from services import libgen_service

router = APIRouter()


@router.get(
    "/books/{md5}/download",
    response_model=DownloadResponse,
    summary="Get direct download link for a book",
    description="""
Resolve a **real direct HTTP download link** for any book using its MD5 hash.

The MD5 is returned in every search result (`book.md5`). Pass it here to get
a `resolved_download_link` your users can click to download the file directly.

If the direct link can't be resolved (mirror down), the `mirrors` array
contains fallback URLs the user can visit manually.

**Example:**
```
GET /api/v1/books/A1B2C3D4E5F6A1B2C3D4E5F6A1B2C3D4/download
```

**Response:**
```json
{
  "success": true,
  "md5": "A1B2C3D4...",
  "title": "Dune",
  "author": "Frank Herbert",
  "extension": "epub",
  "resolved_download_link": "https://download.library.lol/main/123456/A1B2C3D4.epub",
  "mirrors": ["https://libgen.li/ads.php?md5=...", ...]
}
```
    """,
    responses={
        200: {"description": "Download link resolved"},
        400: {"model": ErrorResponse, "description": "Invalid MD5 format"},
        404: {"model": ErrorResponse, "description": "Book not found"},
        500: {"model": ErrorResponse, "description": "Server error"},
    }
)
async def get_download_link(
    md5: str = Path(
        ...,
        min_length=32,
        max_length=32,
        description="32-character MD5 hash from a search result",
    )
):
    # Validate it's a hex string
    if not all(c in "0123456789abcdefABCDEF" for c in md5):
        raise HTTPException(
            status_code=400,
            detail="Invalid MD5: must be exactly 32 hexadecimal characters."
        )

    result = await libgen_service.get_download_links(md5.upper())

    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"Could not find book with MD5: {md5}"
        )

    return {"success": True, **result}
