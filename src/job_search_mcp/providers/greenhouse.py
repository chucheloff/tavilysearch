import httpx

from job_search_mcp.config import Settings
from job_search_mcp.models import JobPosting, JobSearchCriteria
from job_search_mcp.providers.base import JobProvider
from job_search_mcp.providers.utils import clean_html, compact_dict, html_value, infer_work_mode, matches_common_filters


class GreenhouseProvider(JobProvider):
    name = "greenhouse"

    def __init__(self, settings: Settings) -> None:
        self._board_tokens = settings.greenhouse_board_token_list
        self._timeout = settings.request_timeout_seconds

    async def search(self, criteria: JobSearchCriteria) -> list[JobPosting]:
        if not self._board_tokens:
            return []

        jobs: list[JobPosting] = []
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            for token in self._board_tokens:
                response = await client.get(
                    f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs",
                    params={"content": "true", "pay_transparency": "true"},
                )
                response.raise_for_status()
                data = response.json()
                candidates = [
                    item
                    for item in data.get("jobs", [])
                    if self._likely_matches_list_item(criteria, token, item)
                ][: max(criteria.limit * 3, criteria.limit)]
                for item in candidates:
                    details = await self._fetch_job_details(client, token, item)
                    jobs.append(self._normalize_job(token, details or item))

        return [job for job in jobs if matches_common_filters(criteria, job)][: criteria.limit]

    def _likely_matches_list_item(self, criteria: JobSearchCriteria, board_token: str, item: dict) -> bool:
        location = (item.get("location") or {}).get("name") or ""
        departments = " ".join(department.get("name", "") for department in item.get("departments", []))
        offices = " ".join(office.get("name", "") for office in item.get("offices", []))
        haystack = " ".join(
            [
                item.get("title") or "",
                location,
                item.get("content") or "",
                departments,
                offices,
                board_token,
            ]
        ).lower()

        if criteria.location and criteria.location.lower() not in haystack:
            return False
        if criteria.companies and not any(company.lower() in haystack for company in criteria.companies):
            return False

        required = [criteria.query, *criteria.tags]
        if criteria.seniority:
            required.append(criteria.seniority)
        if criteria.job_type:
            required.append(criteria.job_type)
        return all(value.lower() in haystack for value in required if value)

    async def _fetch_job_details(self, client: httpx.AsyncClient, board_token: str, item: dict) -> dict | None:
        job_id = item.get("id")
        if job_id is None:
            return None
        response = await client.get(
            f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs/{job_id}",
            params={"questions": "true", "pay_transparency": "true"},
        )
        response.raise_for_status()
        details = response.json()
        return {**item, **details}

    def _normalize_job(self, board_token: str, item: dict) -> JobPosting:
        location = (item.get("location") or {}).get("name")
        content_html = html_value(item.get("content"))
        content = clean_html(item.get("content"))
        departments = item.get("departments") or []
        offices = item.get("offices") or []
        office_locations = [office.get("location") or office.get("name") for office in offices]
        locations = [value for value in [location, *office_locations] if value]
        pay_ranges = item.get("pay_input_ranges") or []
        questions = self._questions(item)
        tags = [department.get("name") for department in item.get("departments", []) if department.get("name")]
        return JobPosting(
            title=item.get("title") or "Untitled Greenhouse job",
            company=board_token,
            location=location,
            locations=locations,
            work_mode=infer_work_mode(item.get("title"), content, location),
            url=item.get("absolute_url", ""),
            application_url=item.get("absolute_url"),
            source_job_id=str(item.get("id")) if item.get("id") is not None else None,
            source=self.name,
            description=content,
            description_html=content_html,
            posted_at=item.get("updated_at"),
            updated_at=item.get("updated_at"),
            salary=self._salary(item),
            compensation={"pay_input_ranges": pay_ranges} if pay_ranges else {},
            department=tags[0] if tags else None,
            requisition_id=item.get("requisition_id"),
            language=item.get("language"),
            apply_questions=questions,
            tags=tags,
            metadata=compact_dict(
                {
                    "internal_job_id": item.get("internal_job_id"),
                    "metadata": item.get("metadata"),
                    "departments": departments,
                    "offices": offices,
                    "data_compliance": item.get("data_compliance"),
                    "compliance": item.get("compliance"),
                    "demographic_questions": item.get("demographic_questions"),
                    "location_questions": item.get("location_questions"),
                }
            ),
            raw=item,
        )

    def _salary(self, item: dict) -> str | None:
        ranges = item.get("pay_input_ranges") or []
        summaries = [entry.get("blurb") for entry in ranges if entry.get("blurb")]
        return "; ".join(summaries) or None

    def _questions(self, item: dict) -> list[dict]:
        questions: list[dict] = []
        for key in ("questions", "location_questions", "compliance"):
            values = item.get(key) or []
            if isinstance(values, list):
                questions.extend(values)
        demographic = item.get("demographic_questions")
        if isinstance(demographic, dict):
            questions.append({"type": "demographic_questions", **demographic})
        return questions
