# Staffing Matcher — Frontend Feature Prompt

> Use in Windsurf Cascade (Planning mode).
> **Run this prompt only after `staffing_matcher_restructure_prompt.md` is complete
> and the backend smoke test passes.**
>
> Reference this file in the Cascade input:
> "Read `staffing_matcher_frontend_prompt.md` and build the frontend as described.
>  Start with Deliverable 0 and wait for my confirmation before proceeding."

---

## Project structure context

The repository is a monorepo. The restructure has already been completed —
`backend/` contains all Python code. This prompt adds `frontend/` alongside it.

**Before writing any code**, read the current directory tree from the repo root
and confirm the following structure exists. If it does not match, stop and report
the discrepancy rather than proceeding.

Expected root structure:
```
staffing_matcher/
├── backend/                   # exists — do not touch
│   ├── config/
│   ├── data/samples/
│   ├── docs/
│   ├── prompts/
│   ├── src/staffing_matcher/
│   ├── tests/
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/                  # does not exist yet — create in this prompt
├── .windsurf/                 # exists at root — do not move
├── .gitignore
└── README.md
```

Do NOT modify anything inside `backend/`. All work is confined to `frontend/`
and small additions to `.windsurf/rules.md` and `README.md` at the root.

---

## Tech stack (non-negotiable)

| Concern | Choice | Rationale |
|---|---|---|
| Framework | React 18 + TypeScript | Type safety, component model, ecosystem |
| Build tool | Vite | Fast dev server, clean config |
| Styling | Tailwind CSS v3 | Utility-first, consistent spacing system |
| UI components | shadcn/ui | Unstyled, accessible, composable |
| Data fetching | TanStack Query v5 | Caching, loading states, refetch |
| Routing | React Router v6 | Two views: opportunities list + match results |
| Icons | Lucide React | Consistent, minimal icon set |
| State | React built-ins only (useState, useContext) | No Redux — scope doesn't warrant it |
| HTTP client | native fetch wrapped in a typed API layer | No axios dependency |
| Dependency mgmt | npm | Frontend only — backend continues to use uv |

---

## Design language

**Style direction: refined monochrome with a single accent.**

Think Linear or Notion — but colder and more data-focused. Internal tool, not
a SaaS marketing page.

- **Colour palette (all as CSS variables in `frontend/src/index.css`):**
  - `--background: #FAFAFA` — off-white page background
  - `--surface: #FFFFFF` — cards, table rows
  - `--border: #E5E5E5`
  - `--text-primary: #111111`
  - `--text-secondary: #6B6B6B`
  - `--accent: #2563EB` — interactive elements, active states, score bars only
  - `--danger: #DC2626`
  - `--warning: #D97706`
  - `--success: #16A34A`

- **Typography:**
  - Body / table: `DM Sans` 400, 14px, line-height 1.5
  - Headings: `DM Sans` 600, letter-spacing `-0.02em`
  - Monospace (IDs): `DM Mono` 400
  - Both from Google Fonts via `@import`

- **Shape:**
  - Cards: `border-radius: 8px`, `border: 1px solid var(--border)`
  - Table rows: `border-bottom` only, no radius
  - Pills / badges: `border-radius: 9999px`
  - Buttons: `border-radius: 6px`
  - Shadows: `0 1px 3px rgba(0,0,0,0.06)` — one level only

- **Motion:**
  - Sort: instant — data tools feel snappy
  - Candidate panel slide-in: `transform 200ms ease-out`
  - Row hover: bg `#F5F5F5`, 100ms transition
  - Skeleton loaders (`animate-pulse`) on all async states — never blank white

- **Never:** gradients, decorative illustrations, emoji in UI copy

---

## Frontend directory structure

```
frontend/
├── public/
├── src/
│   ├── api/
│   │   └── client.ts              # typed fetch wrapper + base URL config
│   ├── components/
│   │   ├── layout/
│   │   │   ├── AppShell.tsx       # sticky top nav
│   │   │   └── PageHeader.tsx
│   │   ├── opportunities/
│   │   │   ├── OpportunityTable.tsx
│   │   │   ├── OpportunityRow.tsx
│   │   │   ├── StatusBadge.tsx
│   │   │   ├── UrgencyBadge.tsx
│   │   │   └── SortableHeader.tsx
│   │   ├── candidates/
│   │   │   ├── CandidatePanel.tsx
│   │   │   ├── CandidateCard.tsx
│   │   │   ├── ScoreBar.tsx
│   │   │   └── ScoreDimensions.tsx
│   │   └── ui/                    # shadcn/ui primitives only
│   ├── hooks/
│   │   ├── useOpportunities.ts
│   │   └── useCandidateMatch.ts
│   ├── types/
│   │   └── index.ts
│   ├── utils/
│   │   └── sorting.ts
│   ├── App.tsx
│   ├── main.tsx
│   └── index.css
├── index.html
├── vite.config.ts
├── tailwind.config.ts
├── tsconfig.json
├── .env.development               # VITE_API_BASE_URL=http://localhost:8000
├── .env.development.local         # gitignored — local overrides
└── package.json
```

---

## Deliverable 0 — Monorepo housekeeping

Before scaffolding anything, make two small additions to existing files.

### 0.1 Append to `.windsurf/rules.md`

Add the following section at the **end** of the existing file.
Do NOT remove or modify any existing content.

```markdown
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
```

### 0.2 Update root `README.md`

Add or update a **Workspaces** section. Preserve any existing content.

```markdown
## Workspaces

### Backend (`backend/`)
Python 3.12 · FastAPI · LangGraph · Anthropic Claude

cd backend
uv sync
uv run uvicorn src.staffing_matcher.api.main:app --reload --port 8000

### Frontend (`frontend/`)
React 18 · TypeScript · Vite · Tailwind CSS

cd frontend
npm install
npm run dev   # http://localhost:5173

### Running both together
Start the backend first (port 8000), then the frontend dev server (port 5173).
The Vite proxy in `frontend/vite.config.ts` forwards `/api` requests to the
backend automatically — no CORS configuration changes needed.
```

Confirm Deliverable 0 before proceeding.

---

## Deliverable 1 — Project scaffolding

### 1.1 Initialise Vite project

Run from the **repo root** (not from inside `backend/`):

```bash
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
npm install @tanstack/react-query react-router-dom lucide-react
npm install @radix-ui/react-dialog @radix-ui/react-tooltip
npx shadcn@latest init
```

shadcn init: Style → Default · Base colour → Neutral · CSS variables → Yes

### 1.2 CSS and Tailwind

Configure `tailwind.config.ts` content to `["./src/**/*.{ts,tsx}"]`.

`frontend/src/index.css`:

```css
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600&display=swap');

:root {
  --background: #FAFAFA;
  --surface:    #FFFFFF;
  --border:     #E5E5E5;
  --text-primary:   #111111;
  --text-secondary: #6B6B6B;
  --accent:  #2563EB;
  --danger:  #DC2626;
  --warning: #D97706;
  --success: #16A34A;
}

body {
  font-family: 'DM Sans', sans-serif;
  background-color: var(--background);
  color: var(--text-primary);
  font-size: 14px;
  -webkit-font-smoothing: antialiased;
}
```

### 1.3 Environment files

`frontend/.env.development`:
```
VITE_API_BASE_URL=http://localhost:8000
```

Add to `frontend/.gitignore`:
```
node_modules/
dist/
.env.development.local
.env.production.local
```

### 1.4 API client (`frontend/src/api/client.ts`)

```typescript
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

async function apiFetch<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`)
  if (!res.ok) {
    const message = await res.text().catch(() => res.statusText)
    throw Object.assign(new Error(message), { status: res.status })
  }
  return res.json() as Promise<T>
}

export const getOpportunities = (): Promise<Opportunity[]> =>
  apiFetch('/opportunities')

export const getMatchResults = (id: string): Promise<MatchResult[]> =>
  apiFetch(`/match/${id}`)
```

Adjust the endpoint paths to match the actual FastAPI routes — read
`backend/src/staffing_matcher/api/` to confirm the correct paths before
hardcoding them.

### 1.5 TypeScript types (`frontend/src/types/index.ts`)

```typescript
export interface Opportunity {
  opportunity_id: string
  client: string
  role_title: string
  seniority_required: string
  practice_area: string
  region: string
  status: 'Open' | 'In Progress' | 'On Hold' | 'Submitted'
  urgency: 'Immediate' | 'Within 2 Weeks' | 'Within 30 Days' | 'Flexible'
  required_skills: string[]
  nice_to_have_skills: string[]
  required_certifications: string[]
  engagement_start: string   // ISO date
  duration_months: number
  headcount: number
  remote_eligible: boolean
  travel_required: string
}

export interface MatchResult {
  candidate_id: string
  full_name: string
  email: string
  seniority: string
  practice_area: string
  region: string
  availability_status: string
  available_date: string | null
  final_score: number            // 0.0–1.0
  skill_score: number
  seniority_score: number
  cert_score: number
  availability_score: number
  semantic_score: number
  rationale: string
  matched_skills: string[]
  missing_skills: string[]
  matched_certifications: string[]
  missing_certifications: string[]
}

export type SortDirection = 'asc' | 'desc'
export type SortField = keyof Opportunity
```

**Important:** After generating these types, read the actual FastAPI response
models in `backend/src/staffing_matcher/api/` and reconcile any field name or
type differences. The backend is the source of truth — update the frontend
types to match exactly.

Confirm Deliverable 1 before proceeding.

---

## Deliverable 2 — Opportunities table view

URL: `/`

### Layout

```
┌──────────────────────────────────────────────────────┐
│  AppShell — sticky nav, 56px                         │
│  "StaffingMatcher" wordmark left · current date right│
├──────────────────────────────────────────────────────┤
│  PageHeader                                          │
│  "Opportunities" h1                                  │
│  "N open · M in progress"  text-secondary            │
├──────────────────────────────────────────────────────┤
│  OpportunityTable — full width                       │
└──────────────────────────────────────────────────────┘
```

### OpportunityTable

Full-width HTML `<table>` with `table-layout: fixed`. Not a div grid.

**Columns:**

| Column | Width | Content |
|---|---|---|
| Status | 110px | `StatusBadge` |
| Urgency | 130px | `UrgencyBadge` |
| Client | 160px | text |
| Role | 200px | text, `font-weight: 500` |
| Seniority | 110px | text |
| Practice Area | 160px | text |
| Region | 140px | text |
| Start Date | 110px | `MMM D, YYYY` |
| Headcount | 80px | centred |
| Remote | 80px | Lucide `Check` or `—` |

**SortableHeader behaviour (3-click cycle):**
- Click 1: sort ascending — show `ChevronUp`
- Click 2: sort descending — show `ChevronDown`
- Click 3 same column: reset to default sort — show `ChevronsUpDown`
- Inactive columns: show `ChevronsUpDown` at 30% opacity, full opacity on hover

All sort logic in `frontend/src/utils/sorting.ts`. Zero sort logic inline in components.

**Default sort order (on load and after reset):**

```typescript
// Status priority
const STATUS_ORDER = { Open: 0, 'In Progress': 1, Submitted: 2, 'On Hold': 3 }

// Urgency priority
const URGENCY_ORDER = {
  Immediate: 0, 'Within 2 Weeks': 1, 'Within 30 Days': 2, Flexible: 3
}

// Then engagement_start ascending
```

**Row states:**
- Default: bg `var(--surface)`
- Hover: bg `#F5F5F5`, cursor pointer, 100ms transition
- Selected: bg `#EFF6FF`, `border-left: 2px solid var(--accent)`
- Entire `<tr>` is clickable — no nested button

**StatusBadge pills:**

| Status | bg | text |
|---|---|---|
| Open | `#DCFCE7` | `#16A34A` |
| In Progress | `#DBEAFE` | `#2563EB` |
| Submitted | `#FEF9C3` | `#CA8A04` |
| On Hold | `#F3F4F6` | `#6B7280` |

**UrgencyBadge pills:**

| Urgency | bg | text |
|---|---|---|
| Immediate | `#FEE2E2` | `#DC2626` |
| Within 2 Weeks | `#FFEDD5` | `#EA580C` |
| Within 30 Days | `#FEF9C3` | `#CA8A04` |
| Flexible | `#F3F4F6` | `#6B7280` |

**Loading:** 8-row skeleton table, `animate-pulse` on each cell. No spinner.
**Empty:** Centred `FileSearch` icon + "No opportunities found" in text-secondary.
**Error:** Inline banner with message + "Retry" button calling `refetch()`.

### useOpportunities hook

`frontend/src/hooks/useOpportunities.ts`:
- `useQuery({ queryKey: ['opportunities'], queryFn: getOpportunities, staleTime: 60_000 })`
- Returns `{ opportunities, isLoading, isError, error, refetch }`

Confirm Deliverable 2 before proceeding.

---

## Deliverable 3 — Candidate match panel

Opens when a row is clicked. Not a modal — sits alongside the table.

### Panel layout and behaviour

```
┌─────────────────────────────┐
│  ← Back                     │  ArrowLeft + text button
│                             │
│  [Role Title]               │  h2, font-weight 600
│  [Client] · [Region]        │  text-secondary 13px
│  [Needs N — if headcount>1] │  neutral grey pill
│                             │
│  ─────────────────────────  │
│  N candidates matched       │  text-secondary, 12px uppercase
│                             │
│  CandidateCard              │
│  CandidateCard              │
│  ...                        │
└─────────────────────────────┘
```

- `width: 480px`, fixed right, full viewport height, `overflow-y: auto`
- Table area: `width: calc(100% - 480px)` while panel open
- bg `var(--surface)`, `border-left: 1px solid var(--border)`
- Entry: `transform 200ms ease-out` from `translateX(100%)`
- Exit: `transform 200ms ease-in` to `translateX(100%)`

### CandidateCard

Cards sorted by `final_score` descending (highest first).

```
┌────────────────────────────────────────────────┐
│  [Name]  [Seniority pill]        [Score: 87%]  │
│  [Practice Area] · [Region]                    │
│                                                │
│  ███████████████░░░░░  ScoreBar (6px)          │
│                                                │
│  Matched  [pill] [pill] [pill]                 │
│  Missing  [pill] [pill]                        │
│                                                │
│  Available  [status · date]                    │
│                                                │
│  ▼ View rationale                              │
└────────────────────────────────────────────────┘
```

**ScoreBar:** `height: 6px`, track `#E5E5E5`, fill `var(--accent)`,
`border-radius: 9999px`, `width: {final_score * 100}%`. No animation.

**Score colour:**
- ≥ 70% → `var(--success)`
- 40–69% → `var(--warning)`
- < 40% → `var(--danger)`

**ScoreDimensions** — inside rationale toggle, collapsed by default:

```
Skills        ████████░░  80%
Seniority     ██████████  100%
Certs         ████░░░░░░  40%   ← "N/A" if opportunity has no required_certifications
Availability  ██████████  100%
Semantic      ███████░░░  70%
```

Row anatomy: label `width: 90px` · bar `height: 4px` flex-grow · pct `width: 36px` right-align.
Bar track `#E5E5E5`, fill `var(--accent)`.

**Availability display:**
- `Available` → `var(--success)` · date as `MMM D, YYYY`
- `Available Soon` → `var(--warning)` · date
- `On Assignment` → `var(--warning)` · "On assignment until [date]"
- `On Leave` → `var(--warning)` · "On leave until [date]"

**Skill pills:**
- Matched: bg `#DCFCE7` text `#16A34A`
- Missing: bg `#FEE2E2` text `#DC2626`
- Show max 6 per category; overflow becomes `+ N more` inline text button

**Rationale toggle:**
- Closed: `ChevronDown` + "View rationale"
- Open: `ChevronUp` + "Hide rationale"
- Text: 13px italic `var(--text-secondary)`,
  `border-left: 2px solid var(--border)`, `padding-left: 12px`
- ScoreDimensions renders below rationale text, inside same toggle

**Loading:** 3 skeleton `CandidateCard` placeholders with `animate-pulse`.
Panel header (title, client) renders immediately from row data — do not wait
for the fetch to display the header.

**Empty:** `UserX` icon + "No suitable candidates found" centred.

### useCandidateMatch hook

`frontend/src/hooks/useCandidateMatch.ts`:
- `useQuery({ queryKey: ['candidates', opportunityId], queryFn: ..., enabled: !!opportunityId, staleTime: 120_000 })`
- Returns `{ candidates, isLoading, isError, refetch }`

Confirm Deliverable 3 before proceeding.

---

## Deliverable 4 — App shell and routing

### AppShell (`frontend/src/components/layout/AppShell.tsx`)

`height: 56px` · sticky top · `border-bottom: 1px solid var(--border)` ·
bg `var(--surface)` · `z-index: 50`

Left: wordmark — "Staffing" `font-weight: 400` + "Matcher" `font-weight: 600`, no space between words in display.
Right: current date as `Tuesday, March 31, 2026` · text-secondary · 13px.

### Routes (`frontend/src/App.tsx`)

```
/                        table · panel closed
/opportunities/:id       table · panel open for :id
```

- Row click → push `/opportunities/:id` to history (bookmarkable)
- Panel close (← Back or Escape) → navigate to `/`
- Direct load of `/opportunities/:id` → table loads, panel opens immediately

### TanStack Query setup (`frontend/src/main.tsx`)

```typescript
const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false },
  },
})
```

Wrap `<App />` in `<QueryClientProvider client={queryClient}>` and
`<BrowserRouter>`.

Confirm Deliverable 4 before proceeding.

---

## Deliverable 5 — Polish and edge cases

### 5.1 Keyboard navigation

- `Escape` → close panel, navigate to `/`
- `ArrowUp` / `ArrowDown` → move focus between rows (when table is focused)
- `Enter` → open panel for focused row
- Newly focused row scrolls into view with `scrollIntoView({ block: 'nearest' })`

### 5.2 Boundary states

- `headcount > 1` → "Needs N" neutral grey pill (`bg: #F3F4F6`, `text: #6B7280`)
  in panel header next to role title
- `required_certifications.length === 0` on the opportunity → cert row in
  ScoreDimensions shows "N/A" label instead of a bar

### 5.3 Dynamic page title

```typescript
// /
document.title = 'Opportunities — Staffing Matcher'

// /opportunities/:id
document.title = `${roleTitle} @ ${client} — Staffing Matcher`
```

### 5.4 Vite dev proxy (`frontend/vite.config.ts`)

```typescript
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

### 5.5 `frontend/README.md`

```markdown
# Staffing Matcher — Frontend

## Prerequisites
- Node 20+, npm 10+
- Backend running at http://localhost:8000 — see ../backend/README.md or ../DEPLOYMENT.md

## Setup
npm install

## Environment
Default config in `.env.development` points to http://localhost:8000.
For local overrides create `.env.development.local` (gitignored).

## Development
npm run dev      # http://localhost:5173

## Production
npm run build    # output in dist/
npm run preview  # preview the production build locally
```

---

## Completion checklist

```
Frontend feature complete
──────────────────────────────────────────────────────────────────
[ ] Pre-flight: confirmed backend/ structure exists before starting
[ ] Pre-flight: read actual FastAPI routes — endpoint paths reconciled
[ ] Pre-flight: read actual response models — TypeScript types reconciled

[ ] Deliverable 0: .windsurf/rules.md — frontend rules appended (nothing removed)
[ ] Deliverable 0: root README.md — Workspaces section added

[ ] Deliverable 1: Vite scaffolded in frontend/ from repo root
[ ] Deliverable 1: Tailwind configured · CSS variables + fonts in index.css
[ ] Deliverable 1: frontend/src/api/client.ts — apiFetch, getOpportunities, getMatchResults
[ ] Deliverable 1: frontend/src/types/index.ts — reconciled with backend models
[ ] Deliverable 1: .env.development · .env.development.local gitignored

[ ] Deliverable 2: OpportunityTable — 10 columns, fixed widths, <table> element
[ ] Deliverable 2: StatusBadge + UrgencyBadge pills
[ ] Deliverable 2: SortableHeader — 3-click cycle (asc → desc → reset)
[ ] Deliverable 2: Default sort in utils/sorting.ts — status → urgency → date
[ ] Deliverable 2: Skeleton (8 rows) · empty state · error + retry
[ ] Deliverable 2: useOpportunities hook (staleTime 60s)

[ ] Deliverable 3: CandidatePanel — 480px, 200ms slide, table shrinks
[ ] Deliverable 3: Panel header renders immediately from row data
[ ] Deliverable 3: CandidateCard — ScoreBar, score colour, skill pills (max 6 + expand)
[ ] Deliverable 3: Availability display — correct colour per status
[ ] Deliverable 3: ScoreDimensions — 5 mini-bars, N/A for empty certs
[ ] Deliverable 3: Rationale toggle — collapsed by default
[ ] Deliverable 3: 3 skeleton cards on load · empty state
[ ] Deliverable 3: useCandidateMatch hook (enabled only when ID set, staleTime 120s)

[ ] Deliverable 4: AppShell sticky nav (56px, wordmark, date)
[ ] Deliverable 4: Routes / and /opportunities/:id
[ ] Deliverable 4: Row click pushes URL · panel close navigates back
[ ] Deliverable 4: Direct load of /opportunities/:id opens panel
[ ] Deliverable 4: QueryClientProvider + BrowserRouter in main.tsx

[ ] Deliverable 5: Keyboard nav — Escape, ArrowUp/Down, Enter, scroll into view
[ ] Deliverable 5: headcount > 1 pill in panel header
[ ] Deliverable 5: required_certifications empty → "N/A" in ScoreDimensions
[ ] Deliverable 5: Dynamic page title
[ ] Deliverable 5: Vite proxy /api → localhost:8000
[ ] Deliverable 5: frontend/.gitignore complete
[ ] Deliverable 5: frontend/README.md written
──────────────────────────────────────────────────────────────────
```
