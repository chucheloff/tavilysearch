import httpx

from job_search_mcp.config import Settings
from job_search_mcp.models import JobPosting, JobSearchCriteria
from job_search_mcp.providers.base import JobProvider
from job_search_mcp.providers.utils import clean_html, compact_dict


class RemotiveProvider(JobProvider):
    name = "remotive"

    def __init__(self, settings: Settings) -> None:
        self._timeout = settings.request_timeout_seconds

    async def search(self, criteria: JobSearchCriteria) -> list[JobPosting]:
        params: dict[str, str | int] = {
            "search": " ".join([criteria.query, *criteria.tags]).strip(),
            "limit": criteria.limit,
        }
        if criteria.companies:
            params["company_name"] = criteria.companies[0]

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get("https://remotive.com/api/remote-jobs", params=params)
            response.raise_for_status()
            data = response.json()

        jobs = [self._normalize_job(item) for item in data.get("jobs", [])]
        if criteria.location:
            needle = criteria.location.lower()
            jobs = [
                job
                for job in jobs
                if job.location and (needle in job.location.lower() or "worldwide" in job.location.lower())
            ]
        if criteria.job_type:
            needle = criteria.job_type.replace("-", "_").lower()
            jobs = [job for job in jobs if any(needle in tag.lower() for tag in job.tags)]
        return jobs[: criteria.limit]

    def _normalize_job(self, item: dict) -> JobPosting:
        description_html = item.get("description")
        tags = [value for value in [item.get("category"), item.get("job_type")] if value]
        return JobPosting(
            title=item.get("title") or "Untitled Remotive job",
            company=item.get("company_name"),
            location=item.get("candidate_required_location"),
            locations=[item.get("candidate_required_location")] if item.get("candidate_required_location") else [],
            work_mode="remote",
            workplace_type="remote",
            url=item.get("url", ""),
            application_url=item.get("url"),
            source_job_id=str(item.get("id")) if item.get("id") is not None else None,
            source=self.name,
            description=clean_html(description_html),
            description_html=description_html,
            posted_at=item.get("publication_date"),
            salary=item.get("salary"),
            company_logo_url=item.get("company_logo_url") or item.get("company_logo"),
            employment_type=item.get("job_type"),
            department=item.get("category"),
            tags=tags,
            metadata=compact_dict(
                {
                    "candidate_required_location": item.get("candidate_required_location"),
                    "category": item.get("category"),
                    "job_type": item.get("job_type"),
                    "publication_date": item.get("publication_date"),
                }
            ),
            raw=item,
        )
