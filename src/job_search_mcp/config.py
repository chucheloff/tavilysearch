from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    tavily_api_key: str | None = Field(default=None, alias="TAVILY_API_KEY")
    tavily_domains: str = Field(
        default=(
            "linkedin.com,jobs.lever.co,boards.greenhouse.io,api.ashbyhq.com,"
            "smartrecruiters.com,workable.com,amazon.jobs,careers.google.com,"
            "metacareers.com,microsoft.com,apple.com,nvidia.com,openai.com,"
            "stripe.com,netflix.com,databricks.com,anthropic.com"
        ),
        alias="TAVILY_DOMAINS",
    )

    enabled_providers: str = Field(
        default="tavily,remotive,adzuna,greenhouse,lever,ashby",
        alias="ENABLED_PROVIDERS",
    )
    request_timeout_seconds: float = Field(default=20.0, alias="REQUEST_TIMEOUT_SECONDS")
    cache_enabled: bool = Field(default=True, alias="CACHE_ENABLED")
    cache_path: str = Field(default=".cache/job_search.sqlite3", alias="CACHE_PATH")
    cache_ttl_seconds: int = Field(default=900, alias="CACHE_TTL_SECONDS")

    adzuna_app_id: str | None = Field(default=None, alias="ADZUNA_APP_ID")
    adzuna_app_key: str | None = Field(default=None, alias="ADZUNA_APP_KEY")
    adzuna_country: str = Field(default="us", alias="ADZUNA_COUNTRY")

    greenhouse_board_tokens: str = Field(default="", alias="GREENHOUSE_BOARD_TOKENS")
    lever_sites: str = Field(default="", alias="LEVER_SITES")
    ashby_board_names: str = Field(default="", alias="ASHBY_BOARD_NAMES")

    @property
    def provider_names(self) -> list[str]:
        return _split_csv(self.enabled_providers)

    @property
    def tavily_domain_list(self) -> list[str]:
        return _split_csv(self.tavily_domains)

    @property
    def greenhouse_board_token_list(self) -> list[str]:
        return _split_csv(self.greenhouse_board_tokens)

    @property
    def lever_site_list(self) -> list[str]:
        return _split_csv(self.lever_sites)

    @property
    def ashby_board_name_list(self) -> list[str]:
        return _split_csv(self.ashby_board_names)


@lru_cache
def get_settings() -> Settings:
    return Settings()
