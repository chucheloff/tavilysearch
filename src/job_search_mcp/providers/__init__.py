from job_search_mcp.config import Settings
from job_search_mcp.providers.adzuna import AdzunaProvider
from job_search_mcp.providers.ashby import AshbyProvider
from job_search_mcp.providers.base import JobProvider
from job_search_mcp.providers.greenhouse import GreenhouseProvider
from job_search_mcp.providers.lever import LeverProvider
from job_search_mcp.providers.remotive import RemotiveProvider
from job_search_mcp.providers.tavily import TavilyProvider


def build_providers(settings: Settings) -> list[JobProvider]:
    providers: list[JobProvider] = []
    enabled = set(settings.provider_names)

    if "tavily" in enabled and settings.tavily_api_key:
        providers.append(TavilyProvider(settings))

    if "remotive" in enabled:
        providers.append(RemotiveProvider(settings))

    if "adzuna" in enabled and settings.adzuna_app_id and settings.adzuna_app_key:
        providers.append(AdzunaProvider(settings))

    if "greenhouse" in enabled and settings.greenhouse_board_token_list:
        providers.append(GreenhouseProvider(settings))

    if "lever" in enabled and settings.lever_site_list:
        providers.append(LeverProvider(settings))

    if "ashby" in enabled and settings.ashby_board_name_list:
        providers.append(AshbyProvider(settings))

    return providers
