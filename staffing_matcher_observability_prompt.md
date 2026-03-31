# Staffing Matcher — Observability Feature Prompt

> Use in Windsurf Cascade (Planning mode).
> Reference this file in the Cascade input:
> "Read `staffing_matcher_observability_prompt.md` and implement observability
>  as described. Start with Deliverable 1 and wait for my confirmation before proceeding."

---

## Context

The Staffing Matcher application is fully implemented with the following stack:
- **FastAPI** — REST API layer
- **LangGraph** — typed state graph for the matching agent pipeline
- **Anthropic Claude** — LLM semantic scorer, called through a `LLMClient` interface
- **Pydantic v2** — all data models and settings
- **structlog** — to be introduced in this feature (not yet installed)
- **LangSmith** — to be introduced in this feature (not yet installed)

Do NOT refactor existing business logic. All changes in this feature are purely additive.
Existing function signatures, Pydantic models, and LangGraph graph definitions must not change
unless a change is strictly required to wire observability — in which case, note it explicitly
before making it.

---

## Observability strategy

### LangSmith — LangGraph nodes + LLM calls

LangSmith is the primary observability platform. It captures:
- LangGraph node entry/exit with state snapshots at each transition
- LLM calls: prompt sent, response received, token counts, latency
- Full run traces explorable in the LangSmith UI at https://smith.langchain.com

LangSmith is activated via environment variables only — no code changes to the graph itself
if the existing graph uses the standard LangChain/LangGraph tracing hooks.

### structlog — FastAPI requests + scoring dimensions

`structlog` provides structured JSON logging for:
- Every `POST /match/{opportunity_id}` and `POST /match/all` request (method, path,
  status code, duration_ms, opportunity_id)
- Every completed match run: opportunity_id, candidate_id, final_score,
  skill_score, seniority_score, cert_score, availability_score, semantic_score
- Agent errors and tool exceptions with full context

In local/dev, structlog renders human-readable coloured output via `ConsoleRenderer`.
In production (detected via `ENV=production` env var), it renders as JSON for CloudWatch ingestion.

---

## Deliverable 1 — Dependencies and environment

### 1.1 Add dependencies

Run the following (do not edit `pyproject.toml` directly):

```bash
uv add langsmith
uv add structlog
uv add python-dotenv   # if not already present
```

Dev dependencies (if not already present):
```bash
uv add --dev pytest-asyncio
```

### 1.2 Environment variables

Add the following to `.env.example` (create it if it does not exist).
Never write actual values — this file is documentation only and must be in `.gitignore`.

```dotenv
# LangSmith — LangGraph and LLM tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_api_key_here
LANGCHAIN_PROJECT=staffing-matcher

# Application environment (local | production)
ENV=local
```

Add the same keys (with empty values) to `.env` if a `.env` file exists in the project.
If it does not exist, create it with empty values and ensure it is in `.gitignore`.

### 1.3 Settings

In `src/staffing_matcher/core/settings.py` (or wherever `BaseSettings` is defined),
add the following fields without removing any existing fields:

```python
# Observability
langchain_tracing_v2: bool = False
langchain_api_key: str = ""
langchain_project: str = "staffing-matcher"
env: str = "local"  # "local" | "production"
```

Pydantic `BaseSettings` will populate these from environment variables automatically.
No other code changes are needed for LangSmith activation — the env vars are sufficient
when `LANGCHAIN_TRACING_V2=true`.

Confirm Deliverable 1 is complete before proceeding.

---

## Deliverable 2 — structlog setup

### 2.1 Logger factory

Create `src/staffing_matcher/core/logging.py`. This module is the single place where
structlog is configured. All other modules obtain their logger by calling `get_logger()`
from this module — never by calling `structlog.get_logger()` directly.

The module must:
- Detect `ENV=production` from settings and switch to JSON renderer automatically
- In local mode: use `ConsoleRenderer` with colours and timestamp
- In production mode: use `JSONRenderer` with ISO 8601 timestamps
- Add the following processors to every log event in both modes:
  - `structlog.stdlib.add_log_level`
  - `structlog.stdlib.add_logger_name`
  - `structlog.processors.TimeStamper(fmt="iso")`
  - `structlog.processors.StackInfoRenderer`
  - `structlog.processors.format_exc_info`

Public API of this module:

```python
def configure_logging(settings) -> None:
    """Call once at application startup in main.py / lifespan."""
    ...

def get_logger(name: str) -> structlog.BoundLogger:
    """Return a bound logger for the given module name."""
    ...
```

### 2.2 Startup wiring

In the FastAPI application entry point (wherever the `lifespan` context manager or
`startup` event is defined), call `configure_logging(settings)` as the very first
statement — before any other application initialisation.

### 2.3 Request logging middleware

Add a Starlette middleware class in `src/staffing_matcher/api/middleware.py`:

```python
class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Logs every request with method, path, status_code, duration_ms."""
```

It must:
- Start a timer before calling `await call_next(request)`
- Log at INFO level after the response is returned
- Include these fields in every log event:
  `method`, `path`, `status_code`, `duration_ms`, `request_id`
- Generate a `request_id` (UUID4) per request and add it to the response headers
  as `X-Request-ID` for client-side correlation

Register the middleware in the FastAPI app setup. It must wrap all routes.

### 2.4 Match run logging

In the scoring / result-assembly layer (wherever final scores are aggregated per candidate),
emit one structured log event per candidate result:

```python
log.info(
    "candidate_scored",
    opportunity_id=...,
    candidate_id=...,
    final_score=...,          # float, 0.0–1.0
    skill_score=...,
    seniority_score=...,
    cert_score=...,
    availability_score=...,
    semantic_score=...,
    available_date=...,       # ISO date string or None
    seniority_match=...,      # bool
)
```

Log at WARNING level (not INFO) if `final_score < 0.3` so low-quality matches
are easy to filter in the output.

### 2.5 Tool exception logging

In each deterministic tool function (`skill_match_tool`, `cert_match_tool`,
`seniority_check_tool`, `avail_check_tool`), wrap the function body in a try/except
and emit a structured ERROR log if an exception occurs:

```python
log.error(
    "tool_error",
    tool=<tool_name>,
    candidate_id=...,
    opportunity_id=...,
    error=str(e),
    exc_info=True,
)
```

Re-raise the exception after logging — do not swallow it.

Confirm Deliverable 2 is complete before proceeding.

---

## Deliverable 3 — LangSmith trace enrichment (optional but recommended)

LangSmith captures traces automatically via env vars. This deliverable adds explicit
metadata to make traces more useful in the LangSmith UI.

### 3.1 Run metadata

Wherever the LangGraph graph is invoked (the call to `graph.invoke()` or
`graph.astream()`), add LangSmith run metadata if tracing is enabled:

```python
from langsmith import trace  # only import if langchain_tracing_v2 is True

config = {
    "metadata": {
        "opportunity_id": opportunity_id,
        "opportunity_title": opportunity.role_title,
        "client": opportunity.client,
        "candidate_count": len(candidates),
    },
    "tags": ["matching-run", settings.env],
}
result = await graph.ainvoke(state, config=config)
```

Gate the metadata block on `settings.langchain_tracing_v2` so it adds zero overhead
when tracing is off.

### 3.2 Node-level tags

In each LangGraph node function, add a `langsmith_extra` kwarg pattern if the node
accepts it, or use the `@traceable` decorator from `langsmith` to add a meaningful
name and tags. Do not rename the node functions — use the `name` parameter:

```python
from langsmith import traceable

@traceable(name="skill-match-tool", tags=["tool", "deterministic"])
def skill_match_tool(...):
    ...
```

Apply `@traceable` to: `skill_match_tool`, `cert_match_tool`, `seniority_check_tool`,
`avail_check_tool`, and the semantic scorer function.

Do NOT apply `@traceable` to LangGraph node wrapper functions — LangGraph already
traces those automatically. Only apply it to the inner tool/scorer functions called
from within nodes.

Confirm Deliverable 3 is complete before proceeding.

---

## Deliverable 4 — Tests

### 4.1 Unit tests for logging module

Create `tests/unit/test_logging.py`:

- Test that `configure_logging` runs without error in both `local` and `production` modes
- Test that `get_logger` returns a bound logger with the correct name
- Test that the middleware emits the expected log fields (mock the request/response)

### 4.2 Unit tests for middleware

Create `tests/unit/test_middleware.py`:

- Test that `X-Request-ID` header is present in all responses
- Test that a new UUID is generated per request (two requests → two different IDs)
- Test that `duration_ms` is a positive number in the log output

### 4.3 BDD scenario

Create `tests/features/observability.feature`:

```gherkin
Feature: Observability
  As a developer
  I want structured logs and traces for every match run
  So that I can diagnose scoring issues without reading source code

  Scenario: Match run emits structured log per candidate
    Given a valid opportunity and a pool of candidates
    When I call POST /match/{opportunity_id}
    Then a "candidate_scored" log event is emitted for each candidate
    And each log event contains opportunity_id, candidate_id, and final_score

  Scenario: Request logging captures duration
    Given the API is running
    When I make any request to a matching endpoint
    Then the response contains an X-Request-ID header
    And a request log event is emitted with method, path, status_code, and duration_ms

  Scenario: Low-quality match logged at WARNING
    Given a candidate with very low skill overlap with an opportunity
    When the scoring pipeline runs
    Then the "candidate_scored" event for that candidate is emitted at WARNING level
```

Implement step definitions in `tests/features/steps/test_observability.py`.

### 4.4 Coverage gate

After all tests pass:

```bash
pytest --cov=src --cov-fail-under=85 tests/
```

The coverage gate must not drop below 85%. If new code in this feature causes coverage
to drop, add tests before considering the feature complete.

---

## Deliverable 5 — Documentation updates

### 5.1 Update `docs/ARCHITECTURE.md`

Add a new section **"Observability"** after the Tech Stack reference table.
It must cover:

- The two-layer strategy (LangSmith for AI-specific traces, structlog for application logs)
- How to enable LangSmith (env vars, link to https://smith.langchain.com)
- The structured log fields emitted per request and per match run
- How to run locally with coloured console output vs production JSON mode
- A note that `X-Request-ID` can be used to correlate a client request with a
  LangSmith trace (both will be tagged with the same `opportunity_id`)

### 5.2 Update `.windsurf/rules.md`

Add the following rules to the existing rules file:

```markdown
## Observability rules

- Never use `print()` or `logging.getLogger()` directly — always use `get_logger()`
  from `src/staffing_matcher/core/logging.py`
- Every new tool function must be decorated with `@traceable` from `langsmith`
- Every new LangGraph graph invocation must include the metadata config block
  (gated on `settings.langchain_tracing_v2`)
- Structured log events must use snake_case field names
- Do not log PII (consultant email addresses, client names in free-text fields)
  at INFO or above — use DEBUG if needed for local troubleshooting
```

---

## Completion checklist

```
Observability feature complete
─────────────────────────────────────────────────────────────
[ ] langsmith, structlog, python-dotenv added via uv
[ ] .env.example updated with LangSmith and ENV vars
[ ] BaseSettings updated with observability fields
[ ] core/logging.py created with configure_logging + get_logger
[ ] configure_logging called at application startup
[ ] RequestLoggingMiddleware created and registered
[ ] candidate_scored log event emitted per match result
[ ] Tool functions wrapped with try/except + error logging
[ ] @traceable applied to all tool and scorer functions
[ ] LangGraph invoke calls include metadata config block
[ ] tests/unit/test_logging.py passing
[ ] tests/unit/test_middleware.py passing
[ ] tests/features/observability.feature + steps implemented
[ ] pytest --cov passes at >= 85%
[ ] docs/ARCHITECTURE.md Observability section added
[ ] .windsurf/rules.md observability rules added
─────────────────────────────────────────────────────────────
```
