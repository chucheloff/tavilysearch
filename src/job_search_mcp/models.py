from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


WorkMode = Literal["remote", "hybrid", "onsite"]


class JobSearchCriteria(BaseModel):
    query: str = Field(description="Role, skill, stack, or free-form search text.")
    location: str | None = Field(default=None, description="City, country, region, or timezone.")
    work_mode: WorkMode | None = Field(default=None, description="Preferred work mode.")
    companies: list[str] = Field(default_factory=list, description="Company names to prefer.")
    tags: list[str] = Field(default_factory=list, description="Skills or tags such as Python, ML, backend.")
    seniority: str | None = Field(default=None, description="Level such as intern, junior, senior, staff.")
    job_type: str | None = Field(default=None, description="Employment type such as full-time or contract.")
    salary_min: int | None = Field(default=None, ge=0, description="Minimum salary where supported.")
    salary_max: int | None = Field(default=None, ge=0, description="Maximum salary where supported.")
    country: str | None = Field(default=None, description="Market/country code or name where supported.")
    posted_within_days: int | None = Field(default=None, ge=1, description="Freshness filter where supported.")
    limit: int = Field(default=10, ge=1, le=50, description="Maximum normalized jobs to return.")
    sources: list[str] = Field(default_factory=list, description="Provider names to use, for example tavily.")


class JobPosting(BaseModel):
    title: str
    company: str | None = None
    location: str | None = None
    locations: list[str] = Field(default_factory=list)
    country: str | None = None
    work_mode: WorkMode | None = None
    workplace_type: str | None = None
    url: HttpUrl | str
    application_url: HttpUrl | str | None = None
    source_job_id: str | None = None
    source: str
    description: str | None = None
    description_html: str | None = None
    description_sections: list[dict[str, Any]] = Field(default_factory=list)
    posted_at: str | None = None
    updated_at: str | None = None
    expires_at: str | None = None
    salary: str | None = None
    salary_min: int | float | None = None
    salary_max: int | float | None = None
    salary_currency: str | None = None
    salary_interval: str | None = None
    compensation: dict[str, Any] = Field(default_factory=dict)
    department: str | None = None
    team: str | None = None
    employment_type: str | None = None
    seniority: str | None = None
    requisition_id: str | None = None
    language: str | None = None
    company_url: HttpUrl | str | None = None
    company_logo_url: HttpUrl | str | None = None
    apply_questions: list[dict[str, Any]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    raw: dict[str, Any] = Field(default_factory=dict)


class JobSearchResult(BaseModel):
    query: JobSearchCriteria
    jobs: list[JobPosting]
    provider_errors: dict[str, str] = Field(default_factory=dict)
