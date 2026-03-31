# Staffing Matcher — Windsurf Planning Phase Prompt

> Paste this prompt into Windsurf (Cascade) at the start of a new project workspace.
> Goal: produce the project folder structure, Windsurf configuration, and architecture doc
> before writing a single line of application code.

---

## Prompt

You are acting as a senior software architect and Python engineer helping me plan and scaffold
a new project called **Staffing Matcher** — an AI-powered consultant-to-opportunity matching
system for a consulting firm's sourcing team.

Do NOT generate application code yet. Your job in this planning phase is to:

1. Produce the **project folder structure** (as a tree, with a one-line description per directory)
2. Generate the **Windsurf configuration files** (`.windsurf/rules.md`, at least one Skill, at least one Workflow)
3. Produce the **architecture document** (`docs/ARCHITECTURE.md`) as described below

Work through each deliverable in order. Ask me to confirm before moving to the next one.

---

## Project context

### What it does

Staffing Matcher reads data from three source systems, normalises it, and uses an LLM-backed
agentic pipeline to rank available consultants against open or in-progress client opportunities.
The output is a scored, explainable candidate list per opportunity.

### Architecture overview

The system is composed of the following layers, top to bottom:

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

### Key architectural decisions (non-negotiable)

- **Language / runtime**: Python 3.12
- **API framework**: FastAPI with Pydantic v2 models throughout
- **Agent framework**: LangGraph — the matching pipeline is a typed state graph, not a free-form loop
- **LLM**: Anthropic Claude (primary); the LLM client must be behind an interface so it can be swapped
- **Data loading**: `DataSourceConnector` Protocol with `load() -> list[dict]`. MVP uses `JsonFileConnector`.
  Future implementations (REST, OAuth, paginated APIs) must be drop-in replacements with zero changes
  to downstream code.
- **Normalisation**: Pydantic models for `Opportunity`, `ConsultantProfile`, `HrRecord`. A configurable
  alias map handles synonyms (e.g. `"AWS"` ↔ `"Amazon Web Services"`, `"NLP"` ↔ `"Natural Language Processing"`).
- **Scoring formula** (weights live in a config file, never hardcoded):
  ```
  final_score = skill_match*0.40 + seniority*0.20 + cert_match*0.15 + availability*0.10 + semantic*0.15
  ```
- **Prompts**: All LLM prompt templates are stored as `.txt` or `.j2` files under `prompts/`. No prompt
  strings inside Python source files.
- **Configuration**: `config/settings.yaml` for weights, thresholds, and alias map. Loaded via Pydantic
  `BaseSettings`. No magic environment-variable-only config.
- **Dependency management**: `uv` with `pyproject.toml` — no `requirements.txt`

### Data sources (MVP)

Three JSON files are provided in `data/samples/`:
- `crm_opportunities.json` — 20 open/in-progress opportunities with required skills, certs, seniority,
  region, urgency, start date, headcount, and a free-text description
- `engage_consultant_profiles.json` — 50 consultant profiles with skills, certifications, bio, and
  project history
- `workday_hr_records.json` — 50 HR records with availability status, available date, current assignment,
  and billing tier

Key data quality issues the normaliser must handle:
- Skill aliases across sources (`"Spark"` / `"Apache Spark"`, `"AWS"` / `"Amazon Web Services"`)
- Certifications duplicated across Engage and Workday (merge as union, not separate sources)
- Five availability states: `Available`, `Available Soon`, `On Assignment`, `On Leave`, `Notice Period`
  — `Notice Period` must be excluded; `On Leave` and `On Assignment` require date logic

---

## Deliverable 1 — Project folder structure

Produce a directory tree for the entire project. Required top-level directories:

```
staffing_matcher/
├── .windsurf/          # Windsurf IDE config (rules, skills, workflows)
├── config/             # settings.yaml, alias_map.yaml
├── data/
│   └── samples/        # the three JSON files live here
├── docs/               # ARCHITECTURE.md and any ADRs
├── prompts/            # LLM prompt templates
├── src/
│   └── staffing_matcher/
│       ├── connectors/ # DataSourceConnector protocol + implementations
│       ├── normaliser/ # schema mapping, alias resolution, availability filter
│       ├── tools/      # deterministic tool functions
│       ├── agent/      # LangGraph graph definition and state models
│       ├── scorer/     # semantic LLM scorer
│       ├── api/        # FastAPI routers and request/response schemas
│       └── core/       # shared Pydantic models, settings loader, LLM client interface
├── tests/
│   ├── unit/
│   ├── integration/
│   └── features/       # BDD .feature files (Gherkin)
└── pyproject.toml
```

For each directory, add a one-line comment explaining its responsibility.
Do not create any files yet — just the tree with comments.

---

## Deliverable 2 — Windsurf configuration

### `.windsurf/rules.md`

Generate a Windsurf global rules file that enforces the following at all times:

**Architecture rules**
- `DataSourceConnector` Protocol must never be bypassed — all data loading goes through a connector
- Pydantic models are the only permitted data-transfer objects; plain `dict` is banned in function signatures
- No prompt strings inside `.py` files — all prompts must reference a file under `prompts/`
- Scoring weights and thresholds must live in `config/settings.yaml`, never hardcoded
- LangGraph state must be a typed `TypedDict` — untyped dicts in graph state are banned
- The LLM client must only be accessed through the `LLMClient` interface in `core/`

**BDD / TDD rules**
- Every new feature starts with a `.feature` file in `tests/features/` before any implementation code
- Every public function in `connectors/`, `normaliser/`, `tools/`, and `scorer/` requires a unit test
- Minimum test coverage: 85% on `src/`
- Use `pytest` with `pytest-bdd` for BDD scenarios; `pytest-cov` for coverage
- Test files must mirror the source tree: `tests/unit/test_<module>.py` for `src/.../module.py`

**Code style rules**
- Python 3.12 type hints required on all function signatures (no bare `Any` without a comment)
- Use `ruff` for linting and formatting — no other formatters
- Imports: stdlib → third-party → internal, separated by blank lines
- No `print()` in source code — use the `logging` module

**Dependency rules**
- Add dependencies with `uv add <package>` only — never edit `pyproject.toml` directly
- Dev dependencies (test, lint) go under `[dependency-groups]` dev

### `.windsurf/skills/matching_pipeline.md`

Generate a Skill that teaches Windsurf how to extend the matching pipeline. It must cover:
- How to add a new deterministic tool (file location, function signature contract, required unit test)
- How to add a new data source connector (Protocol implementation, registration pattern)
- How to add a new scoring dimension (config entry, tool function, weight key)

### `.windsurf/workflows/new_feature.md`

Generate a Workflow for adding a new feature end-to-end:
1. Write Gherkin `.feature` file
2. Implement step definitions
3. Write unit tests
4. Implement the feature
5. Run `pytest --cov=src --cov-fail-under=85`
6. Update `docs/ARCHITECTURE.md` if any interface changes

---

## Deliverable 3 — Architecture document (`docs/ARCHITECTURE.md`)

Generate a comprehensive architecture document. It must contain the following sections:

### 1. Overview
One paragraph — what the system does and who uses it.

### 2. System diagram
Embed the ASCII architecture diagram from the Project context section above verbatim,
inside a fenced code block.

### 3. Component descriptions
For each layer (Connector, Normaliser, Matching Agent, Tool Belt, Semantic Scorer, API),
describe: responsibility, inputs, outputs, key design decisions.

### 4. Data flow
Step-by-step numbered description of a single `POST /match/{opportunity_id}` request,
from HTTP receipt to JSON response.

### 5. Key interfaces
Document the following interfaces as Python Protocol / TypedDict pseudocode
(not runnable code — illustrative):
- `DataSourceConnector`
- `LLMClient`
- `GraphState` (LangGraph state)
- `MatchResult` (the final output model)

### 6. Scoring model
Document the scoring formula, the five dimensions, their weights, and how weights
are loaded from config. Include a note on the availability state machine
(`Notice Period` → excluded, `On Leave` / `On Assignment` → conditional with date logic).

### 7. Alias resolution
Explain the alias map approach, its known limitations, and how the semantic scorer
compensates for cases the alias map misses.

### 8. Known limitations and future work
Cover: headcount > 1 (team composition problem), live API connectors, UI layer,
and the semantic scorer's dependency on LLM reasoning quality.

### 9. Tech stack reference table
| Concern | Choice | Rationale |
|---------|--------|-----------|
| Runtime | Python 3.12 | ... |
| API | FastAPI + Pydantic v2 | ... |
| Agent | LangGraph | ... |
| LLM | Anthropic Claude | ... |
| Testing | pytest + pytest-bdd + pytest-cov | ... |
| Linting | ruff | ... |
| Deps | uv | ... |

Fill in the Rationale column — one sentence each.

### 10. ADR-001: Python over Java/Spring AI
Document the architectural decision to use Python instead of the team's existing Java/Spring stack.
Format: Context · Decision · Consequences (positive and negative).

---

## Confirmation checkpoint

After producing all three deliverables, output a summary checklist:

```
Planning phase complete
─────────────────────────────────────────────
[ ] Folder structure produced
[ ] .windsurf/rules.md generated
[ ] .windsurf/skills/matching_pipeline.md generated
[ ] .windsurf/workflows/new_feature.md generated
[ ] docs/ARCHITECTURE.md generated
─────────────────────────────────────────────
Next step: confirm you want to move to scaffolding phase
(pyproject.toml, core models, connector protocol, first .feature file)
```

Do not proceed to scaffolding until I explicitly confirm.
