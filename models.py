"""
Pydantic models for BookVault API — cleaned up, no Tor links.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


# ── Enums ─────────────────────────────────────────────────────────────────────

class SearchTypeEnum(str, Enum):
    default = "default"
    title   = "title"
    author  = "author"


class TopicEnum(str, Enum):
    libgen      = "libgen"
    fiction     = "fiction"
    comics      = "comics"
    articles    = "articles"
    magazines   = "magazines"
    fiction_rus = "fiction_rus"
    standards   = "standards"


# ── Book Schema ───────────────────────────────────────────────────────────────

class BookSchema(BaseModel):
    id:                     Optional[str]       = Field(None, description="Libgen internal ID")
    title:                  Optional[str]       = Field(None, description="Book title")
    author:                 Optional[str]       = Field(None, description="Author name(s)")
    publisher:              Optional[str]       = Field(None, description="Publisher")
    year:                   Optional[str]       = Field(None, description="Publication year")
    language:               Optional[str]       = Field(None, description="Language")
    pages:                  Optional[str]       = Field(None, description="Number of pages")
    size:                   Optional[str]       = Field(None, description="File size")
    extension:              Optional[str]       = Field(None, description="File format: epub, pdf, mobi etc.")
    md5:                    Optional[str]       = Field(None, description="MD5 hash — unique book identifier")
    mirrors:                Optional[List[str]] = Field(default_factory=list, description="Mirror page URLs (fallback)")
    resolved_download_link: Optional[str]       = Field(None, description="Direct HTTP download link — ready to download")
    date_added:             Optional[str]       = Field(None, description="Date added to Libgen")
    date_last_modified:     Optional[str]       = Field(None, description="Date last modified")

    class Config:
        from_attributes = True


# ── Search Response ───────────────────────────────────────────────────────────

class SearchMeta(BaseModel):
    query:            str
    search_type:      str
    topics:           List[str]
    filters_applied:  dict
    total_results:    int
    page:             int
    results_per_page: int
    total_pages:      int
    mirror:           str
    took_ms:          float


class SearchResponse(BaseModel):
    success: bool = True
    meta:    SearchMeta
    results: List[BookSchema]


# ── Download Response ─────────────────────────────────────────────────────────

class DownloadResponse(BaseModel):
    success:                bool       = True
    md5:                    str
    title:                  Optional[str] = None
    author:                 Optional[str] = None
    extension:              Optional[str] = None
    resolved_download_link: Optional[str] = None
    mirrors:                List[str]  = Field(default_factory=list)
    message:                str        = "Download link retrieved"


# ── Error Response ────────────────────────────────────────────────────────────

class ErrorResponse(BaseModel):
    success: bool = False
    error:   str
    detail:  Optional[str] = None
    code:    int
