import asyncio
import os
import unittest

from job_search_mcp.config import Settings, get_settings
from job_search_mcp.models import JobPosting, JobSearchCriteria
from job_search_mcp.providers.adzuna import AdzunaProvider
from job_search_mcp.providers.ashby import AshbyProvider
from job_search_mcp.providers.greenhouse import GreenhouseProvider
from job_search_mcp.providers.lever import LeverProvider
from job_search_mcp.providers.remotive import RemotiveProvider
from job_search_mcp.providers.tavily import TavilyProvider


@unittest.skipUnless(
    os.getenv("RUN_LIVE_JOB_SEARCH_TESTS") == "1",
    "set RUN_LIVE_JOB_SEARCH_TESTS=1 to run live provider tests",
)
class LiveProviderShapeTest(unittest.IsolatedAsyncioTestCase):
    async def test_live_providers_return_unified_job_shape(self) -> None:
        base = get_settings()
        providers = [
            ("adzuna", AdzunaProvider(base), JobSearchCriteria(query="software engineer", location="London", country="gb", limit=1)),
            ("remotive", RemotiveProvider(base), JobSearchCriteria(query="software engineer", limit=1)),
            ("greenhouse", GreenhouseProvider(Settings(GREENHOUSE_BOARD_TOKENS="stripe")), JobSearchCriteria(query="software engineer", limit=1)),
            ("lever", LeverProvider(Settings(LEVER_SITES="Flex")), JobSearchCriteria(query="software engineer", limit=1)),
            ("ashby", AshbyProvider(Settings(ASHBY_BOARD_NAMES="Ashby")), JobSearchCriteria(query="software engineer", limit=1)),
        ]
        if base.tavily_api_key:
            providers.append(
                ("tavily", TavilyProvider(base), JobSearchCriteria(query="software engineer", companies=["Stripe"], limit=1))
            )

        for name, provider, criteria in providers:
            with self.subTest(provider=name):
                jobs = await asyncio.wait_for(provider.search(criteria), timeout=45)
                self.assertGreater(len(jobs), 0)
                self._assert_unified_shape(jobs[0])

    def _assert_unified_shape(self, job: JobPosting) -> None:
        self.assertIsInstance(job.title, str)
        self.assertTrue(job.title)
        self.assertIsInstance(job.source, str)
        self.assertTrue(str(job.url))
        self.assertIsInstance(job.locations, list)
        self.assertIsInstance(job.tags, list)
        self.assertIsInstance(job.compensation, dict)
        self.assertIsInstance(job.apply_questions, list)
        self.assertIsInstance(job.metadata, dict)
        self.assertIsInstance(job.raw, dict)
