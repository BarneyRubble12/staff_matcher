# Staffing Matcher — Monorepo Restructure Prompt

> Use in Windsurf Cascade (Planning mode).
> Reference this file in the Cascade input:
> "Read `staffing_matcher_restructure_prompt.md` and execute the restructure
>  as described. Analyse the current project before making any changes and
>  wait for my confirmation before proceeding with each step."

---

## Objective

Restructure the current flat project layout into a monorepo with two top-level
workspaces: `backend/` (all existing Python code) and `frontend/` (to be created
later in a separate prompt). This prompt covers the restructure only — no new
code is written.

---

## Current structure (as-is)

```
staffing_matcher/              # repo root
├── .pytest_cache/
├── .ruff_cache/
├── .venv/
├── .windsurf/
├── config/
├── data/
│   └── samples/
├── docs/
├── prompts/
├── src/
│   └── staffing_matcher/
├── tests/
├── .coverage
├── .env
├── .env.example
├── .gitignore
├── DEPLOYMENT.md
├── pyproject.toml
├── README.md
├── uv.lock
└── [any .md prompt files]
```

---

## Target structure (to-be)

```
staffing_matcher/              # repo root — minimal, mostly pointers
├── backend/                   # ALL Python code and config moves here
│   ├── config/
│   ├── data/
│   │   └── samples/
│   ├── docs/
│   ├── prompts/
│   ├── src/
│   │   └── staffing_matcher/
│   ├── tests/
│   ├── .env
│   ├── .env.example
│   ├── .gitignore             # backend-specific ignores (see below)
│   ├── DEPLOYMENT.md
│   ├── pyproject.toml
│   └── uv.lock
├── .windsurf/                 # STAYS at root — do not move
├── .gitignore                 # root-level ignores (see below)
└── README.md                  # updated to document both workspaces
```

**Do NOT move:**
- `.windsurf/` — must stay at repo root so Windsurf picks it up for both workspaces
- `.gitignore` at root — keep a root-level one (contents updated below)
- `README.md` — keep at root (contents updated below)
- Any `.md` prompt files (planning, observability, frontend, restructure) — leave at root

**Do NOT touch:**
- `.venv/` — do not move it. `uv` will recreate it when `uv sync` is run from
  inside `backend/`. Moving a virtualenv breaks it reliably.
- `.pytest_cache/` and `.ruff_cache/` — leave at root or let them be recreated.
  They are ephemeral and not worth moving.

---

## Deliverable 1 — Analyse before acting

Before moving anything, read and report on the following:

1. The full current directory tree (two levels deep)
2. The contents of `pyproject.toml` — specifically:
   - `[tool.pytest.ini_options]` `testpaths` and `pythonpath` values
   - `[tool.coverage.run]` `source` value
   - Any path references under `[tool.ruff]` or `[tool.ruff.lint]`
3. The FastAPI application entry point — find the file that calls `load_dotenv()`
   and report the exact call and its location
4. Any other files in `src/` or `tests/` that use relative path references
   to config files, data files, or prompt files (e.g. `Path("config/...")`,
   `open("data/...")`, etc.)

Report your findings in a structured summary before making any changes.
Wait for confirmation before proceeding to Deliverable 2.

---

## Deliverable 2 — Move files into `backend/`

Move the following into `backend/`. Preserve the internal directory structure
exactly — do not flatten or rename anything inside:

- `config/`
- `data/`
- `docs/`
- `prompts/`
- `src/`
- `tests/`
- `pyproject.toml`
- `uv.lock`
- `.env`
- `.env.example`
- `DEPLOYMENT.md`

Create `backend/` if it does not already exist.
Do not move `.venv/`, `.pytest_cache/`, `.ruff_cache/`, `.windsurf/`,
`.gitignore`, `README.md`, or any `.md` prompt files.

After moving, verify the directory tree matches the target structure above
before proceeding.

Wait for confirmation before proceeding to Deliverable 3.

---

## Deliverable 3 — Fix internal path references

This is the most critical step. Based on your analysis from Deliverable 1,
fix every path reference that breaks due to the move. Apply the following
rules — but use your own analysis to identify anything not listed here.

### 3.1 `backend/pyproject.toml`

All path values in `pyproject.toml` are relative to the file's own location.
Since the file moves from the repo root into `backend/`, paths that were
correct before are still correct after — `src/` still means `backend/src/`,
`tests/` still means `backend/tests/`. Verify this is the case and confirm
no changes are needed, OR fix anything that was using an absolute path or
a path that assumed repo-root context.

Specifically check and fix if needed:
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]          # should be relative to backend/ — verify
pythonpath = ["src"]           # should be relative to backend/ — verify

[tool.coverage.run]
source = ["src/staffing_matcher"]  # verify

[tool.ruff]
# any path references — verify
```

### 3.2 `load_dotenv()` in the FastAPI entry point

`load_dotenv()` with no arguments resolves relative to the **current working
directory at runtime**, not to the source file. As long as developers run
`uvicorn` from inside `backend/`, this works with no change. However, to make
the application robust regardless of where it is invoked from, update the call
to use an explicit path anchored to the source file:

```python
# Replace bare load_dotenv() with:
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")
# Adjust the number of .parent calls based on the actual file location within src/
```

Determine the correct number of `.parent` calls by looking at where the entry
point file sits relative to `backend/.env`. Report what you find and apply
the correct fix.

### 3.3 Any hardcoded relative paths to `config/`, `data/`, or `prompts/`

Search the entire `src/` tree for any of the following patterns:
- `open("config/...` or `Path("config/...`
- `open("data/...` or `Path("data/...`
- `open("prompts/...` or `Path("prompts/...`
- Any `os.path.join` calls referencing these directories by name

For each occurrence found, apply the same anchored-path pattern:
```python
BASE_DIR = Path(__file__).resolve().parent
# then navigate up to backend/ and back down to the target file
# e.g. BASE_DIR.parents[N] / "config" / "settings.yaml"
```

Determine the correct `N` for each file based on its location in the source tree.
Report every occurrence found and every fix applied.

### 3.4 LangSmith / structlog configuration

If `configure_logging()` or LangSmith initialisation happens at import time
(e.g. at module level outside a function), and if those calls depend on
settings being loaded from `.env`, verify they still work after the
`load_dotenv()` path fix. No change should be needed if 3.2 is fixed first,
but confirm.

Wait for confirmation before proceeding to Deliverable 4.

---

## Deliverable 4 — `.gitignore` files

### 4.1 Root `.gitignore`

Update the root `.gitignore` to cover repo-root concerns and ignore the
backend virtualenv and caches regardless of where they appear:

```gitignore
# Python — backend
backend/.venv/
backend/.pytest_cache/
backend/.ruff_cache/
backend/.coverage
backend/__pycache__/
backend/**/__pycache__/

# Frontend (for when it is added)
frontend/node_modules/
frontend/dist/
frontend/.env.development.local
frontend/.env.production.local

# Prompt files (working documents, not production code)
# Leave these unignored so they are version-controlled

# OS
.DS_Store
Thumbs.db
```

### 4.2 `backend/.gitignore`

Create `backend/.gitignore` to cover backend-specific ignores relative to
the `backend/` directory:

```gitignore
.venv/
.pytest_cache/
.ruff_cache/
.coverage
__pycache__/
**/__pycache__/
*.pyc
*.pyo
.env
# .env.example is intentionally NOT ignored — it is documentation
```

Wait for confirmation before proceeding to Deliverable 5.

---

## Deliverable 5 — Update root `README.md`

Replace or update the root `README.md` to document the monorepo structure.
Preserve any existing content that is still accurate; add or update the
following sections:

```markdown
# Staffing Matcher

AI-powered consultant-to-opportunity matching system for the sourcing team.

## Repository structure

staffing_matcher/
├── backend/     Python 3.12 · FastAPI · LangGraph · Anthropic Claude
├── frontend/    React 18 · TypeScript · Vite · Tailwind CSS (coming soon)
└── .windsurf/   Windsurf IDE configuration (rules, skills, workflows)

## Workspaces

### Backend

cd backend
uv sync
uv run uvicorn src.staffing_matcher.api.main:app --reload --port 8000

### Frontend

Coming soon. Will run on port 5173.

## Development

Start the backend before the frontend. The frontend Vite dev server proxies
API requests to the backend automatically.
```

---

## Deliverable 6 — Smoke test

After all moves and fixes are applied, run the following from inside `backend/`
to confirm nothing is broken:

```bash
cd backend
uv sync
uv run pytest tests/ -x -q
```

Report the outcome:
- If tests pass: restructure is complete
- If tests fail: report the exact error, identify whether it is a path issue
  introduced by this restructure or a pre-existing failure, and fix it before
  marking this deliverable complete

---

## Completion checklist

```
Monorepo restructure complete
──────────────────────────────────────────────────────────────────
[ ] Deliverable 1: current structure analysed and reported
[ ] Deliverable 2: files moved into backend/ — tree matches target
[ ] Deliverable 3: pyproject.toml paths verified
[ ] Deliverable 3: load_dotenv() anchored to __file__
[ ] Deliverable 3: all hardcoded config/data/prompts paths fixed
[ ] Deliverable 3: LangSmith/structlog init confirmed working
[ ] Deliverable 4: root .gitignore updated
[ ] Deliverable 4: backend/.gitignore created
[ ] Deliverable 5: root README.md updated
[ ] Deliverable 6: uv sync passes
[ ] Deliverable 6: pytest passes (or pre-existing failures documented)
──────────────────────────────────────────────────────────────────
Next step: run staffing_matcher_frontend_prompt.md
```
