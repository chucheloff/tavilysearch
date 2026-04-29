import hashlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Any

from job_search_mcp.models import JobSearchCriteria, JobSearchResult


class SearchCache:
    def __init__(self, path: str, ttl_seconds: int) -> None:
        self._path = Path(path)
        self._ttl_seconds = ttl_seconds
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def get(self, criteria: JobSearchCriteria, providers: list[str]) -> JobSearchResult | None:
        key = self._key(criteria, providers)
        now = int(time.time())
        with sqlite3.connect(self._path) as connection:
            row = connection.execute(
                "SELECT payload, created_at FROM search_cache WHERE cache_key = ?",
                (key,),
            ).fetchone()
        if row is None:
            return None

        payload, created_at = row
        if now - int(created_at) > self._ttl_seconds:
            self.delete(criteria, providers)
            return None

        return JobSearchResult.model_validate_json(payload)

    def set(self, criteria: JobSearchCriteria, providers: list[str], result: JobSearchResult) -> None:
        key = self._key(criteria, providers)
        payload = result.model_dump_json()
        with sqlite3.connect(self._path) as connection:
            connection.execute(
                """
                INSERT INTO search_cache(cache_key, payload, created_at)
                VALUES (?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    payload = excluded.payload,
                    created_at = excluded.created_at
                """,
                (key, payload, int(time.time())),
            )

    def delete(self, criteria: JobSearchCriteria, providers: list[str]) -> None:
        with sqlite3.connect(self._path) as connection:
            connection.execute(
                "DELETE FROM search_cache WHERE cache_key = ?",
                (self._key(criteria, providers),),
            )

    def _init_db(self) -> None:
        with sqlite3.connect(self._path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS search_cache (
                    cache_key TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                )
                """
            )

    def _key(self, criteria: JobSearchCriteria, providers: list[str]) -> str:
        data: dict[str, Any] = criteria.model_dump(mode="json")
        data["selected_providers"] = sorted(providers)
        normalized = json.dumps(data, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
