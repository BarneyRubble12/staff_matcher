# Staffing Matcher — Architecture Documentation

## 1. Overview

Staffing Matcher is an AI-powered consultant-to-opportunity matching system designed for consulting firm sourcing teams. The system ingests data from three source systems (CRM for opportunities, Engage for consultant profiles, and Workday for HR/availability data), normalizes heterogeneous schemas, and uses an LLM-backed agentic pipeline built on LangGraph to rank available consultants against open or in-progress client opportunities. The output is a scored, explainable candidate list per opportunity, with per-dimension breakdowns and natural language rationales that help sourcing coordinators make informed staffing decisions.

---

## 2. System Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│  Data sources: CRM (opportunities) · Engage (profiles/skills)    │
│                Workday (availability / HR)                       │
└────────────────────┬─────────────────────┬───────────────────────┘
                     │                     │
         ┌───────────▼──────┐   ┌──────────▼──────────┐
         │  Connector layer │   │   Connector layer    │  (one per source)
         │  DataSourceConnector protocol               │
         │  MVP: JSON file loaders                     │
         │  Future: REST / OAuth API connectors        │
         └───────────┬──────┘   └──────────┬──────────┘
                     └──────────┬───────────┘
                    ┌───────────▼────────────────────────┐
                    │         Data normaliser             │
                    │  Schema mapping · alias resolution  │
                    │  Availability filter                │
                    └───────────┬────────────────────────┘
                                │
               ┌────────────────▼─────────────────────┐
               │         Matching agent (LangGraph)    │
               │  Typed state machine                  │
               │  Orchestrates tools + LLM scorer      │
               ├─────────────────────────┐             │
               │  Tool belt              │  LLM scorer  │
               │  skill_match_tool       │  Claude /    │
               │  cert_match_tool        │  OpenAI      │
               │  seniority_check_tool   │  Semantic    │
               │  avail_check_tool       │  alignment   │
               └─────────────────────────┘             │
               └────────────────┬─────────────────────┘
                                │
               ┌────────────────▼─────────────────────┐
               │         REST API (FastAPI)            │
               │  POST /match/{opportunity_id}         │
               │  POST /match/all                      │
               └────────────────┬─────────────────────┘
                                │
               ┌────────────────▼─────────────────────┐
               │  Ranked results                       │
               │  Score · per-dimension breakdown      │
               │  Natural language rationale · gaps    │
               └──────────────────────────────────────┘
```

---

## 3. Component Descriptions

### Connector Layer

**Responsibility**: Abstract data loading from heterogeneous source systems behind a uniform protocol.

**Inputs**: Configuration parameters (file paths for MVP, API endpoints/credentials for future implementations).

**Outputs**: List of dictionaries representing raw records from each source system.

**Key Design Decisions**:
- All connectors implement the `DataSourceConnector` protocol with a single `load() -> list[dict]` method
- MVP uses `JsonFileConnector` to load from static JSON files in `data/samples/`
- Future implementations (REST API, OAuth-protected endpoints, paginated APIs) must be drop-in replacements requiring zero changes to downstream code
- Connectors are responsible for error handling, retries, and pagination (if applicable)
- No business logic in connectors—they are pure data loaders

### Data Normaliser

**Responsibility**: Transform heterogeneous source data into canonical Pydantic models and resolve data quality issues.

**Inputs**: Raw dictionaries from connectors (CRM opportunities, Engage profiles, Workday HR records).

**Outputs**: Validated Pydantic models (`Opportunity`, `ConsultantProfile`, `HrRecord`).

**Key Design Decisions**:
- Schema mapping handles field name variations across sources (e.g., `"skill_set"` vs `"skills"` vs `"competencies"`)
- Alias resolution uses a configurable map (`config/alias_map.yaml`) to normalize skill synonyms (e.g., `"AWS"` ↔ `"Amazon Web Services"`, `"NLP"` ↔ `"Natural Language Processing"`)
- Availability filtering implements a state machine:
  - `Notice Period` → excluded entirely
  - `On Leave` / `On Assignment` → conditional inclusion based on `available_date` logic
  - `Available` / `Available Soon` → included
- Certification deduplication merges certs from Engage and Workday as a union
- All validation errors are logged with context (source system, record ID) for debugging

### Matching Agent (LangGraph)

**Responsibility**: Orchestrate the matching pipeline as a typed state machine, coordinating deterministic tools and the semantic LLM scorer.

**Inputs**: Normalized `Opportunity`, list of `ConsultantProfile`s, corresponding `HrRecord`s, and configuration.

**Outputs**: `GraphState` containing tool results, scores, and final ranked matches.

**Key Design Decisions**:
- Built on LangGraph with a typed `TypedDict` state (no untyped dicts)
- State machine has distinct nodes: data loading → tool execution → semantic scoring → aggregation → ranking
- Tools are pure, deterministic functions with no side effects
- Agent does not make decisions—it orchestrates a fixed pipeline
- State transitions are explicit and testable
- Error handling at each node with graceful degradation (e.g., if semantic scorer fails, fall back to deterministic scores only)

### Tool Belt

**Responsibility**: Provide deterministic, rule-based scoring functions for specific matching dimensions.

**Inputs**: `Opportunity`, `ConsultantProfile`, `HrRecord`, and configuration dict.

**Outputs**: Dictionary with `score` (float 0.0-1.0), `rationale` (string), and `details` (metadata dict).

**Key Design Decisions**:
- Each tool is a pure function with no external dependencies or side effects
- Tools are independently testable and composable
- Four core tools in MVP:
  1. `skill_match_tool`: Compares required skills against consultant skill set (with alias resolution)
  2. `cert_match_tool`: Checks for required certifications
  3. `seniority_check_tool`: Validates consultant seniority level against opportunity requirements
  4. `avail_check_tool`: Validates availability status and date alignment
- Tools return structured output for explainability (rationale explains the score)
- Configuration (thresholds, weights) passed as a parameter, never hardcoded

### Semantic Scorer

**Responsibility**: Use an LLM to evaluate semantic alignment between consultant profile and opportunity description beyond deterministic rules.

**Inputs**: `Opportunity` (with free-text description), `ConsultantProfile` (with bio and project history), prompt template.

**Outputs**: Semantic alignment score (0.0-1.0) and natural language rationale.

**Key Design Decisions**:
- Accessed through the `LLMClient` interface in `core/`, never directly imported
- Primary implementation uses Anthropic Claude; interface allows swapping to OpenAI or other providers
- Prompt templates stored in `prompts/semantic_scorer_prompt.j2`, not in Python code
- Handles cases the alias map misses (e.g., "machine learning" vs "predictive modeling")
- Includes few-shot examples in the prompt for consistency
- Implements retry logic with exponential backoff for API failures
- Caches results per (opportunity_id, consultant_id) pair to avoid redundant API calls

### REST API (FastAPI)

**Responsibility**: Expose HTTP endpoints for triggering matching requests and retrieving results.

**Inputs**: HTTP requests with opportunity IDs or "match all" requests.

**Outputs**: JSON responses with ranked match results.

**Key Design Decisions**:
- Built on FastAPI with Pydantic v2 for request/response validation
- Two primary endpoints:
  1. `POST /match/{opportunity_id}`: Match consultants to a single opportunity
  2. `POST /match/all`: Match consultants to all open opportunities
- Async request handling for scalability
- Dependency injection for connectors, normaliser, and agent
- OpenAPI documentation auto-generated from Pydantic schemas
- Error responses follow RFC 7807 Problem Details format
- CORS configured for future frontend integration

---

## 4. Data Flow

Step-by-step flow for a single `POST /match/{opportunity_id}` request:

1. **HTTP Request Receipt**: FastAPI receives POST request with `opportunity_id` in path parameter
2. **Dependency Injection**: FastAPI injects connector instances, normaliser, agent, and config via dependency injection
3. **Data Loading**: 
   - CRM connector loads opportunities, filters to requested `opportunity_id`
   - Engage connector loads all consultant profiles
   - Workday connector loads all HR records
4. **Data Normalisation**:
   - Raw opportunity dict → validated `Opportunity` Pydantic model
   - Raw profile dicts → list of `ConsultantProfile` models
   - Raw HR dicts → list of `HrRecord` models
   - Alias resolution applied to skills and certifications
   - Availability filtering excludes `Notice Period` consultants
5. **Graph State Initialization**: LangGraph agent creates initial `GraphState` with opportunity, consultants, HR records, and config
6. **Tool Execution Node**: For each consultant, agent runs:
   - `skill_match_tool` → skill match score + rationale
   - `cert_match_tool` → certification match score + rationale
   - `seniority_check_tool` → seniority alignment score + rationale
   - `avail_check_tool` → availability score + rationale
7. **Semantic Scoring Node**: For each consultant, agent calls semantic scorer via `LLMClient` interface → semantic alignment score + rationale
8. **Aggregation Node**: Agent calculates final score using weighted formula:
   ```
   final_score = (skill * 0.40) + (seniority * 0.20) + (cert * 0.15) + (avail * 0.10) + (semantic * 0.15)
   ```
9. **Ranking Node**: Agent sorts consultants by `final_score` descending
10. **Response Construction**: FastAPI constructs `MatchResponse` with ranked list of `MatchResult` objects
11. **JSON Serialization**: Pydantic serializes response to JSON
12. **HTTP Response**: FastAPI returns 200 OK with JSON body containing ranked matches

---

## 5. Key Interfaces

### DataSourceConnector

```python
from typing import Protocol

class DataSourceConnector(Protocol):
    """Protocol for data source connectors."""
    
    def load(self) -> list[dict]:
        """
        Load data from the source system.
        
        Returns:
            List of dictionaries representing raw records.
            Schema varies by source system.
        """
        ...
```

### LLMClient

```python
from typing import Protocol
from pydantic import BaseModel

class LLMClient(Protocol):
    """Protocol for LLM client implementations."""
    
    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> str:
        """
        Generate text completion from the LLM.
        
        Args:
            prompt: The input prompt
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate
        
        Returns:
            Generated text response
        """
        ...
    
    def generate_structured(
        self,
        prompt: str,
        response_model: type[BaseModel],
        temperature: float = 0.7
    ) -> BaseModel:
        """
        Generate structured output matching a Pydantic model.
        
        Args:
            prompt: The input prompt
            response_model: Pydantic model class for structured output
            temperature: Sampling temperature
        
        Returns:
            Instance of response_model with parsed LLM output
        """
        ...
```

### GraphState (LangGraph State)

```python
from typing import TypedDict
from staffing_matcher.core.models import Opportunity, ConsultantProfile, HrRecord

class GraphState(TypedDict):
    """Typed state for the LangGraph matching pipeline."""
    
    opportunity: Opportunity
    consultants: list[ConsultantProfile]
    hr_records: list[HrRecord]
    config: dict
    tool_results: dict[str, dict]  # consultant_id -> {tool_name: result}
    semantic_scores: dict[str, dict]  # consultant_id -> {score, rationale}
    final_scores: dict[str, float]  # consultant_id -> final_score
    ranked_matches: list[str]  # consultant_ids in ranked order
```

### MatchResult (Final Output Model)

```python
from pydantic import BaseModel, Field

class DimensionScore(BaseModel):
    """Score for a single matching dimension."""
    score: float = Field(ge=0.0, le=1.0)
    rationale: str
    details: dict

class MatchResult(BaseModel):
    """Result of matching a consultant to an opportunity."""
    
    consultant_id: str
    consultant_name: str
    opportunity_id: str
    final_score: float = Field(ge=0.0, le=1.0)
    
    dimension_scores: dict[str, DimensionScore]  # skill_match, cert_match, etc.
    
    overall_rationale: str  # Natural language summary
    gaps: list[str]  # Missing skills, certs, or other gaps
    
    availability_status: str
    available_date: str | None
```

---

## 6. Scoring Model

### Formula

The final match score is calculated as a weighted sum of five dimensions:

```
final_score = (skill_match * 0.40) + 
              (seniority * 0.20) + 
              (cert_match * 0.15) + 
              (availability * 0.10) + 
              (semantic * 0.15)
```

Total weights sum to 1.0. Weights are loaded from `config/settings.yaml` and can be adjusted without code changes.

### Dimensions

1. **Skill Match (40%)**: Measures overlap between required skills and consultant skill set
   - Uses alias resolution to handle synonyms (e.g., "AWS" = "Amazon Web Services")
   - Calculates Jaccard similarity: `|required ∩ consultant| / |required ∪ consultant|`
   - Rationale includes matched skills and missing skills

2. **Seniority (20%)**: Validates consultant seniority level against opportunity requirements
   - Exact match (e.g., "Senior" = "Senior") → 1.0
   - One level up (e.g., "Principal" for "Senior" role) → 0.8 (overqualified but acceptable)
   - One level down (e.g., "Mid-level" for "Senior" role) → 0.5 (underqualified)
   - Two+ levels mismatch → 0.0

3. **Certification Match (15%)**: Checks for required certifications
   - All required certs present → 1.0
   - Partial match → proportional score (e.g., 2 of 3 certs → 0.67)
   - No required certs → 0.0
   - Certifications merged from Engage and Workday as union

4. **Availability (10%)**: Validates availability status and timing
   - `Available` → 1.0
   - `Available Soon` with `available_date` within opportunity start window → 0.8
   - `On Assignment` with `available_date` before opportunity start → 0.6
   - `On Leave` with return date before opportunity start → 0.5
   - `Notice Period` → excluded entirely (not scored)

5. **Semantic Alignment (15%)**: LLM-based evaluation of overall fit
   - Considers free-text opportunity description and consultant bio/project history
   - Captures nuances the deterministic tools miss (e.g., "machine learning" vs "predictive modeling")
   - Provides natural language rationale for the score

### Availability State Machine

```
Notice Period → EXCLUDED (do not score)
On Leave → CONDITIONAL (check available_date vs opportunity.start_date)
On Assignment → CONDITIONAL (check available_date vs opportunity.start_date)
Available Soon → CONDITIONAL (check available_date vs opportunity.start_date)
Available → INCLUDED (score 1.0)
```

Date logic: If `available_date` is before `opportunity.start_date - 2 weeks`, include with reduced score. Otherwise, exclude or score 0.0.

---

## 7. Alias Resolution

### Approach

The system uses a configurable alias map stored in `config/alias_map.yaml` to normalize skill and certification names across source systems. The map is a dictionary of canonical terms to lists of aliases:

```yaml
aliases:
  "Amazon Web Services":
    - "AWS"
    - "aws"
    - "Amazon Cloud"
  "Natural Language Processing":
    - "NLP"
    - "nlp"
    - "Text Analytics"
  "Apache Spark":
    - "Spark"
    - "PySpark"
```

During normalisation, all skill and certification names are resolved to their canonical form before matching.

### Known Limitations

1. **Incomplete coverage**: The alias map cannot cover all possible synonyms (e.g., "machine learning" vs "ML" vs "predictive modeling")
2. **Manual maintenance**: Adding new aliases requires manual updates to the YAML file
3. **Context-insensitive**: Cannot distinguish between "Python" (programming language) and "Python" (snake) based on context
4. **Case sensitivity**: Requires explicit entries for case variations unless preprocessing normalizes case

### Semantic Scorer Compensation

The semantic scorer compensates for alias map gaps by:
- Evaluating free-text descriptions where context disambiguates terms
- Recognizing conceptual overlap (e.g., "data science" encompasses "machine learning", "statistics", "data visualization")
- Providing a "soft match" score for related but not identical skills
- Explaining in the rationale why a consultant is a good fit despite not having exact keyword matches

This two-tier approach (deterministic alias map + semantic LLM scorer) balances precision and recall.

---

## 8. Known Limitations and Future Work

### Headcount > 1 (Team Composition Problem)

**Current State**: The system matches individual consultants to opportunities one-at-a-time. If an opportunity requires `headcount: 3`, the system returns the top 3 ranked individuals.

**Limitation**: This ignores team composition constraints (e.g., need 1 senior + 2 mid-level, or complementary skill sets).

**Future Work**: Implement a combinatorial optimization layer that evaluates consultant *teams* against multi-headcount opportunities, considering:
- Seniority distribution requirements
- Skill coverage across the team (no redundant skills, no gaps)
- Availability alignment (all team members available at the same time)
- Cost constraints (billing tier mix)

### Live API Connectors

**Current State**: MVP uses `JsonFileConnector` to load static JSON files.

**Limitation**: No real-time data; changes in CRM/Engage/Workday require manual file updates.

**Future Work**: Implement REST API connectors with:
- OAuth 2.0 authentication
- Pagination handling for large datasets
- Incremental updates (delta sync) to avoid reloading all data
- Webhook listeners for real-time updates
- Rate limiting and retry logic

### UI Layer

**Current State**: API-only; users must interact via HTTP clients (Postman, curl, etc.).

**Limitation**: Not accessible to non-technical sourcing coordinators.

**Future Work**: Build a web-based UI with:
- Opportunity dashboard showing all open roles
- "Match Now" button triggering the matching pipeline
- Ranked candidate list with expandable rationale and dimension scores
- Filtering and sorting by dimension (e.g., "show only candidates with AWS certification")
- Feedback mechanism (thumbs up/down on matches to improve the semantic scorer)

### Semantic Scorer LLM Reasoning Quality

**Current State**: Semantic scorer depends on LLM reasoning quality, which can vary.

**Limitation**: 
- Hallucinations (LLM invents skills not in the profile)
- Inconsistent scoring across similar profiles
- Bias in language (e.g., favoring certain writing styles)

**Future Work**:
- Fine-tune a custom model on historical match data with human feedback
- Implement ensemble scoring (multiple LLM calls, take median score)
- Add a verification step that checks LLM rationale against source data
- Use structured output (JSON mode) to force consistent score formats
- A/B test different prompt templates and LLM providers

---

## 9. Tech Stack Reference Table

| Concern | Choice | Rationale |
|---------|--------|-----------|
| **Runtime** | Python 3.12 | Modern Python with performance improvements, native type hints, and strong ecosystem for AI/ML libraries. |
| **API** | FastAPI + Pydantic v2 | High-performance async framework with automatic OpenAPI docs, native Pydantic integration for type-safe request/response validation. |
| **Agent** | LangGraph | Typed state machine framework for LLM agents; provides explicit state transitions, testability, and avoids free-form loops. |
| **LLM** | Anthropic Claude | Strong reasoning capabilities, large context window (100k+ tokens), and reliable structured output support. |
| **Testing** | pytest + pytest-bdd + pytest-cov | Industry-standard test framework with BDD support (Gherkin scenarios) and coverage reporting for quality assurance. |
| **Linting** | ruff | Extremely fast linter/formatter (10-100x faster than Black/Flake8) with comprehensive rule set and auto-fix capabilities. |
| **Deps** | uv | Fast, modern Python package manager with deterministic dependency resolution and compatibility with pip/pyproject.toml. |

---

## 10. Observability

### Overview

Staffing Matcher implements a **two-layer observability strategy** to provide comprehensive visibility into both the AI-powered matching pipeline and the application infrastructure:

1. **LangSmith** for AI-specific traces (LangGraph nodes, LLM calls, tool executions)
2. **structlog** for application-level structured logging (HTTP requests, match runs, errors)

This dual approach ensures that developers can diagnose issues at both the high level (request flow, scoring outcomes) and the low level (individual LLM prompts, tool execution details).

### LangSmith — AI Tracing

**Purpose**: Trace LangGraph pipeline execution, LLM API calls, and tool invocations with rich metadata.

**Activation**: Set the following environment variables:

```bash
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_api_key_here
LANGCHAIN_PROJECT=staffing-matcher
```

Obtain your API key from [https://smith.langchain.com](https://smith.langchain.com).

**What Gets Traced**:
- Every LangGraph node execution (availability filtering, tool execution, semantic scoring, ranking)
- All LLM API calls to Claude/OpenAI with full prompt and response
- Tool function calls (`skill_match`, `cert_match`, `seniority_check`, `availability_check`) with inputs and outputs
- Semantic scorer invocations with opportunity/consultant context

**Trace Metadata**: Each graph invocation includes:
- `opportunity_id`: The opportunity being matched
- `opportunity_title`: Role title for easy identification
- `client`: Client name
- `candidate_count`: Number of consultants evaluated
- Tags: `["matching-run", "local"]` or `["matching-run", "production"]`

**Correlation**: The `opportunity_id` appears in both LangSmith traces and structured logs, enabling correlation between a client HTTP request (logged via `structlog`) and the underlying AI pipeline execution (traced in LangSmith).

### structlog — Application Logging

**Purpose**: Emit structured JSON logs (production) or colored console logs (local) for HTTP requests, match results, and errors.

**Configuration**: Automatically configured at application startup via `configure_logging(settings)` in `core/logging.py`.

**Log Renderers**:
- **Local mode** (`ENV=local`): `ConsoleRenderer` with colors and human-readable timestamps
- **Production mode** (`ENV=production`): `JSONRenderer` with ISO 8601 timestamps for log aggregation systems

**Structured Log Events**:

1. **`request_completed`** (emitted per HTTP request):
   ```json
   {
     "event": "request_completed",
     "method": "POST",
     "path": "/api/v1/match/opp-123",
     "status_code": 200,
     "duration_ms": 1234.56,
     "request_id": "550e8400-e29b-41d4-a716-446655440000",
     "timestamp": "2024-03-28T20:15:30.123456Z",
     "level": "info"
   }
   ```

2. **`candidate_scored`** (emitted per candidate per match run):
   ```json
   {
     "event": "candidate_scored",
     "opportunity_id": "opp-123",
     "candidate_id": "consultant-456",
     "final_score": 0.78,
     "skill_score": 0.85,
     "seniority_score": 1.0,
     "cert_score": 0.67,
     "availability_score": 1.0,
     "semantic_score": 0.72,
     "available_date": "2024-04-01",
     "seniority_match": true,
     "timestamp": "2024-03-28T20:15:31.456789Z",
     "level": "info"
   }
   ```
   
   **Note**: If `final_score < 0.3`, the event is logged at `WARNING` level instead of `INFO` to highlight low-quality matches.

3. **`tool_error`** (emitted when a tool function raises an exception):
   ```json
   {
     "event": "tool_error",
     "tool": "skill_match",
     "candidate_id": "consultant-789",
     "opportunity_id": "opp-123",
     "error": "KeyError: 'skills'",
     "exc_info": "Traceback (most recent call last)...",
     "timestamp": "2024-03-28T20:15:32.789012Z",
     "level": "error"
   }
   ```

### Request Correlation

Every HTTP response includes an `X-Request-ID` header (UUID4) that can be used to:
- Correlate a client request with server-side logs
- Link the HTTP request log (`request_completed`) to downstream `candidate_scored` events
- Cross-reference with LangSmith traces via the shared `opportunity_id` field

**Example correlation flow**:
1. Client sends `POST /match/opp-123`
2. Middleware generates `request_id=550e8400-...` and adds to response header
3. `request_completed` log emitted with `request_id` and `path=/api/v1/match/opp-123`
4. LangGraph invocation traced in LangSmith with metadata `opportunity_id=opp-123`
5. Multiple `candidate_scored` logs emitted with `opportunity_id=opp-123`
6. Developer can search logs by `request_id` or `opportunity_id` to see full request lifecycle

### Running Locally vs Production

**Local Development**:
```bash
ENV=local
LANGCHAIN_TRACING_V2=false  # Optional: disable LangSmith for faster iteration
```
- Logs rendered with colors in the console
- Human-readable timestamps
- LangSmith tracing optional (can be disabled to avoid API quota usage)

**Production**:
```bash
ENV=production
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=<production_key>
```
- Logs emitted as JSON (one line per event)
- ISO 8601 timestamps for log aggregation (e.g., CloudWatch, Datadog, Splunk)
- LangSmith tracing enabled for full observability

### Privacy and PII

**Important**: Structured logs must **not** include personally identifiable information (PII) at `INFO` or above log levels:
- ❌ Do not log consultant email addresses
- ❌ Do not log client names in free-text fields (use `client_id` instead)
- ✅ Use consultant/opportunity IDs (opaque identifiers)
- ✅ Log aggregate metrics (scores, counts, durations)

If PII is needed for debugging, use `DEBUG` level and ensure it is not enabled in production.

---

## 11. ADR-001: Python over Java/Spring AI

### Context

The consulting firm's existing technology stack is Java-based with Spring Boot for microservices and Spring AI for LLM integration. The team has deep Java expertise and established CI/CD pipelines for Java applications. However, the Staffing Matcher project requires rapid prototyping, heavy integration with AI/ML libraries, and flexibility to experiment with different LLM frameworks.

### Decision

We chose Python 3.12 with FastAPI, LangGraph, and Anthropic Claude instead of Java with Spring Boot and Spring AI.

### Consequences

**Positive:**
- **Faster development velocity**: Python's concise syntax and dynamic typing accelerate prototyping and iteration
- **Rich AI/ML ecosystem**: Direct access to LangChain, LangGraph, Hugging Face, and other cutting-edge AI libraries that have limited or no Java equivalents
- **LLM SDK maturity**: Anthropic, OpenAI, and other LLM providers have first-class Python SDKs with better documentation and community support than Java alternatives
- **Data science integration**: Easy integration with pandas, numpy, and other data science tools if we need advanced analytics in the future
- **Smaller runtime footprint**: Python applications have lower memory overhead than JVM-based apps for this use case

**Negative:**
- **Team reskilling required**: Java developers need to learn Python, FastAPI, and the async programming model
- **Separate deployment pipeline**: Cannot reuse existing Java CI/CD infrastructure; need to build Python-specific pipelines
- **Type safety trade-offs**: Python's dynamic typing requires discipline (enforced via type hints and mypy) compared to Java's compile-time guarantees
- **Performance ceiling**: Python is slower than Java for CPU-bound tasks, though this is not a bottleneck for I/O-bound LLM API calls
- **Operational complexity**: Adds a second language to the production stack, increasing maintenance burden

**Mitigation:**
- Use Pydantic extensively for runtime type validation (compensates for lack of compile-time checks)
- Enforce strict type hints and ruff linting to maintain code quality
- Provide Python training for the Java team
- Containerize the application (Docker) to simplify deployment and isolate from Java services
- Consider rewriting performance-critical components in Java if bottlenecks emerge (unlikely for MVP)

### Status

Accepted. The decision prioritizes speed-to-market and access to the best AI tooling over consistency with the existing tech stack.
