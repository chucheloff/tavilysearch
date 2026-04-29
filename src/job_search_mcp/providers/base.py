from abc import ABC, abstractmethod

from job_search_mcp.models import JobPosting, JobSearchCriteria


class JobProvider(ABC):
    name: str

    @abstractmethod
    async def search(self, criteria: JobSearchCriteria) -> list[JobPosting]:
        """Return normalized job postings for a search query."""
