"""
Simple in-memory TTL cache for BookVault API.
Avoids hammering Libgen with repeated identical queries.
"""

import time
import hashlib
import json
from typing import Any, Optional
from config import settings


class TTLCache:
    def __init__(self, ttl: int = 300):
        self.ttl = ttl
        self._store: dict = {}

    def _make_key(self, *args, **kwargs) -> str:
        raw = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True)
        return hashlib.md5(raw.encode()).hexdigest()

    def get(self, key: str) -> Optional[Any]:
        if key in self._store:
            value, expires_at = self._store[key]
            if time.time() < expires_at:
                return value
            del self._store[key]
        return None

    def set(self, key: str, value: Any) -> None:
        self._store[key] = (value, time.time() + self.ttl)

    def make_key(self, **kwargs) -> str:
        return self._make_key(**kwargs)

    def invalidate(self, key: str) -> None:
        self._store.pop(key, None)

    def clear(self) -> None:
        self._store.clear()

    @property
    def size(self) -> int:
        # Purge expired on read
        now = time.time()
        self._store = {k: v for k, v in self._store.items() if v[1] > now}
        return len(self._store)


# Global cache instance
cache = TTLCache(ttl=settings.CACHE_TTL)
