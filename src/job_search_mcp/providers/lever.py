import httpx

from job_search_mcp.config import Settings
from job_search_mcp.models import JobPosting, JobSearchCriteria
from job_search_mcp.providers.base import JobProvider
from job_search_mcp.providers.utils import clean_html, compact_dict, html_value, infer_work_mode, matches_common_filters, parse_epoch_millis


class LeverProvider(JobProvider):
    name = "lever"

    def __init__(self, settings: Settings) -> None:
        self._sites = settings.lever_site_list
        self._timeout = settings.request_timeout_seconds

    async def search(self, criteria: JobSearchCriteria) -> list[JobPosting]:
        if not self._sites:
            return []

        jobs: list[JobPosting] = []
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            for site in self._sites:
                response = await client.get(
                    f"https://api.lever.co/v0/postings/{site}",
                    params={"mode": "json"},
                )
                response.raise_for_status()
                data = response.json()
                jobs.extend(self._normalize_job(site, item) for item in data)

        return [job for job in jobs if matches_common_filters(criteria, job)][: criteria.limit]

    def _normalize_job(self, site: str, item: dict) -> JobPosting:
        categories = item.get("categories") or {}
        posted = parse_epoch_millis(item.get("createdAt"))
        updated = parse_epoch_millis(item.get("updatedAt"))
        salary_range = item.get("salaryRange") or {}
        description_html = html_value(item.get("description"))
        description = item.get("descriptionPlain") or clean_html(description_html)
        all_locations = categories.get("allLocations") or []
        locations = [value for value in [categories.get("location"), *all_locations] if value]
        lists = item.get("lists") or []
        sections = [
            {
                "title": section.get("text"),
                "content_html": html_value(section.get("content")),
                "content": clean_html(section.get("content")),
            }
            for section in lists
        ]
        tags = [
            value
            for value in [
                categories.get("team"),
                categories.get("department"),
                categories.get("commitment"),
                item.get("workplaceType"),
            ]
            if isinstance(value, str) and value
        ]
        return JobPosting(
            title=item.get("text") or "Untitled Lever job",
            company=site,
            location=categories.get("location"),
            locations=locations,
            country=item.get("country"),
            work_mode=infer_work_mode(item.get("workplaceType"), categories.get("location"), description),
            workplace_type=item.get("workplaceType"),
            url=item.get("hostedUrl") or item.get("applyUrl") or "",
            application_url=item.get("applyUrl"),
            source_job_id=item.get("id"),
            source=self.name,
            description=description,
            description_html=description_html,
            description_sections=sections,
            posted_at=posted.isoformat() if posted else None,
            updated_at=updated.isoformat() if updated else None,
            salary=self._salary(item),
            salary_min=salary_range.get("min"),
            salary_max=salary_range.get("max"),
            salary_currency=salary_range.get("currency"),
            salary_interval=salary_range.get("interval"),
            compensation=compact_dict(
                {
                    "salaryRange": salary_range,
                    "salaryDescription": html_value(item.get("salaryDescription")),
                    "salaryDescriptionPlain": item.get("salaryDescriptionPlain"),
                }
            ),
            department=categories.get("department"),
            team=categories.get("team"),
            employment_type=categories.get("commitment"),
            tags=tags,
            metadata=compact_dict(
                {
                    "categories": categories,
                    "opening": html_value(item.get("opening")),
                    "openingPlain": item.get("openingPlain"),
                    "descriptionBody": html_value(item.get("descriptionBody")),
                    "descriptionBodyPlain": item.get("descriptionBodyPlain"),
                    "additional": html_value(item.get("additional")),
                    "additionalPlain": item.get("additionalPlain"),
                    "lists": lists,
                    "createdAt": item.get("createdAt"),
                    "updatedAt": item.get("updatedAt"),
                }
            ),
            raw=item,
        )

    def _salary(self, item: dict) -> str | None:
        salary_range = item.get("salaryRange") or {}
        salary_min = salary_range.get("min")
        salary_max = salary_range.get("max")
        currency = salary_range.get("currency")
        interval = salary_range.get("interval")
        if salary_min is None and salary_max is None:
            return item.get("salaryDescriptionPlain")
        amount = f"{salary_min or ''}-{salary_max or ''}".strip("-")
        return " ".join(value for value in [amount, currency, interval] if value)
