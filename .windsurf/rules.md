# Staffing Matcher — Windsurf Global Rules

These rules enforce architectural decisions, coding standards, and development practices for the Staffing Matcher project. Windsurf must follow these rules at all times when working in this codebase.

---

## Architecture Rules

### Data Source Abstraction
- **NEVER bypass the `DataSourceConnector` Protocol** — all data loading must go through a connector implementation
- New data sources must implement the `DataSourceConnector` protocol with `load() -> list[dict]`
- Connectors must be drop-in replaceable with zero changes to downstream code
- The MVP uses `JsonFileConnector`; future REST/OAuth connectors must follow the same interface

### Data Transfer Objects
- **Pydantic models are the ONLY permitted data-transfer objects**
- Plain `dict` is BANNED in function signatures (except in connector `load()` return type)
- All domain models (`Opportunity`, `ConsultantProfile`, `HrRecord`, `MatchResult`) must be Pydantic v2 models
- Use `TypedDict` only for LangGraph state definitions

### Prompt Management
- **NO prompt strings inside `.py` files** — all prompts must be stored in external files under `prompts/`
- Prompt templates must use `.txt` or `.j2` (Jinja2) file extensions
- Load prompts at runtime using file I/O or template loaders
- Prompt file names should be descriptive (e.g., `semantic_scorer_prompt.j2`, `skill_match_rationale.txt`)

### Configuration Management
- **Scoring weights and thresholds MUST live in `config/settings.yaml`** — never hardcode them
- The alias map for skill synonyms must be in `config/alias_map.yaml` or embedded in `settings.yaml`
- Load configuration via Pydantic `BaseSettings` with YAML support
- No magic environment-variable-only config — settings files are the source of truth

### LangGraph State Management
- **LangGraph state MUST be a typed `TypedDict`** — untyped dicts in graph state are banned
- State fields must have explicit type annotations
- State updates must preserve type safety
- Document state transitions in docstrings

### LLM Client Abstraction
- **The LLM client must ONLY be accessed through the `LLMClient` interface** in `core/`
- Direct imports of `anthropic`, `openai`, or other LLM SDKs are banned outside `core/llm_client.py`
- The interface must support swapping LLM providers without changing agent code
- Primary implementation uses Anthropic Claude; interface must be provider-agnostic

---

## BDD / TDD Rules

### Feature-First Development
- **Every new feature starts with a `.feature` file** in `tests/features/` before any implementation code
- Write Gherkin scenarios using Given/When/Then format
- Feature files must describe user-facing behavior, not implementation details
- Implement step definitions in `tests/features/step_defs/`

### Test Coverage Requirements
- **Every public function** in `connectors/`, `normaliser/`, `tools/`, and `scorer/` requires a unit test
- **Minimum test coverage: 85%** on `src/` directory
- Run `pytest --cov=src --cov-fail-under=85` before committing
- Coverage exceptions must be documented with `# pragma: no cover` and a comment explaining why

### Test Framework
- Use `pytest` as the test runner
- Use `pytest-bdd` for BDD scenarios (Gherkin feature files)
- Use `pytest-cov` for coverage reporting
- Use `pytest-mock` for mocking external dependencies

### Test Organization
- **Test files must mirror the source tree**: `tests/unit/test_<module>.py` for `src/staffing_matcher/<module>.py`
- Example: `src/staffing_matcher/connectors/json_file.py` → `tests/unit/connectors/test_json_file.py`
- Integration tests go in `tests/integration/` and test cross-component workflows
- Feature tests go in `tests/features/` as `.feature` files

---

## Code Style Rules

### Type Hints
- **Python 3.12 type hints required on all function signatures**
- No bare `Any` without a comment explaining why it's necessary
- Use `from __future__ import annotations` for forward references
- Prefer `list[T]`, `dict[K, V]` over `List[T]`, `Dict[K, V]` (PEP 585)
- Use `typing.Protocol` for structural subtyping

### Linting and Formatting
- **Use `ruff` for linting and formatting** — no other formatters (no `black`, no `flake8`)
- Run `ruff check .` before committing
- Run `ruff format .` to auto-format code
- Ruff configuration lives in `pyproject.toml`

### Import Organization
- Organize imports in three groups separated by blank lines:
  1. Standard library imports
  2. Third-party imports
  3. Internal/local imports
- Within each group, sort alphabetically
- Use absolute imports for internal modules (e.g., `from staffing_matcher.core.models import Opportunity`)

### Logging
- **NO `print()` statements in source code** — use the `logging` module
- Configure logging in `core/logging_config.py`
- Use appropriate log levels: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`
- Include context in log messages (e.g., opportunity ID, consultant ID)

---

## Observability Rules

### Structured Logging
- **Never use `print()` or `logging.getLogger()` directly** — always use `get_logger()` from `src/staffing_matcher/core/logging.py`
- All log events must use structured key-value pairs (e.g., `log.info("event_name", key1=value1, key2=value2)`)
- Structured log field names must use `snake_case` convention
- Do not log PII (consultant email addresses, client names in free-text fields) at `INFO` or above — use `DEBUG` if needed for local troubleshooting

### LangSmith Tracing
- **Every new tool function must be decorated with `@traceable`** from `langsmith`
- Tool decorators must include descriptive `name` and `tags` parameters:
  - Example: `@traceable(name="skill-match-tool", tags=["tool", "deterministic"])`
- **Every new LangGraph graph invocation must include the metadata config block** (gated on `settings.langchain_tracing_v2`)
- Metadata must include: `opportunity_id`, `opportunity_title`, `client`, `candidate_count`
- Tags must include: `["matching-run", env]` where `env` is `"local"` or `"production"`

### Error Logging
- All tool functions must wrap their logic in `try/except` blocks
- Exceptions must be logged with structured context before re-raising:
  ```python
  log.error("tool_error", tool="tool_name", candidate_id=..., opportunity_id=..., error=str(e), exc_info=True)
  raise
  ```
- Never swallow exceptions silently

### Request Correlation
- All HTTP responses automatically include `X-Request-ID` header via middleware
- Use `opportunity_id` to correlate logs with LangSmith traces
- Include `request_id` in structured logs when available from request context

---

## Dependency Rules

### Package Management
- **Add dependencies with `uv add <package>` ONLY** — never edit `pyproject.toml` directly
- Development dependencies (test, lint, type-checking) go under `[dependency-groups]` dev
- Use `uv add --dev <package>` for dev dependencies
- Pin major versions for stability (e.g., `fastapi>=0.109.0,<1.0.0`)

### Dependency Constraints
- Python 3.12+ required
- FastAPI with Pydantic v2
- LangGraph for agent orchestration
- Anthropic SDK for Claude integration
- pytest + pytest-bdd + pytest-cov for testing
- ruff for linting/formatting

---

## File Naming Conventions

- Python modules: `snake_case.py`
- Test files: `test_<module_name>.py`
- Feature files: `<feature_name>.feature`
- Prompt files: `<purpose>_prompt.txt` or `<purpose>_prompt.j2`
- Config files: `settings.yaml`, `alias_map.yaml`

---

## Documentation Requirements

- Every module must have a module-level docstring
- Every public class and function must have a docstring
- Use Google-style docstrings
- Update `docs/ARCHITECTURE.md` when interfaces change
- Document architectural decisions in `docs/ADR-NNN-<title>.md` format

---

## Git Commit Practices

- Write clear, imperative commit messages (e.g., "Add skill matching tool", not "Added skill matching tool")
- Reference issue numbers when applicable
- Keep commits focused and atomic
- Run tests before committing

---

## Prohibited Patterns

❌ **NEVER DO THESE:**
- Bypass `DataSourceConnector` protocol
- Use plain `dict` in function signatures (except connector internals)
- Hardcode prompts in Python files
- Hardcode scoring weights or thresholds
- Use untyped dicts for LangGraph state
- Import LLM SDKs outside `core/llm_client.py`
- Skip writing tests for new features
- Use `print()` for logging
- Edit `pyproject.toml` manually
- Use formatters other than `ruff`

---

## Enforcement

Windsurf must:
1. Refuse to generate code that violates these rules
2. Suggest corrections when violations are detected
3. Explain the rationale when blocking a change
4. Offer compliant alternatives

These rules are non-negotiable and apply to all code changes in this project.

## Frontend rules

- All frontend code lives exclusively under `frontend/` — never place
  React/TypeScript files inside `backend/`
- Use `npm` for frontend dependencies — never `uv` or `pip` inside `frontend/`
- No direct `fetch()` calls in components — all HTTP calls go through
  `frontend/src/api/client.ts`
- No hardcoded backend URLs in component files — always use
  `import.meta.env.VITE_API_BASE_URL` via the API client
- TypeScript strict mode is enabled — no `any` types without an inline comment
  explaining why
- All async data fetching uses TanStack Query — never `useEffect` + `useState`
  for data fetching
- shadcn/ui components go in `frontend/src/components/ui/` — do not mix them
  with feature components in `opportunities/` or `candidates/`
- Use CSS variables (`var(--accent)`) not hardcoded hex values in component
  styles — the design token is the source of truth
