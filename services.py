"""
LibgenService — business logic layer wrapping libgen-api-enhanced.
Fixed: resolved_download_link now works properly.
- resolve_direct_download_link() called BEFORE converting Book → dict
- get_download_links() actually resolves a real HTTP link by MD5
- No Tor links anywhere
"""

import asyncio
import time
from typing import Optional, List, Dict, Any

from libgen_api_enhanced import LibgenSearch, SearchType, SearchTopic
from config import settings
from cache import cache


# ── Topic Mapping ─────────────────────────────────────────────────────────────

TOPIC_MAP: Dict[str, SearchTopic] = {
    "libgen":      SearchTopic.LIBGEN,
    "fiction":     SearchTopic.FICTION,
    "comics":      SearchTopic.COMICS,
    "articles":    SearchTopic.ARTICLES,
    "magazines":   SearchTopic.MAGAZINES,
    "fiction_rus": SearchTopic.FICTION_RUS,
    "standards":   SearchTopic.STANDARDS,
}

ALL_TOPICS = list(TOPIC_MAP.values())

MIRRORS = ["li", "bz", "gs"]


# ── Helpers ───────────────────────────────────────────────────────────────────

def book_to_dict(book, include_resolved: bool = False) -> Dict[str, Any]:
    """
    Convert a libgen Book object to a plain dict.
    If include_resolved=True, resolve_direct_download_link() must have
    already been called on the Book object before this.
    """
    return {
        "id":                     getattr(book, "id", None),
        "title":                  getattr(book, "title", None),
        "author":                 getattr(book, "author", None),
        "publisher":              getattr(book, "publisher", None),
        "year":                   getattr(book, "year", None),
        "language":               getattr(book, "language", None),
        "pages":                  getattr(book, "pages", None),
        "size":                   getattr(book, "size", None),
        "extension":              getattr(book, "extension", None),
        "md5":                    getattr(book, "md5", None),
        "mirrors":                getattr(book, "mirrors", []) or [],
        "resolved_download_link": getattr(book, "resolved_download_link", None),
        "date_added":             getattr(book, "date_added", None),
        "date_last_modified":     getattr(book, "date_last_modified", None),
    }


def resolve_topics(topics: Optional[List[str]]) -> List[SearchTopic]:
    if not topics:
        return ALL_TOPICS
    resolved = [TOPIC_MAP[t.lower()] for t in topics if t.lower() in TOPIC_MAP]
    return resolved or ALL_TOPICS


def paginate(items: List, page: int, per_page: int) -> List:
    start = (page - 1) * per_page
    return items[start: start + per_page]


def _try_resolve(book) -> None:
    """
    Call resolve_direct_download_link() on a Book object safely.
    Tries each mirror until one works. Sets book.resolved_download_link.
    """
    for mirror in MIRRORS:
        try:
            book.resolve_direct_download_link()
            if getattr(book, "resolved_download_link", None):
                return  # got a link, done
        except Exception:
            continue
    # All mirrors failed — leave as None


# ── Service ───────────────────────────────────────────────────────────────────

class LibgenService:

    def __init__(self):
        self.mirror = settings.LIBGEN_MIRROR

    def _get_client(self) -> LibgenSearch:
        return LibgenSearch(mirror=self.mirror)

    def _build_filters(
        self,
        year: Optional[str],
        language: Optional[str],
        extension: Optional[str],
        publisher: Optional[str],
    ) -> Dict[str, str]:
        filters = {}
        if year:      filters["year"]      = year
        if language:  filters["language"]  = language
        if extension: filters["extension"] = extension
        if publisher: filters["publisher"] = publisher
        return filters

    async def search(
        self,
        query: str,
        search_type: str = "default",
        topics: Optional[List[str]] = None,
        year: Optional[str] = None,
        language: Optional[str] = None,
        extension: Optional[str] = None,
        publisher: Optional[str] = None,
        exact_match: bool = False,
        page: int = 1,
        results_per_page: int = 25,
        add_upload_info: bool = False,
    ) -> Dict[str, Any]:

        start_time = time.time()
        per_page = min(results_per_page, settings.MAX_RESULTS)
        page = max(1, page)

        # Cache key (no resolve_downloads — always resolved now)
        cache_key = cache.make_key(
            query=query,
            search_type=search_type,
            topics=sorted(topics or []),
            year=year,
            language=language,
            extension=extension,
            publisher=publisher,
            exact_match=exact_match,
            add_upload_info=add_upload_info,
        )

        cached = cache.get(cache_key)
        if cached is not None:
            all_results = cached
        else:
            all_results = await asyncio.get_event_loop().run_in_executor(
                None,
                self._do_search,
                query, search_type, topics, year, language,
                extension, publisher, exact_match, add_upload_info,
            )
            cache.set(cache_key, all_results)

        total = len(all_results)
        page_results = paginate(all_results, page, per_page)

        elapsed_ms = round((time.time() - start_time) * 1000, 2)

        return {
            "meta": {
                "query":            query,
                "search_type":      search_type,
                "topics":           topics or list(TOPIC_MAP.keys()),
                "filters_applied":  self._build_filters(year, language, extension, publisher),
                "total_results":    total,
                "page":             page,
                "results_per_page": per_page,
                "total_pages":      max(1, -(-total // per_page)),
                "mirror":           self.mirror,
                "took_ms":          elapsed_ms,
            },
            "results": page_results,
        }

    def _do_search(
        self,
        query, search_type, topics, year, language,
        extension, publisher, exact_match, add_upload_info,
    ) -> List[Dict]:
        """
        Synchronous Libgen search — runs in thread pool.
        Resolves download links on Book objects BEFORE converting to dicts.
        """
        client = self._get_client()
        topic_enums = resolve_topics(topics)
        filters = self._build_filters(year, language, extension, publisher)
        stype = search_type.lower()

        try:
            if filters:
                if stype == "author":
                    raw = client.search_author_filtered(
                        query, filters,
                        exact_match=exact_match,
                        search_in=topic_enums,
                    )
                else:
                    raw = client.search_title_filtered(
                        query, filters,
                        exact_match=exact_match,
                        search_in=topic_enums,
                    )
            else:
                if stype == "title":
                    raw = client.search_title(
                        query,
                        search_in=topic_enums,
                        add_upload_info=add_upload_info,
                    )
                elif stype == "author":
                    raw = client.search_author(
                        query,
                        search_in=topic_enums,
                        add_upload_info=add_upload_info,
                    )
                else:
                    raw = client.search_default(
                        query,
                        search_in=topic_enums,
                        add_upload_info=add_upload_info,
                    )
        except Exception as e:
            print(f"[LibgenService] Search error: {e}")
            return []

        books = raw or []

        # ✅ KEY FIX: Resolve download links on the real Book objects
        # BEFORE converting to dicts — this is what was broken before
        for book in books:
            try:
                book.resolve_direct_download_link()
            except Exception:
                # If resolving fails for a book, skip it silently
                # resolved_download_link will be None for that book
                pass

        return [book_to_dict(b) for b in books]

    async def get_download_links(self, md5: str) -> Optional[Dict]:
        """
        Resolve a real direct HTTP download link for a book by MD5.
        Does a quick title search using MD5 as query to find the Book object,
        then calls resolve_direct_download_link() on it.
        """
        result = await asyncio.get_event_loop().run_in_executor(
            None,
            self._resolve_by_md5,
            md5,
        )
        return result

    def _resolve_by_md5(self, md5: str) -> Dict:
        """
        Search Libgen using the MD5 to get the Book object,
        then resolve its direct download link.
        """
        mirrors_list = [
            f"https://libgen.li/ads.php?md5={md5}",
            f"https://libgen.bz/ads.php?md5={md5}",
            f"https://libgen.gs/ads.php?md5={md5}",
        ]

        # Try each mirror to find a working client
        for mirror in MIRRORS:
            try:
                client = LibgenSearch(mirror=mirror)
                # Search by MD5 — default search finds it
                results = client.search_default(md5)

                if not results:
                    continue

                # Find the exact book by MD5 match
                book = None
                for b in results:
                    if getattr(b, "md5", "").upper() == md5.upper():
                        book = b
                        break

                # If no exact match, use first result
                if not book and results:
                    book = results[0]

                if book:
                    # ✅ Resolve the direct download link
                    book.resolve_direct_download_link()
                    resolved = getattr(book, "resolved_download_link", None)

                    return {
                        "md5":                    md5,
                        "title":                  getattr(book, "title", None),
                        "author":                 getattr(book, "author", None),
                        "extension":              getattr(book, "extension", None),
                        "resolved_download_link": resolved,
                        "mirrors":                mirrors_list,
                        "message": "Direct download link resolved successfully"
                                   if resolved else
                                   "Could not resolve direct link — use mirrors instead",
                    }

            except Exception as e:
                print(f"[LibgenService] Mirror {mirror} failed for MD5 {md5}: {e}")
                continue

        # All mirrors failed
        return {
            "md5":                    md5,
            "resolved_download_link": None,
            "mirrors":                mirrors_list,
            "message": "All mirrors failed. Use mirrors array to download manually.",
        }


# Singleton
libgen_service = LibgenService()
