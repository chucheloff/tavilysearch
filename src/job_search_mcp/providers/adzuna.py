import httpx

from job_search_mcp.config import Settings
from job_search_mcp.models import JobPosting, JobSearchCriteria
from job_search_mcp.providers.base import JobProvider
from job_search_mcp.providers.utils import compact_dict, infer_work_mode


class AdzunaProvider(JobProvider):
    name = "adzuna"

    def __init__(self, settings: Settings) -> None:
        self._app_id = settings.adzuna_app_id
        self._app_key = settings.adzuna_app_key
        self._country = settings.adzuna_country
        self._timeout = settings.request_timeout_seconds

    async def search(self, criteria: JobSearchCriteria) -> list[JobPosting]:
        if not self._app_id or not self._app_key:
            return []

        country = (criteria.country or self._country).lower()
        params: dict[str, str | int] = {
            "app_id": self._app_id,
            "app_key": self._app_key,
            "results_per_page": min(criteria.limit, 50),
            "content-type": "application/json",
            "what": " ".join([criteria.query, *criteria.tags, *criteria.companies]).strip(),
        }
        if criteria.location:
            params["where"] = criteria.location
        elif criteria.work_mode == "remote":
            params["where"] = "remote"
        if criteria.salary_min is not None:
            params["salary_min"] = criteria.salary_min
        if criteria.salary_max is not None:
            params["salary_max"] = criteria.salary_max
        if criteria.posted_within_days:
            params["max_days_old"] = criteria.posted_within_days
        self._apply_job_type(params, criteria.job_type)

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(
                f"https://api.adzuna.com/v1/api/jobs/{country}/search/1",
                params=params,
            )
            response.raise_for_status()
            data = response.json()

        return [self._normalize_job(item) for item in data.get("results", [])]

    def _apply_job_type(self, params: dict[str, str | int], job_type: str | None) -> None:
        if not job_type:
            return
        normalized = job_type.lower().replace("_", "-")
        if normalized in {"full-time", "full time", "fulltime"}:
            params["full_time"] = 1
        elif normalized in {"part-time", "part time", "parttime"}:
            params["part_time"] = 1
        elif normalized in {"contract", "contractor"}:
            params["contract"] = 1
        elif normalized in {"permanent"}:
            params["permanent"] = 1

    def _normalize_job(self, item: dict) -> JobPosting:
        location_data = item.get("location") or {}
        location = location_data.get("display_name")
        areas = [value for value in location_data.get("area", []) if value]
        company = (item.get("company") or {}).get("display_name")
        salary_min = item.get("salary_min")
        salary_max = item.get("salary_max")
        salary = self._salary(salary_min, salary_max)
        category = item.get("category") or {}
        tags = [
            value
            for value in [
                category.get("label"),
                item.get("contract_time"),
                item.get("contract_type"),
            ]
            if value
        ]
        metadata = compact_dict(
            {
                "adref": item.get("adref"),
                "category": category,
                "contract_time": item.get("contract_time"),
                "contract_type": item.get("contract_type"),
                "latitude": item.get("latitude"),
                "longitude": item.get("longitude"),
                "salary_is_predicted": item.get("salary_is_predicted"),
                "location_area": areas,
            }
        )
        return JobPosting(
            title=item.get("title") or "Untitled Adzuna job",
            company=company,
            location=location,
            locations=[location, *areas] if location else areas,
            country=areas[0] if areas else None,
            work_mode=infer_work_mode(item.get("title"), item.get("description"), location),
            url=item.get("redirect_url", ""),
            source_job_id=str(item.get("id")) if item.get("id") is not None else None,
            source=self.name,
            description=item.get("description"),
            posted_at=item.get("created"),
            salary=salary,
            salary_min=salary_min,
            salary_max=salary_max,
            department=category.get("label"),
            employment_type=item.get("contract_time") or item.get("contract_type"),
            tags=tags,
            metadata=metadata,
            raw=item,
        )

    def _salary(self, salary_min: int | float | None, salary_max: int | float | None) -> str | None:
        if salary_min and salary_max:
            return f"{int(salary_min)}-{int(salary_max)}"
        if salary_min:
            return f"{int(salary_min)}+"
        if salary_max:
            return f"up to {int(salary_max)}"
        return None
