# Job Search MCP

MCP server for searching IT and big tech job openings.

The server exposes:

- `search_job`: searches configured providers with common criteria.
- `list_job_sources`: reports enabled and configured providers.

Current providers:

- `tavily`: broad web discovery over public indexed job pages. Requires `TAVILY_API_KEY`.
- `remotive`: direct remote-jobs API. No API key required.
- `adzuna`: broad aggregator API. Requires `ADZUNA_APP_ID` and `ADZUNA_APP_KEY`.
- `greenhouse`: public Greenhouse company boards. Requires `GREENHOUSE_BOARD_TOKENS`.
- `lever`: public Lever company sites. Requires `LEVER_SITES`.
- `ashby`: public Ashby company boards. Requires `ASHBY_BOARD_NAMES`.

## Setup

```bash
uv sync
cp .env.example .env
```

Set `TAVILY_API_KEY` in `.env` if you want Tavily-backed discovery.

## Run

```bash
uv run job-search-mcp
```

Example MCP client configuration:

```json
{
  "mcpServers": {
    "job-search": {
      "command": "uv",
      "args": ["run", "job-search-mcp"],
      "cwd": "/Users/chch/Documents/git-projects/tavilysearch",
      "env": {
        "TAVILY_API_KEY": "tvly-your-key",
        "ENABLED_PROVIDERS": "tavily,remotive,adzuna,greenhouse,lever,ashby"
      }
    }
  }
}
```

## Criteria

`search_job` accepts:

- `query`: role, skill, stack, or free-form text.
- `location`: city, country, region, or timezone.
- `work_mode`: `remote`, `hybrid`, or `onsite`.
- `companies`: company names to prefer.
- `tags`: skills or tags such as `Python`, `Kubernetes`, `LLM`.
- `seniority`: level such as `senior`, `staff`, `principal`.
- `job_type`: employment type such as `full-time`, `contract`.
- `salary_min`: minimum salary where supported.
- `salary_max`: maximum salary where supported.
- `country`: market/country code or name where supported.
- `posted_within_days`: freshness filter where supported.
- `sources`: provider names, for example `["tavily", "remotive"]`.
- `limit`: max results.

## Provider Config

```bash
# Broad discovery.
TAVILY_API_KEY=tvly-your-key

# Broad aggregator. Country defaults to us.
ADZUNA_APP_ID=
ADZUNA_APP_KEY=
ADZUNA_COUNTRY=us

# Company-scoped ATS feeds.
GREENHOUSE_BOARD_TOKENS=openai,stripe
LEVER_SITES=netflix,scaleai
ASHBY_BOARD_NAMES=Anthropic

# Search cache.
CACHE_ENABLED=true
CACHE_PATH=.cache/job_search.sqlite3
CACHE_TTL_SECONDS=900
```

## Filter Behavior

- `query`: native for Tavily, Remotive, Adzuna; local text filter for Greenhouse/Lever/Ashby.
- `location`: native for Adzuna; local filter for Remotive and ATS providers.
- `work_mode`: native-ish for Remotive; Tavily query hint; inferred/local filter for ATS providers.
- `companies`: Tavily query hint; Adzuna keyword hint; Remotive supports one company name; ATS providers treat configured board/site names as company scope.
- `tags`: native query text for Tavily, Remotive, Adzuna; local text filter for ATS providers.
- `seniority`: query/local text filter.
- `job_type`: native for Adzuna when it maps to full-time, part-time, contract, or permanent; local text/tag filter elsewhere.
- `salary_min` and `salary_max`: native for Adzuna; Tavily query hint; local structured ATS support only when exposed by the board.
- `country`: native market selector for Adzuna; Tavily query hint.
- `posted_within_days`: native for Adzuna; local date filter for providers that return publication/update dates; Tavily query hint.

## Returned Job Data

Every provider returns the complete provider payload in `raw`. The server also normalizes as many analysis-friendly fields as each source exposes:

- identity and URLs: `source_job_id`, `url`, `application_url`, `requisition_id`
- company: `company`, `company_url`, `company_logo_url`
- location: `location`, `locations`, `country`, `work_mode`, `workplace_type`
- text: `description`, `description_html`, `description_sections`
- timing: `posted_at`, `updated_at`, `expires_at`
- compensation: `salary`, `salary_min`, `salary_max`, `salary_currency`, `salary_interval`, `compensation`
- org metadata: `department`, `team`, `employment_type`, `seniority`, `language`, `tags`, `metadata`
- application form data where public APIs expose it: `apply_questions`

Provider-specific notes:

- Greenhouse fetches job details per listing with `questions=true` and `pay_transparency=true`.
- Lever preserves structured `lists`, opening/body/additional sections, workplace type, and salary range.
- Ashby requests `includeCompensation=true` and preserves compensation tiers plus secondary locations.
- Adzuna preserves salary, geo/category/contract fields, and full search result payload.
- Remotive preserves full HTML description, logo, salary string, category, and location requirements.
- Tavily uses advanced search with raw page content enabled, when available.

See [docs/job-source-strategy.md](docs/job-source-strategy.md) for provider tradeoffs and next implementation targets.


## Docker / HTTP transport

A `Dockerfile` is included for running the server as an HTTP MCP service
(useful behind an API gateway or in compose stacks).

```bash
docker build -t tavilysearch:local .
docker run --rm -p 8000:8000 \
  -e TAVILY_API_KEY=tvly-... \
  -e ENABLED_PROVIDERS=tavily,remotive \
  tavilysearch:local
```

The image sets `MCP_TRANSPORT=http` by default (port 8000, path `/mcp`).
The server entrypoint also honors:

- `MCP_TRANSPORT` — `stdio` (default outside Docker) or `http`.
- `MCP_HOST` — bind address for HTTP transport (default `0.0.0.0`).
- `MCP_PORT` — TCP port for HTTP transport (default `8000`).
- `MCP_PATH` — URL path for the MCP endpoint (default `/mcp`).

Outside Docker the entrypoint still defaults to stdio, so existing MCP-client
configurations keep working.
