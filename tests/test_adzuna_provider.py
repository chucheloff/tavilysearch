import unittest
import os
from unittest.mock import patch

from job_search_mcp.config import Settings
from job_search_mcp.models import JobSearchCriteria
from job_search_mcp.providers.adzuna import AdzunaProvider


class _FakeResponse:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {
            "results": [
                {
                    "title": "Software Engineer",
                    "company": {"display_name": "Example Tech"},
                    "location": {"display_name": "London, UK"},
                    "redirect_url": "https://example.com/jobs/software-engineer",
                    "description": "Build backend services for product teams.",
                    "created": "2026-04-28T10:00:00Z",
                    "id": "123",
                    "latitude": 51.5072,
                    "longitude": -0.1276,
                    "salary_is_predicted": "0",
                    "salary_min": 80000,
                    "salary_max": 110000,
                    "category": {"label": "IT Jobs"},
                    "contract_time": "full_time",
                    "contract_type": "permanent",
                }
            ]
        }


class _FakeAsyncClient:
    requested_url: str | None = None
    requested_params: dict | None = None

    def __init__(self, timeout: float) -> None:
        self.timeout = timeout

    async def __aenter__(self) -> "_FakeAsyncClient":
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        return None

    async def get(self, url: str, params: dict) -> _FakeResponse:
        _FakeAsyncClient.requested_url = url
        _FakeAsyncClient.requested_params = params
        return _FakeResponse()


class AdzunaProviderTest(unittest.IsolatedAsyncioTestCase):
    async def test_search_swe_position_in_uk(self) -> None:
        settings = Settings(
            ADZUNA_APP_ID="test-app-id",
            ADZUNA_APP_KEY="test-app-key",
            ADZUNA_COUNTRY="us",
        )
        criteria = JobSearchCriteria(
            query="SWE",
            location="United Kingdom",
            country="gb",
            job_type="full-time",
            salary_min=70000,
            limit=3,
        )

        with patch("job_search_mcp.providers.adzuna.httpx.AsyncClient", _FakeAsyncClient):
            jobs = await AdzunaProvider(settings).search(criteria)

        self.assertEqual(_FakeAsyncClient.requested_url, "https://api.adzuna.com/v1/api/jobs/gb/search/1")
        self.assertEqual(_FakeAsyncClient.requested_params["what"], "SWE")
        self.assertEqual(_FakeAsyncClient.requested_params["where"], "United Kingdom")
        self.assertEqual(_FakeAsyncClient.requested_params["salary_min"], 70000)
        self.assertEqual(_FakeAsyncClient.requested_params["full_time"], 1)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].title, "Software Engineer")
        self.assertEqual(jobs[0].company, "Example Tech")
        self.assertEqual(jobs[0].location, "London, UK")
        self.assertEqual(jobs[0].salary, "80000-110000")
        self.assertEqual(jobs[0].source_job_id, "123")
        self.assertEqual(jobs[0].salary_min, 80000)
        self.assertEqual(jobs[0].salary_max, 110000)
        self.assertEqual(jobs[0].department, "IT Jobs")
        self.assertEqual(jobs[0].employment_type, "full_time")
        self.assertEqual(jobs[0].metadata["latitude"], 51.5072)


@unittest.skipUnless(
    os.getenv("RUN_LIVE_JOB_SEARCH_TESTS") == "1",
    "set RUN_LIVE_JOB_SEARCH_TESTS=1 to run live provider tests",
)
class AdzunaLiveProviderTest(unittest.IsolatedAsyncioTestCase):
    async def test_live_search_swe_position_in_uk(self) -> None:
        settings = Settings()
        criteria = JobSearchCriteria(
            query="software engineer",
            location="London",
            country="gb",
            limit=3,
        )

        jobs = await AdzunaProvider(settings).search(criteria)

        self.assertGreater(len(jobs), 0)
        self.assertTrue(any("software" in job.title.lower() for job in jobs))


if __name__ == "__main__":
    unittest.main()
