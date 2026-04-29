from urllib.parse import urlparse

import httpx

from job_search_mcp.config import Settings
from job_search_mcp.models import JobPosting, JobSearchCriteria
from job_search_mcp.providers.base import JobProvider


class TavilyProvider(JobProvider):
    name = "tavily"

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.tavily_api_key
        self._domains = settings.tavily_domain_list
        self._timeout = settings.request_timeout_seconds

    async def search(self, criteria: JobSearchCriteria) -> list[JobPosting]:
        if not self._api_key:
            return []

        query = self._build_query(criteria)
        payload = {
            "query": query,
            "topic": "general",
            "search_depth": "advanced",
            "max_results": min(criteria.limit, 20),
            "include_domains": self._domains,
            "include_answer": False,
            "include_raw_content": True,
        }

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        return [self._normalize_result(item) for item in data.get("results", [])]

    def _build_query(self, criteria: JobSearchCriteria) -> str:
        parts = [criteria.query, "job opening OR careers OR hiring"]
        if criteria.tags:
            parts.append(" ".join(criteria.tags))
        if criteria.companies:
            parts.append(" OR ".join(f'"{company}"' for company in criteria.companies))
        if criteria.location:
            parts.append(criteria.location)
        if criteria.work_mode:
            parts.append(criteria.work_mode)
        if criteria.seniority:
            parts.append(criteria.seniority)
        if criteria.job_type:
            parts.append(criteria.job_type)
        if criteria.salary_min:
            parts.append(f"salary above {criteria.salary_min}")
        if criteria.salary_max:
            parts.append(f"salary below {criteria.salary_max}")
        if criteria.country:
            parts.append(criteria.country)
        if criteria.posted_within_days:
            parts.append(f"posted within {criteria.posted_within_days} days")
        return " ".join(parts)

    def _normalize_result(self, item: dict) -> JobPosting:
        url = item.get("url", "")
        domain = urlparse(url).netloc.removeprefix("www.")
        title = item.get("title") or "Untitled job result"
        content = item.get("content") or None
        raw_content = item.get("raw_content") or None
        return JobPosting(
            title=title,
            company=domain or None,
            url=url,
            source=self.name,
            description=raw_content or content,
            metadata={
                "score": item.get("score"),
                "published_date": item.get("published_date"),
                "domain": domain,
                "snippet": content,
            },
            raw=item,
        )
