# Staffing Matcher

AI-powered consultant-to-opportunity matching system for the sourcing team.

## Repository structure

```
staffing_matcher/
├── backend/     Python 3.12 · FastAPI · LangGraph · Anthropic Claude
├── frontend/    React 18 · TypeScript · Vite · Tailwind CSS (coming soon)
└── .windsurf/   Windsurf IDE configuration (rules, skills, workflows)
```

## Workspaces

### Backend (`backend/`)
Python 3.12 · FastAPI · LangGraph · Anthropic Claude

```bash
cd backend
uv sync
uv run uvicorn src.staffing_matcher.api.main:app --reload --port 8000
```

### Frontend (`frontend/`)
React 18 · TypeScript · Vite · Tailwind CSS

```bash
cd frontend
npm install
npm run dev   # http://localhost:5173
```

### Running both together
Start the backend first (port 8000), then the frontend dev server (port 5173).
The Vite proxy in `frontend/vite.config.ts` forwards `/api` requests to the
backend automatically — no CORS configuration changes needed.

## Development

Start the backend before the frontend. The frontend Vite dev server proxies API requests to the backend automatically.

---

## Overview

Staffing Matcher is an intelligent system that matches consultants to project opportunities by combining deterministic scoring with LLM-based semantic analysis. The system integrates data from multiple sources (CRM, Engage, Workday) and provides ranked match recommendations through a REST API.

**Status:** MVP Complete - Fully functional with 84 passing tests and 79% code coverage. The output is a scored, explainable candidate list per opportunity with per-dimension breakdowns and natural language rationales.

## Architecture

See [`backend/docs/ARCHITECTURE.md`](backend/docs/ARCHITECTURE.md) for comprehensive architecture documentation.

## Matching Process

See [`backend/docs/MATCHING_PROCESS.md`](backend/docs/MATCHING_PROCESS.md) for detailed documentation on how the matching algorithm works, including:
- Complete pipeline flow with all 5 nodes
- Detailed scoring algorithms with justifications
- Implementation details and code examples
- Configuration options and business rationale
- Real-world matching examples

## Tech Stack

### Backend

- **Runtime**: Python 3.12
- **API Framework**: FastAPI + Pydantic v2
- **Agent Framework**: LangGraph
- **LLM**: Anthropic Claude
- **Testing**: pytest + pytest-bdd + pytest-cov
- **Linting**: ruff
- **Package Management**: uv

### Frontend

Coming soon.

## Backend Structure

```
backend/
├── config/             # settings.yaml, alias_map
├── data/samples/       # Sample JSON files for MVP
├── docs/               # Architecture documentation
├── prompts/            # LLM prompt templates
├── src/staffing_matcher/
│   ├── connectors/     # DataSourceConnector protocol + implementations
│   ├── normaliser/     # Schema mapping, alias resolution
│   ├── tools/          # Deterministic scoring tools
│   ├── agent/          # LangGraph graph definition
│   ├── scorer/         # Semantic LLM scorer
│   ├── api/            # FastAPI routers
│   └── core/           # Shared models, settings, LLM client
└── tests/              # Unit, integration, and BDD tests
```

## Backend Setup

### Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) package manager
- Anthropic API key

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd staffing_matcher/backend
```

2. Install dependencies with uv:
```bash
uv sync
```

3. Set up environment variables:
```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

4. Verify installation:
```bash
uv run pytest --version
```

## Configuration

Configuration is managed through `backend/config/settings.yaml`:

- **Scoring weights**: Adjust weights for skill_match, seniority, cert_match, availability, semantic
- **Thresholds**: Set minimum thresholds for matching
- **Alias map**: Define skill/certification synonyms
- **LLM settings**: Configure model, temperature, max_tokens
- **Data sources**: Specify paths to JSON files (MVP) or API endpoints (future)

## Development Workflow

This project follows a BDD/TDD approach. See `.windsurf/workflows/new_feature.md` for the complete workflow.

### Adding a New Feature

1. **Write BDD Feature:** Create `.feature` file in `backend/tests/features/`
2. **Implement Step Definitions:** Write test steps
3. **Run Tests (Red):** Verify tests fail
4. **Implement Feature:** Write minimal code to pass
5. **Run Tests (Green):** Verify tests pass
6. **Refactor:** Clean up code while keeping tests green
7. **Update Documentation:** README, architecture docs

### Running Tests

**All commands must be run from the `backend/` directory:**

```bash
cd backend

# Run all tests with coverage
uv run pytest tests/ --cov=src/staffing_matcher --cov-report=html

# Run only unit tests
uv run pytest tests/unit/ -v

# Run only integration tests
uv run pytest tests/integration/ -v

# Run with verbose output
uv run pytest tests/ -v --tb=short
```

### View Coverage Report

```bash
open htmlcov/index.html
```

### Test Structure

- **Unit Tests:** Test individual components in isolation
  - Normaliser module
  - Tools module
  - API middleware
  - Core utilities
- **Integration Tests:** Test end-to-end pipeline
  - Complete matching workflow
  - Availability filtering
  - Skill matching logic
  - Gap reporting
  - Result limiting

**Current Status:** 84/84 tests passing, 79% coverage

### Linting and Formatting

```bash
cd backend

# Check code style
uv run ruff check .

# Auto-fix issues
uv run ruff check --fix .

# Format code
uv run ruff format .
```

### Type Checking

```bash
cd backend
uv run mypy src/
```

## Running the Application

### Start the API Server

**Run from the `backend/` directory:**

```bash
cd backend

# Development mode with auto-reload
uv run uvicorn src.staffing_matcher.api.main:app --reload --port 8000

# Production mode
uv run uvicorn src.staffing_matcher.api.main:app --host 0.0.0.0 --port 8000
```

## Sample Data

The `backend/data/samples/` directory contains three JSON files for MVP development:

- `crm_opportunities.json` - 5 sample opportunities
- `engage_consultant_profiles.json` - 10 sample consultant profiles
- `workday_hr_records.json` - 10 sample HR records

## Architectural Rules

See `.windsurf/rules.md` for comprehensive architectural constraints. Key rules:

- **Never bypass `DataSourceConnector` protocol** - all data loading goes through connectors
- **Pydantic models only** - no plain `dict` in function signatures
- **No prompts in Python files** - all prompts in `prompts/` directory
- **Config-driven weights** - no hardcoded scoring weights
- **Typed LangGraph state** - use `TypedDict` for graph state
- **LLM abstraction** - access LLM only through `LLMClient` interface

## Testing Requirements

- **Feature-first development**: Every feature starts with a `.feature` file
- **Minimum coverage**: 85% on `src/` directory
- **Test mirroring**: Test files mirror source tree structure
- **BDD scenarios**: Use pytest-bdd for behavior-driven tests

## Contributing

1. Create a feature branch
2. Follow the development workflow (see above)
3. Ensure all tests pass and coverage ≥ 85%
4. Run linting and formatting
5. Submit pull request

## License

[License information]

## Contact

[Contact information]
