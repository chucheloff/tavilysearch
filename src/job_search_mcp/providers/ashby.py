import httpx

from job_search_mcp.config import Settings
from job_search_mcp.models import JobPosting, JobSearchCriteria
from job_search_mcp.providers.base import JobProvider
from job_search_mcp.providers.utils import clean_html, compact_dict, html_value, infer_work_mode, matches_common_filters


class AshbyProvider(JobProvider):
    name = "ashby"

    def __init__(self, settings: Settings) -> None:
        self._board_names = settings.ashby_board_name_list
        self._timeout = settings.request_timeout_seconds

    async def search(self, criteria: JobSearchCriteria) -> list[JobPosting]:
        if not self._board_names:
            return []

        jobs: list[JobPosting] = []
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            for board_name in self._board_names:
                response = await client.get(
                    f"https://api.ashbyhq.com/posting-api/job-board/{board_name}",
                    params={"includeCompensation": "true"},
                )
                response.raise_for_status()
                data = response.json()
                jobs.extend(self._normalize_job(board_name, item) for item in data.get("jobs", []))

        return [job for job in jobs if matches_common_filters(criteria, job)][: criteria.limit]

    def _normalize_job(self, board_name: str, item: dict) -> JobPosting:
        description_html = html_value(item.get("descriptionHtml"))
        description = item.get("descriptionPlain") or clean_html(description_html)
        compensation = item.get("compensation") or {}
        secondary_locations = item.get("secondaryLocations") or []
        locations = [item.get("location")]
        locations.extend(location.get("location") for location in secondary_locations)
        locations = [location for location in locations if location]
        tags = [
            value
            for value in [item.get("department"), item.get("team"), item.get("employmentType"), item.get("workplaceType")]
            if value
        ]
        return JobPosting(
            title=item.get("title") or "Untitled Ashby job",
            company=board_name,
            location=item.get("location"),
            locations=locations,
            country=self._country(item),
            work_mode="remote" if item.get("isRemote") else infer_work_mode(item.get("workplaceType"), item.get("location"), description),
            workplace_type=item.get("workplaceType"),
            url=item.get("jobUrl") or item.get("applyUrl") or "",
            application_url=item.get("applyUrl"),
            source_job_id=item.get("id"),
            source=self.name,
            description=description,
            description_html=description_html,
            posted_at=item.get("publishedAt"),
            updated_at=item.get("updatedAt"),
            salary=self._salary(item),
            compensation=compensation,
            department=item.get("department"),
            team=item.get("team"),
            employment_type=item.get("employmentType"),
            tags=tags,
            metadata=compact_dict(
                {
                    "isListed": item.get("isListed"),
                    "isRemote": item.get("isRemote"),
                    "postalAddress": item.get("postalAddress"),
                    "secondaryLocations": secondary_locations,
                    "compensation": compensation,
                }
            ),
            raw=item,
        )

    def _salary(self, item: dict) -> str | None:
        compensation = item.get("compensation") or {}
        return (
            compensation.get("scrapeableCompensationSalarySummary")
            or compensation.get("compensationTierSummary")
        )

    def _country(self, item: dict) -> str | None:
        postal = item.get("postalAddress") or {}
        if postal.get("addressCountry"):
            return postal.get("addressCountry")
        for location in item.get("secondaryLocations") or []:
            address = location.get("address") or {}
            if address.get("addressCountry"):
                return address.get("addressCountry")
        return None
