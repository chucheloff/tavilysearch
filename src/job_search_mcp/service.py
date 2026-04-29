import asyncio

from job_search_mcp.cache import SearchCache
from job_search_mcp.models import JobPosting, JobSearchCriteria, JobSearchResult
from job_search_mcp.providers.base import JobProvider


class JobSearchService:
    def __init__(self, providers: list[JobProvider], cache: SearchCache | None = None) -> None:
        self._providers = {provider.name: provider for provider in providers}
        self._cache = cache

    @property
    def provider_names(self) -> list[str]:
        return sorted(self._providers)

    async def search(self, criteria: JobSearchCriteria) -> JobSearchResult:
        selected_names = criteria.sources or self.provider_names
        selected = [self._providers[name] for name in selected_names if name in self._providers]
        selected_provider_names = [provider.name for provider in selected]

        if self._cache:
            cached = self._cache.get(criteria, selected_provider_names)
            if cached:
                return cached

        jobs: list[JobPosting] = []
        errors: dict[str, str] = {}
        results = await asyncio.gather(
            *(provider.search(criteria) for provider in selected),
            return_exceptions=True,
        )

        for provider, result in zip(selected, results, strict=True):
            if isinstance(result, Exception):
                errors[provider.name] = str(result)
            else:
                jobs.extend(result)

        result = JobSearchResult(
            query=criteria,
            jobs=self._dedupe(jobs)[: criteria.limit],
            provider_errors=errors,
        )
        if self._cache and result.jobs:
            self._cache.set(criteria, selected_provider_names, result)
        return result

    def _dedupe(self, jobs: list[JobPosting]) -> list[JobPosting]:
        seen: set[str] = set()
        unique: list[JobPosting] = []
        for job in jobs:
            key = str(job.url).rstrip("/")
            if key in seen:
                continue
            seen.add(key)
            unique.append(job)
        return unique
