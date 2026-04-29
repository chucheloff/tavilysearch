# Job Source Strategy

## Recommended approach

Use a hybrid strategy:

1. Broad discovery provider: Tavily for public indexed pages across company career sites, LinkedIn result pages, and ATS-hosted job boards.
2. Structured APIs: direct ATS and job-board APIs where available, because they return normalized fields and fresher listings.
3. Optional enrichment: after collecting URLs, fetch/extract detail pages to normalize salary, level, location, and skills.

## Source classes

### Tavily web search

Good for discovery, especially when you do not know which ATS a company uses. It can restrict searches with `include_domains`, set `max_results`, and use `search_depth` to trade latency and relevance. Treat LinkedIn through Tavily as best-effort only: public indexed snippets can be useful, but LinkedIn's official job APIs are restricted partnerships and not a general search API.

### Direct ATS APIs

These are the best early targets for big tech and high-growth startups:

- Greenhouse: public Job Board API by board token, no auth for GET job-board data.
- Lever: Postings API by company/site, supports listing and query-like parameters but not global full-text search.
- Ashby: public job posting API by job board name, can include compensation data.
- SmartRecruiters: Posting API with query and filters, but API-key access.
- Workday: many enterprise career sites use Workday, but public access is less uniform and usually needs site-specific reverse engineering or HTML/API inspection.

### Aggregators and remote boards

- Adzuna: broad job aggregator API by country, keyword, location, salary, and company. Requires API credentials.
- Remotive: simple no-auth remote jobs API with search/category/company filters. Respect attribution and low polling frequency.
- Google Cloud Talent Solution: not a public web-wide job index. It is a job-search engine over jobs you ingest into your own tenant, useful later if we build a local index.

## MCP shape

Keep the MCP surface narrow:

- `search_job`: accepts query, location, work mode, companies, tags, seniority, job type, freshness, source list, and limit.
- `list_job_sources`: tells clients which providers are configured.

Internally, each provider maps the common criteria into its own API-specific parameters and returns normalized `JobPosting` objects.

## Implemented providers

- `tavily`: broad discovery over configured domains.
- `remotive`: direct remote-job API.
- `adzuna`: broad aggregator API, enabled when `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` are set.
- `greenhouse`: configured board tokens via `GREENHOUSE_BOARD_TOKENS`.
- `lever`: configured Lever site names via `LEVER_SITES`.
- `ashby`: configured Ashby board names via `ASHBY_BOARD_NAMES`.

## Cache

Search results are cached in SQLite when `CACHE_ENABLED=true`. The cache key is the normalized search criteria plus selected provider names, so repeated identical searches avoid repeated provider calls until `CACHE_TTL_SECONDS` expires.

## Data capture policy

The MCP server should preserve the maximum public payload available from each provider, because local analysis can always discard fields later but cannot recover omitted fields without another provider call.

- `raw` contains the full provider response for each job.
- Normalized fields expose common analysis dimensions across providers.
- Greenhouse performs a detail request per job so public application questions, location questions, compliance blocks, demographic questions, data compliance, and pay transparency ranges are retained when the board exposes them.
- Lever keeps the native structured section list, salary range, salary description, workplace type, country, commitment, department, team, opening/body/additional text, and all locations.
- Ashby keeps compensation summaries/tiers, primary and secondary locations, postal address data, listed/remote flags, department, team, employment type, and hosted/apply URLs.
- Adzuna keeps salary bounds, category, contract fields, coordinates, salary prediction flag, location area hierarchy, and redirect URL.
- Remotive keeps full HTML/plain descriptions, salary string, company logo, publication date, required candidate location, category, and job type.
- Tavily keeps the raw web result, snippet, score, discovered domain, and raw page content when the search API returns it.

## Filter map

- `query`: core role/skill text.
- `location`: city, country, region, timezone, or remote region.
- `work_mode`: `remote`, `hybrid`, `onsite`.
- `companies`: names to prefer; strongest for Tavily/Adzuna/Remotive and indirectly represented by configured ATS boards.
- `tags`: skills such as Python, Kubernetes, LLM, backend, security.
- `seniority`: intern, junior, mid, senior, staff, principal, manager.
- `job_type`: full-time, part-time, contract, permanent, internship.
- `salary_min` / `salary_max`: best with Adzuna and some ATS compensation fields.
- `country`: best with Adzuna market codes such as `us`, `gb`, `de`, `ca`.
- `posted_within_days`: best with Adzuna and direct ATS providers that expose dates.
