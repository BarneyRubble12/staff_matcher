# Staffing Matcher Backend

AI-powered consultant-to-opportunity matching system using LangGraph and Claude.

## Quick Start

```bash
# Install dependencies
uv sync

# Run tests
uv run pytest tests/ -v

# Start API server
uv run uvicorn src.staffing_matcher.api.main:app --reload --port 8000
```

## Documentation

See the [main repository README](../README.md) for complete documentation, architecture details, and development workflow.

## Project Structure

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

## Requirements

- Python 3.12+
- uv package manager
- Anthropic API key

## Configuration

Set your API key:
```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

Configuration is managed through `config/settings.yaml`.
