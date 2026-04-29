from datetime import UTC, datetime, timedelta
from html import unescape
import re

from job_search_mcp.models import JobPosting, JobSearchCriteria


_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")


def clean_html(value: str | None, limit: int | None = None) -> str | None:
    if not value:
        return None
    cleaned = unescape(_TAG_RE.sub(" ", value))
    cleaned = _SPACE_RE.sub(" ", cleaned).strip()
    if limit:
        cleaned = cleaned[:limit]
    return cleaned or None


def html_value(value: str | None) -> str | None:
    if not value:
        return None
    return unescape(value)


def compact_dict(value: dict) -> dict:
    return {key: item for key, item in value.items() if item not in (None, "", [], {})}


def infer_work_mode(*values: str | None) -> str | None:
    text = " ".join(value or "" for value in values).lower()
    if "remote" in text:
        return "remote"
    if "hybrid" in text:
        return "hybrid"
    if "onsite" in text or "on-site" in text or "office" in text:
        return "onsite"
    return None


def parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def parse_epoch_millis(value: int | float | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromtimestamp(value / 1000, tz=UTC)


def posted_within(posted_at: str | None, days: int | None) -> bool:
    if not days or not posted_at:
        return True
    parsed = parse_iso_datetime(posted_at)
    if not parsed:
        return True
    return parsed >= datetime.now(UTC) - timedelta(days=days)


def matches_text(criteria: JobSearchCriteria, job: JobPosting) -> bool:
    haystack = " ".join(
        [
            job.title,
            job.company or "",
            job.location or "",
            job.description or "",
            " ".join(job.tags),
        ]
    ).lower()

    if criteria.companies:
        companies = [company.lower() for company in criteria.companies]
        if not any(company in haystack for company in companies):
            return False

    needles = [criteria.query, *criteria.tags]
    if criteria.seniority:
        needles.append(criteria.seniority)
    if criteria.job_type:
        needles.append(criteria.job_type)

    return all(needle.lower() in haystack for needle in needles if needle)


def matches_common_filters(criteria: JobSearchCriteria, job: JobPosting) -> bool:
    if criteria.location and job.location:
        location = criteria.location.lower()
        if location not in job.location.lower() and "worldwide" not in job.location.lower():
            return False
    if criteria.work_mode and job.work_mode and criteria.work_mode != job.work_mode:
        return False
    if not posted_within(job.posted_at, criteria.posted_within_days):
        return False
    return matches_text(criteria, job)
