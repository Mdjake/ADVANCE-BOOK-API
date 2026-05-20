"""
Search router for BookVault API.

GET /api/v1/search          — universal search
GET /api/v1/search/title    — title shortcut
GET /api/v1/search/author   — author shortcut
GET /api/v1/topics          — list topics
GET /api/v1/extensions      — list file formats
GET /api/v1/languages       — list languages
"""

from fastapi import APIRouter, Query, HTTPException, Depends
from typing import Optional, List

from models import SearchResponse, ErrorResponse, TopicEnum, SearchTypeEnum
from services import libgen_service, TOPIC_MAP

router = APIRouter()


# ── Universal Search ──────────────────────────────────────────────────────────

@router.get(
    "/search",
    response_model=SearchResponse,
    summary="Search books",
    description="""
Search millions of books. Every result includes a `resolved_download_link`
— a direct HTTP URL your users can click to download the file immediately.

**Examples:**
```
/api/v1/search?q=dune
/api/v1/search?q=dune&type=title&topics=fiction&extension=epub
/api/v1/search?q=frank+herbert&type=author&language=English
/api/v1/search?q=machine+learning&extension=pdf&year=2022&page=2
```
    """,
    responses={
        200: {"description": "Search results with direct download links"},
        422: {"description": "Invalid parameters"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Upstream error"},
    }
)
async def search(
    q: str = Query(
        ..., min_length=2, max_length=200,
        description="Search query — title, author, ISBN, etc.",
        examples=["dune", "frank herbert", "9780441013593"],
    ),
    type: SearchTypeEnum = Query(
        SearchTypeEnum.default,
        description="**default** = all fields | **title** = title only | **author** = author only",
    ),
    topics: Optional[List[TopicEnum]] = Query(
        None,
        description="Filter by topic. Repeatable: `?topics=fiction&topics=comics`. "
                    "Omit to search all topics.",
    ),
    language: Optional[str] = Query(
        None,
        description="Filter by language. Examples: `English`, `German`, `French`",
    ),
    extension: Optional[str] = Query(
        None,
        description="Filter by file format. Examples: `epub`, `pdf`, `mobi`, `djvu`",
    ),
    year: Optional[str] = Query(
        None,
        description="Filter by publication year. Example: `2022`",
    ),
    publisher: Optional[str] = Query(
        None,
        description="Filter by publisher name.",
    ),
    exact_match: bool = Query(
        False,
        description="**false** (default) = case-insensitive partial match. "
                    "**true** = exact case-sensitive match for filters.",
    ),
    add_upload_info: bool = Query(
        False,
        description="Include `date_added` and `date_last_modified` fields in results.",
    ),
    page: int = Query(1, ge=1, description="Page number. Starts at 1."),
    results_per_page: int = Query(
        25, ge=1, le=100,
        description="Number of results per page. Max 100.",
    ),
):
    try:
        data = await libgen_service.search(
            query=q,
            search_type=type.value,
            topics=[t.value for t in topics] if topics else None,
            year=year,
            language=language,
            extension=extension,
            publisher=publisher,
            exact_match=exact_match,
            add_upload_info=add_upload_info,
            page=page,
            results_per_page=results_per_page,
        )
        return {"success": True, **data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Title Shortcut ────────────────────────────────────────────────────────────

@router.get(
    "/search/title",
    response_model=SearchResponse,
    summary="Search by title",
    description="Shortcut for `GET /search?type=title`. All same filters apply.",
)
async def search_title(
    q: str = Query(..., min_length=2, description="Book title"),
    topics: Optional[List[TopicEnum]] = Query(None),
    language: Optional[str] = Query(None),
    extension: Optional[str] = Query(None),
    year: Optional[str] = Query(None),
    publisher: Optional[str] = Query(None),
    exact_match: bool = Query(False),
    add_upload_info: bool = Query(False),
    page: int = Query(1, ge=1),
    results_per_page: int = Query(25, ge=1, le=100),
):
    try:
        data = await libgen_service.search(
            query=q, search_type="title",
            topics=[t.value for t in topics] if topics else None,
            year=year, language=language, extension=extension,
            publisher=publisher, exact_match=exact_match,
            add_upload_info=add_upload_info,
            page=page, results_per_page=results_per_page,
        )
        return {"success": True, **data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Author Shortcut ───────────────────────────────────────────────────────────

@router.get(
    "/search/author",
    response_model=SearchResponse,
    summary="Search by author",
    description="Shortcut for `GET /search?type=author`. All same filters apply.",
)
async def search_author(
    q: str = Query(..., min_length=2, description="Author name"),
    topics: Optional[List[TopicEnum]] = Query(None),
    language: Optional[str] = Query(None),
    extension: Optional[str] = Query(None),
    year: Optional[str] = Query(None),
    publisher: Optional[str] = Query(None),
    exact_match: bool = Query(False),
    add_upload_info: bool = Query(False),
    page: int = Query(1, ge=1),
    results_per_page: int = Query(25, ge=1, le=100),
):
    try:
        data = await libgen_service.search(
            query=q, search_type="author",
            topics=[t.value for t in topics] if topics else None,
            year=year, language=language, extension=extension,
            publisher=publisher, exact_match=exact_match,
            add_upload_info=add_upload_info,
            page=page, results_per_page=results_per_page,
        )
        return {"success": True, **data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Metadata Endpoints ────────────────────────────────────────────────────────

@router.get("/topics", summary="List all searchable topics")
async def list_topics():
    return {
        "topics": list(TOPIC_MAP.keys()),
        "descriptions": {
            "libgen":      "General books — science, tech, history, art, medicine, etc.",
            "fiction":     "Fiction and world literature",
            "comics":      "Comics and graphic novels",
            "articles":    "Academic papers and journal articles",
            "magazines":   "Magazines and periodicals",
            "fiction_rus": "Russian fiction",
            "standards":   "Technical standards and specifications",
        }
    }


@router.get("/extensions", summary="List common file formats")
async def list_extensions():
    return {
        "extensions": [
            {"ext": "epub",  "description": "Best for e-readers (Kindle, Kobo). Most popular format."},
            {"ext": "pdf",   "description": "Best for textbooks and illustrated books."},
            {"ext": "mobi",  "description": "Amazon Kindle native format."},
            {"ext": "djvu",  "description": "Scanned books — very small file size."},
            {"ext": "fb2",   "description": "FictionBook — popular for Russian books."},
            {"ext": "azw3",  "description": "Amazon Kindle Format 8 (newer Kindle devices)."},
            {"ext": "doc",   "description": "Microsoft Word format."},
            {"ext": "txt",   "description": "Plain text."},
            {"ext": "cbr",   "description": "Comic Book Archive (RAR) — for comics."},
            {"ext": "cbz",   "description": "Comic Book Archive (ZIP) — for comics."},
        ]
    }


@router.get("/languages", summary="List common book languages")
async def list_languages():
    return {
        "languages": [
            "English", "German", "French", "Spanish", "Italian",
            "Russian", "Chinese", "Japanese", "Portuguese", "Polish",
            "Dutch", "Arabic", "Korean", "Turkish", "Czech",
            "Swedish", "Hungarian", "Romanian", "Ukrainian", "Hebrew",
        ]
    }
