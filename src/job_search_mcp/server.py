from typing import Annotated

from fastmcp import FastMCP
from pydantic import Field

from job_search_mcp.cache import SearchCache
from job_search_mcp.config import get_settings
from job_search_mcp.models import JobSearchCriteria, WorkMode
from job_search_mcp.providers import build_providers
from job_search_mcp.service import JobSearchService


settings = get_settings()
cache = SearchCache(settings.cache_path, settings.cache_ttl_seconds) if settings.cache_enabled else None
service = JobSearchService(build_providers(settings), cache=cache)
mcp = FastMCP("job-search-mcp")


@mcp.tool
async def search_job(
    query: Annotated[str, Field(description="Role, skill, stack, or free-form search text.")],
    location: Annotated[str | None, Field(description="City, country, region, or timezone.")] = None,
    work_mode: Annotated[WorkMode | None, Field(description="remote, hybrid, or onsite.")] = None,
    companies: Annotated[list[str] | None, Field(description="Company names to prefer.")] = None,
    tags: Annotated[list[str] | None, Field(description="Skills such as Python, Kubernetes, or LLM.")] = None,
    seniority: Annotated[str | None, Field(description="Level such as senior, staff, principal.")] = None,
    job_type: Annotated[str | None, Field(description="Employment type such as full-time or contract.")] = None,
    salary_min: Annotated[int | None, Field(ge=0, description="Minimum salary where supported.")] = None,
    salary_max: Annotated[int | None, Field(ge=0, description="Maximum salary where supported.")] = None,
    country: Annotated[str | None, Field(description="Market/country code or name where supported.")] = None,
    posted_within_days: Annotated[int | None, Field(ge=1, description="Freshness filter where supported.")] = None,
    limit: Annotated[int, Field(ge=1, le=50, description="Maximum jobs to return.")] = 10,
    sources: Annotated[list[str] | None, Field(description="Providers to query, for example tavily or remotive.")] = None,
) -> dict:
    """Search IT and tech job openings across configured providers."""

    criteria = JobSearchCriteria(
        query=query,
        location=location,
        work_mode=work_mode,
        companies=companies or [],
        tags=tags or [],
        seniority=seniority,
        job_type=job_type,
        salary_min=salary_min,
        salary_max=salary_max,
        country=country,
        posted_within_days=posted_within_days,
        limit=limit,
        sources=sources or [],
    )
    result = await service.search(criteria)
    return result.model_dump(mode="json")


@mcp.tool
def list_job_sources() -> dict:
    """List job providers enabled in this server process."""

    return {
        "enabled": service.provider_names,
        "configured": settings.provider_names,
        "notes": {
            "tavily": "Requires TAVILY_API_KEY and works best as discovery over public, indexed pages.",
            "remotive": "No key required; remote-job API with attribution/rate-limit constraints.",
            "adzuna": "Requires ADZUNA_APP_ID and ADZUNA_APP_KEY; broad aggregator with useful salary/location filters.",
            "greenhouse": "Requires GREENHOUSE_BOARD_TOKENS; structured public company boards.",
            "lever": "Requires LEVER_SITES; structured public company postings.",
            "ashby": "Requires ASHBY_BOARD_NAMES; structured public company postings with optional compensation.",
        },
    }


def main() -> None:
    """Run the MCP server.

    Defaults to stdio transport for local MCP clients. Set MCP_TRANSPORT=http
    (with optional MCP_HOST, MCP_PORT, MCP_PATH) to expose a Streamable HTTP
    server, e.g. when running inside a container behind a gateway.
    """
    import os

    transport = os.environ.get("MCP_TRANSPORT", "stdio").lower()
    if transport == "http":
        host = os.environ.get("MCP_HOST", "0.0.0.0")
        port = int(os.environ.get("MCP_PORT", "8000"))
        path = os.environ.get("MCP_PATH", "/mcp")
        mcp.run(transport="http", host=host, port=port, path=path)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
