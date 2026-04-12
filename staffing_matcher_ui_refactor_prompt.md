# StaffMatcher — UI Refactor Prompt

> Use in Windsurf Cascade (Planning mode).
> Reference this file in the Cascade input:
> "Read `staffing_matcher_ui_refactor_prompt.md` and rebuild the frontend
>  as described. Start with Deliverable 0 and wait for my confirmation
>  before proceeding with each deliverable."

---

## Objective

Completely replace the existing frontend with a polished, production-quality UI.
The current React/Vite/TypeScript scaffold is being discarded and rebuilt from scratch.
The backend is untouched — only `frontend/` changes.

The application is called **StaffMatcher**.

---

## Pre-flight: read before writing any code

Before generating anything, read the following backend files and report back:

1. `backend/src/staffing_matcher/api/` — list all route files and the exact
   HTTP method + path for every endpoint
2. The response model for the opportunities list endpoint — note every field name
   and type exactly as defined in the Pydantic model
3. The response model for the match results endpoint — same
4. `backend/.env.example` — confirm the backend port

This analysis ensures the frontend types and API calls match the real backend
contracts. Do not assume — read and report first.

---

## Tech stack (non-negotiable)

| Concern | Choice |
|---|---|
| Framework | React 18 + TypeScript |
| Build tool | Vite |
| Component library | **Mantine v7** |
| Icons | **Tabler Icons** (`@tabler/icons-react`) — Mantine's native icon set |
| Data fetching | **TanStack Query v5** |
| Routing | **React Router v6** |
| HTTP | native `fetch` wrapped in a typed client |
| Theming | Mantine `MantineProvider` with custom theme |
| Dependency mgmt | npm |

No Tailwind. No shadcn/ui. No Material UI. No Bootstrap. Mantine only.

---

## Design direction

**Aesthetic: modern glass-morphism, inspired by macOS Sonoma / Windows 11 Fluent.**

Clean, airy, confident. The UI should feel like a premium internal tool —
not a generic dashboard template, not a 2015 Bootstrap admin panel.

### Visual language

- **Surfaces:** Layered depth using subtle transparency and backdrop blur on
  cards and panels. Cards feel like frosted glass sitting above the page.
- **Borders:** Very subtle — `1px solid` at low opacity. Borders define edges
  without being heavy.
- **Radius:** Generous — `12px` on cards, `8px` on inputs and buttons,
  `999px` on pills/badges.
- **Shadows:** Soft, multi-layer:
  - Cards: `0 1px 3px rgba(0,0,0,0.12), 0 4px 16px rgba(0,0,0,0.08)`
  - Elevated (panel): `0 8px 32px rgba(0,0,0,0.16)`
- **Motion:** Purposeful but fast. Panel slides in 220ms. Hover states 120ms.
  No bouncy springs — this is a professional tool.

### Colour system

Define a custom Mantine theme. Use Mantine's `createTheme()`.

**Dark theme (default):**
- Page background: `#0F1117` (near-black, not pure black)
- App shell navbar: `#13151C`
- Card surface: `rgba(255,255,255,0.04)` with `backdrop-filter: blur(12px)`
- Card border: `rgba(255,255,255,0.08)`
- Text primary: `#F1F3F5`
- Text secondary: `#868E96`
- Accent (primary): `#4C6EF5` (Mantine's indigo-5 — clean, not purple, not cyan)
- Accent hover: `#4263EB`
- Success: `#2F9E44`
- Warning: `#E67700`
- Danger: `#C92A2A`

**Light theme:**
- Page background: `#F8F9FA`
- App shell navbar: `#FFFFFF`
- Card surface: `#FFFFFF`
- Card border: `rgba(0,0,0,0.07)`
- Text primary: `#1A1B1E`
- Text secondary: `#868E96`
- Accent: `#4C6EF5`

**Theme toggle:** A single icon button in the top-right of the nav bar.
Moon icon (dark mode active) → Sun icon (light mode active).
Persist the preference to `localStorage`.

### Typography

Use Mantine's default font stack — it uses system fonts by default which gives
the macOS/Windows native feel at zero cost. Do not import Google Fonts.

- Heading sizes: use Mantine's `Title` component with `order` prop
- Body: 14px, `lineHeight: 1.6`
- Monospace (IDs, codes): `font-family: var(--mantine-font-family-monospace)`

### Status and urgency colours

Define these as Mantine `Badge` color mappings. Use Mantine's built-in
colour names where possible, custom hex only when needed.

**Opportunity status:**
| Status | Mantine color | Variant |
|---|---|---|
| Open | `green` | `light` |
| In Progress | `indigo` | `light` |
| Submitted | `yellow` | `light` |
| On Hold | `gray` | `light` |

**Urgency:**
| Urgency | Mantine color | Variant |
|---|---|---|
| Immediate | `red` | `filled` |
| Within 2 Weeks | `orange` | `light` |
| Within 30 Days | `yellow` | `light` |
| Flexible | `gray` | `outline` |

**Match score colour (inline — not a badge):**
| Score | Color |
|---|---|
| ≥ 70% | `var(--mantine-color-green-5)` |
| 40–69% | `var(--mantine-color-orange-5)` |
| < 40% | `var(--mantine-color-red-5)` |

---

## Application structure

```
frontend/
├── public/
├── src/
│   ├── api/
│   │   └── client.ts
│   ├── components/
│   │   ├── layout/
│   │   │   └── AppShell.tsx
│   │   ├── opportunities/
│   │   │   ├── OpportunityTable.tsx
│   │   │   ├── StatusBadge.tsx
│   │   │   └── UrgencyBadge.tsx
│   │   └── candidates/
│   │       ├── CandidatePanel.tsx
│   │       └── CandidateCard.tsx
│   ├── hooks/
│   │   ├── useOpportunities.ts
│   │   └── useCandidateMatch.ts
│   ├── theme/
│   │   └── theme.ts           # Mantine createTheme() config
│   ├── types/
│   │   └── index.ts
│   ├── utils/
│   │   └── sorting.ts
│   ├── App.tsx
│   ├── main.tsx
│   └── index.css
├── index.html
├── vite.config.ts
├── tsconfig.json
├── .env.development
└── package.json
```

---

## Deliverable 0 — Wipe and reinitialise

Delete the entire contents of `frontend/` and reinitialise from scratch.
Do not keep any files from the previous implementation.

```bash
# From repo root
rm -rf frontend
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install

# Mantine core
npm install @mantine/core @mantine/hooks

# Icons
npm install @tabler/icons-react

# Data fetching + routing
npm install @tanstack/react-query react-router-dom
```

Do NOT install Tailwind, shadcn, Bootstrap, or Material UI.

After installing, add the Mantine CSS import to `frontend/src/main.tsx`:
```typescript
import '@mantine/core/styles.css'
```

Confirm Deliverable 0 before proceeding.

---

## Deliverable 1 — Theme and app shell

### 1.1 Custom theme (`frontend/src/theme/theme.ts`)

```typescript
import { createTheme, MantineColorsTuple } from '@mantine/core'

const indigo: MantineColorsTuple = [
  '#EDF2FF', '#E0E7FF', '#C7D2FE',
  '#A5B4FC', '#818CF8', '#4C6EF5',
  '#4263EB', '#3B5BDB', '#3451C7', '#2F44AE'
]

export const theme = createTheme({
  primaryColor: 'indigo',
  colors: { indigo },
  defaultRadius: 'md',
  fontSizes: { sm: '13px', md: '14px' },
  components: {
    Card: {
      defaultProps: { radius: 'lg', withBorder: true },
    },
    Badge: {
      defaultProps: { radius: 'xl' },
    },
    Button: {
      defaultProps: { radius: 'md' },
    },
  },
})
```

### 1.2 Theme persistence

In `frontend/src/App.tsx`, use Mantine's `useLocalStorage` hook from
`@mantine/hooks` to persist the colour scheme:

```typescript
import { useLocalStorage } from '@mantine/hooks'
import { ColorSchemeScript, MantineProvider } from '@mantine/core'

export default function App() {
  const [colorScheme, setColorScheme] = useLocalStorage<'dark' | 'light'>({
    key: 'staffmatcher-color-scheme',
    defaultValue: 'dark',
  })

  return (
    <MantineProvider theme={theme} forceColorScheme={colorScheme}>
      {/* router and content */}
    </MantineProvider>
  )
}
```

Pass `setColorScheme` down to the nav bar toggle button via context or prop.

### 1.3 AppShell (`frontend/src/components/layout/AppShell.tsx`)

Use Mantine's `AppShell` component with `navbar` and `header` layout.

**Header (60px):**
- Left: App logo — a Tabler `IconUsers` icon in accent colour + wordmark
  **"Staff"** (regular weight) **"Matcher"** (bold) — no space visually,
  one word reads as a proper product name
- Right side group (left to right):
  - Theme toggle button: `ActionIcon` variant `subtle`, size `lg`
    - Dark mode active: `IconSun` icon
    - Light mode active: `IconMoon` icon
  - Divider (vertical)
  - User pill: Avatar initials + "Sourcing Team" label, text-secondary

**Navbar (260px, collapsible on mobile):**
- App name repeated as section header at top, smaller, text-secondary
- Single nav item: `IconBriefcase` + "Opportunity Matcher" — active/highlighted
  with accent background pill
- Bottom of navbar: version label `v1.0.0` in text-secondary, 12px

**Dark theme navbar styling:**
```css
background: #13151C;
border-right: 1px solid rgba(255,255,255,0.06);
```

**Light theme navbar:**
```css
background: #FFFFFF;
border-right: 1px solid rgba(0,0,0,0.07);
```

Apply these via Mantine's `sx` prop or CSS modules targeting the AppShell
navbar slot — do not use inline `style` on the AppShell component directly.

### 1.4 Responsive behaviour

- Desktop (≥ 768px): navbar always visible, 260px wide
- Mobile (< 768px): navbar hidden by default, opens via hamburger
  (`IconMenu2`) in the header left side. Use Mantine's `useDisclosure` hook
  to control the open state.

Confirm Deliverable 1 before proceeding.

---

## Deliverable 2 — Opportunities view

### 2.1 Page layout

Route: `/`

```
Header: "Opportunity Matcher"      ← Mantine Title order=2
Subtitle: "N opportunities · M active"  ← Text c="dimmed" size="sm"

[OpportunityTable]
```

Page padding: `px="xl" py="lg"` using Mantine's `Container` with `size="xl"`.

### 2.2 OpportunityTable

Use Mantine's `Table` component with `striped`, `highlightOnHover`,
`withColumnBorders={false}`, `verticalSpacing="sm"`.

Wrap the table in a Mantine `Card` with `padding={0}` — the card provides
the glass surface and border; the table fills it edge-to-edge.

**Columns:**

| Column | Notes |
|---|---|
| Status | `StatusBadge` component |
| Urgency | `UrgencyBadge` component |
| Client | Text |
| Role | `fw={500}` |
| Seniority | Text |
| Practice Area | Text |
| Region | Text |
| Start Date | `MMM D, YYYY` format |
| Headcount | Centred, show `IconUsers` icon + number if > 1 |
| Remote | `IconCheck` in green or `IconMinus` in dimmed |

**Column headers** — each is a clickable `Group` with sort chevron:
- Active ascending: `IconChevronUp` in accent colour
- Active descending: `IconChevronDown` in accent colour
- Inactive: `IconSelector` at 40% opacity, full on hover
- 3-click cycle: asc → desc → reset to default sort

**Default sort (status priority → urgency priority → start date asc):**
```typescript
const STATUS_ORDER = { Open: 0, 'In Progress': 1, Submitted: 2, 'On Hold': 3 }
const URGENCY_ORDER = { Immediate: 0, 'Within 2 Weeks': 1, 'Within 30 Days': 2, Flexible: 3 }
```
All sort logic in `frontend/src/utils/sorting.ts`.

**Row click:** entire `<Table.Tr>` is clickable. Selected row:
- Dark: `background: rgba(76, 110, 245, 0.12)`
- Light: `background: rgba(76, 110, 245, 0.07)`
- Left border: `3px solid var(--mantine-color-indigo-5)`

**Loading state:** Use Mantine `Skeleton` component. Render 8 skeleton rows
inside the table structure — same column count, `Skeleton` in each cell,
`animate` prop enabled.

**Empty state:** Mantine `Center` + `Stack` with `IconFileSearch` (size 48,
color dimmed) + `Text` "No opportunities found".

**Error state:** Mantine `Alert` with `IconAlertCircle`, `color="red"`,
`variant="light"` + a `Button` "Retry" calling `refetch()`.

### 2.3 StatusBadge and UrgencyBadge

Both use Mantine `Badge` component. Define colour mappings as constants:

```typescript
// StatusBadge.tsx
const STATUS_COLORS: Record<string, string> = {
  'Open': 'green',
  'In Progress': 'indigo',
  'Submitted': 'yellow',
  'On Hold': 'gray',
}
// variant="light" for all

// UrgencyBadge.tsx
const URGENCY_COLORS: Record<string, string> = {
  'Immediate': 'red',
  'Within 2 Weeks': 'orange',
  'Within 30 Days': 'yellow',
  'Flexible': 'gray',
}
// Immediate: variant="filled", rest: variant="light"
```

### 2.4 useOpportunities hook

```typescript
useQuery({
  queryKey: ['opportunities'],
  queryFn: getOpportunities,
  staleTime: 60_000,
})
```

Returns `{ opportunities, isLoading, isError, error, refetch }`.

Confirm Deliverable 2 before proceeding.

---

## Deliverable 3 — Candidate panel

When a row is clicked, a panel slides in from the **right** side.
The table content area shrinks to accommodate it — the panel does NOT overlap
the table on desktop.

### 3.1 Panel structure

Use a `Drawer` component from Mantine with:
- `position="right"`
- `size={440}`
- `withOverlay={false}` — no dimming overlay on desktop
- `withCloseButton={false}` — use the custom ← Back button instead
- `lockScroll={false}`

On mobile (< 768px): switch to `withOverlay={true}`, full-width drawer.

**Panel header:**
```
[← Back]                                    ActionIcon + "Back" text

[Role Title]                                Title order=3
[Client]  ·  [Region]                       Text size="sm" c="dimmed"
[Needs N badge — only if headcount > 1]     Badge color="gray" variant="outline"

[Divider]

[N candidates matched]                      Text size="xs" tt="uppercase"
                                            fw={600} c="dimmed" ls={1}
```

**Panel background:**
- Dark: `background: #13151C` (same as navbar — feels like a drawer from the side)
- Light: `background: #FFFFFF`
- Border-left: `1px solid rgba(255,255,255,0.06)` dark / `rgba(0,0,0,0.07)` light

### 3.2 CandidateCard

Each candidate is a Mantine `Card` with `radius="lg"`, `withBorder`,
`padding="md"`. Cards are stacked in a `Stack` with `gap="sm"`.
Ordered by `final_score` descending.

**Card layout:**

```
┌─────────────────────────────────────────────────────┐
│  [Name]  [Seniority badge]          [Score: 87%]    │
│  [Practice Area]  ·  [Region]                       │
│                                                     │
│  [Score progress bar — full width, 6px, accent]     │
│                                                     │
│  Matched  [pill] [pill] [pill] [+N more]            │
│  Missing  [pill] [pill]                             │
│                                                     │
│  [Availability icon + status + date]                │
│                                                     │
│  [▼ Rationale]   ← collapsible                     │
│    [rationale text when open]                       │
│    [score breakdown table when open]                │
└─────────────────────────────────────────────────────┘
```

**Score display (top right):**
- Large `Text` component: `Math.round(final_score * 100)` + `%`
- `fw={700}`, `size="xl"`
- Colour: green ≥ 70%, orange 40–69%, red < 40%

**Score progress bar:**
Use Mantine `Progress` component:
```typescript
<Progress
  value={final_score * 100}
  size={6}
  radius="xl"
  color={scoreColor}
/>
```

**Seniority badge:** Mantine `Badge` color="gray" variant="outline" size="sm"

**Skill pills:**
- Matched skills: Mantine `Badge` color="green" variant="light" size="sm"
- Missing skills: Mantine `Badge` color="red" variant="light" size="sm"
- Show max 5 per category
- Overflow: Mantine `Badge` color="gray" variant="subtle" → `+N more`
  — clicking expands inline using `useState`

**Availability row:**
Use Mantine `Group` with `gap="xs"`:
- Available → `IconCircleCheck` color green + date text
- Available Soon → `IconClock` color orange + date text
- On Assignment → `IconCalendarEvent` color orange + "Until [date]"
- On Leave → `IconCalendarOff` color orange + "Until [date]"

All dates formatted as `MMM D, YYYY`.

**Rationale collapsible:**
Use Mantine `Collapse` component with a toggle button:
- Closed: `IconChevronDown` + "View rationale" — `variant="subtle"` Button,
  size="xs", color="gray"
- Open: `IconChevronUp` + "Hide rationale" — same styling

Inside the collapse:
1. Rationale text: `Text size="sm"` `c="dimmed"` `fs="italic"` inside a
   `Box` with `pl="sm"` and left border:
   ```typescript
   style={{ borderLeft: '2px solid var(--mantine-color-indigo-4)' }}
   ```

2. Score breakdown — Mantine `Table` (no borders, compact):

```
Skills        [Progress bar]    80%
Seniority     [Progress bar]   100%
Certs         [Progress bar]    40%   ← "N/A" text if no certs required
Availability  [Progress bar]   100%
Semantic      [Progress bar]    70%
```

   Each row: label `w={100}` · `Progress` flex-grow `size={4}` · pct `w={40}` right-align.

**Card hover state:**
- Dark: `background: rgba(255,255,255,0.03)` on hover
- Light: `background: rgba(0,0,0,0.02)` on hover
- Transition: 120ms

### 3.3 Loading state

While `useCandidateMatch` is fetching, render 3 skeleton cards inside the panel.
Each skeleton card: `Skeleton height={160} radius="lg"`.
Panel header renders immediately from the row click data — no waiting.

### 3.4 Empty state

`Center` + `Stack`: `IconUserOff` (size 40, dimmed) + "No candidates matched
this opportunity".

### 3.5 useCandidateMatch hook

```typescript
useQuery({
  queryKey: ['candidates', opportunityId],
  queryFn: () => getMatchResults(opportunityId!),
  enabled: !!opportunityId,
  staleTime: 120_000,
})
```

Confirm Deliverable 3 before proceeding.

---

## Deliverable 4 — Routing, API client, types

### 4.1 Routes

```
/                       Opportunities table, panel closed
/opportunities/:id      Opportunities table, panel open for :id
```

- Row click → push `/opportunities/:id`
- Panel close (← Back or `Escape`) → navigate to `/`
- Direct load of `/opportunities/:id` → table + panel open immediately

### 4.2 API client (`frontend/src/api/client.ts`)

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
```

**Before writing the named exports** (`getOpportunities`, `getMatchResults`),
read `backend/src/staffing_matcher/api/` and use the exact route paths defined
there. Do not guess.

### 4.3 TypeScript types (`frontend/src/types/index.ts`)

**Before writing these interfaces**, read the Pydantic response models in
`backend/src/staffing_matcher/` and mirror them exactly.
If a field exists in the backend model but is not listed below, add it.
If a field below does not exist in the backend model, remove it.

Reference interfaces (reconcile against actual backend before using):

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
  engagement_start: string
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
  final_score: number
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

### 4.4 Environment

`frontend/.env.development`:
```
VITE_API_BASE_URL=http://localhost:8000
```

`frontend/vite.config.ts` — add dev proxy:
```typescript
server: {
  proxy: {
    '/api': { target: 'http://localhost:8000', changeOrigin: true }
  }
}
```

### 4.5 TanStack Query setup (`frontend/src/main.tsx`)

```typescript
import '@mantine/core/styles.css'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false }
  }
})

// Wrap App in QueryClientProvider + BrowserRouter
```

Confirm Deliverable 4 before proceeding.

---

## Deliverable 5 — Polish

### 5.1 Keyboard navigation

- `Escape` → close panel, navigate to `/`
- `ArrowUp` / `ArrowDown` → move between rows (table focused)
- `Enter` → open panel for focused row
- Focused row scrolls into view: `scrollIntoView({ block: 'nearest' })`

### 5.2 Page titles

```typescript
// /
document.title = 'Opportunities · StaffMatcher'

// /opportunities/:id
document.title = `${roleTitle} @ ${client} · StaffMatcher'`
```

### 5.3 Responsive behaviour summary

| Breakpoint | Navbar | Candidate panel |
|---|---|---|
| ≥ 992px (desktop) | Always visible, 260px | 440px drawer, no overlay |
| 768–991px (tablet) | Collapsible via hamburger | 440px drawer, no overlay |
| < 768px (mobile) | Hidden, hamburger toggle | Full-width drawer with overlay |

Use Mantine's `useMediaQuery` from `@mantine/hooks` for breakpoint detection.

### 5.4 `frontend/.gitignore`

```
node_modules/
dist/
.env.development.local
.env.production.local
```

### 5.5 `frontend/README.md`

Prerequisites, `npm install`, `npm run dev` (port 5173), `npm run build`.
Note: start backend first on port 8000.

---

## What NOT to do

- Do not use `style={{}}` inline styles for colours — use Mantine props
  (`c=`, `bg=`, `color=`) or `var(--mantine-color-*)` CSS variables
- Do not install Tailwind, Bootstrap, or any other CSS framework
- Do not use `<table>` HTML elements directly — use Mantine's `Table` component
- Do not place raw `fetch()` calls in components — use `useOpportunities` and
  `useCandidateMatch` hooks only
- Do not hardcode `http://localhost:8000` anywhere except `.env.development`
- Do not skip the pre-flight backend analysis — type mismatches are the most
  common source of runtime errors

---

## Completion checklist

```
UI Refactor complete — StaffMatcher
──────────────────────────────────────────────────────────────────
[ ] Pre-flight: backend routes read and confirmed
[ ] Pre-flight: Opportunity response model read — types reconciled
[ ] Pre-flight: MatchResult response model read — types reconciled

[ ] Deliverable 0: frontend/ wiped and reinitialised
[ ] Deliverable 0: Mantine v7 + Tabler Icons + TanStack Query + Router installed
[ ] Deliverable 0: @mantine/core/styles.css imported in main.tsx

[ ] Deliverable 1: custom theme in theme/theme.ts (indigo primary, custom radii)
[ ] Deliverable 1: dark/light scheme persisted to localStorage (default: dark)
[ ] Deliverable 1: AppShell — header 60px, navbar 260px, StaffMatcher wordmark
[ ] Deliverable 1: theme toggle button (moon/sun icon) in header
[ ] Deliverable 1: single nav item "Opportunity Matcher" with IconBriefcase
[ ] Deliverable 1: mobile hamburger collapses navbar

[ ] Deliverable 2: OpportunityTable in Mantine Card (padding 0)
[ ] Deliverable 2: Mantine Table with striped + highlightOnHover
[ ] Deliverable 2: StatusBadge + UrgencyBadge using Mantine Badge
[ ] Deliverable 2: SortableHeader — 3-click cycle using Tabler icons
[ ] Deliverable 2: Default sort in utils/sorting.ts
[ ] Deliverable 2: Mantine Skeleton loading (8 rows)
[ ] Deliverable 2: Empty state (IconFileSearch + text)
[ ] Deliverable 2: Error state (Mantine Alert + Retry button)
[ ] Deliverable 2: useOpportunities hook (staleTime 60s)

[ ] Deliverable 3: Mantine Drawer — right, 440px, no overlay on desktop
[ ] Deliverable 3: Panel header with back button, title, client, region
[ ] Deliverable 3: Headcount pill shown only when > 1
[ ] Deliverable 3: CandidateCard — Progress bar, skill badges, availability
[ ] Deliverable 3: Mantine Collapse for rationale + score breakdown
[ ] Deliverable 3: Skill pills capped at 5 with +N expand
[ ] Deliverable 3: Skeleton loading (3 cards) — header renders immediately
[ ] Deliverable 3: Empty state (IconUserOff + text)
[ ] Deliverable 3: useCandidateMatch hook (enabled only when ID set)

[ ] Deliverable 4: Routes / and /opportunities/:id
[ ] Deliverable 4: Row click pushes URL · panel close navigates back
[ ] Deliverable 4: Direct load of /opportunities/:id opens panel
[ ] Deliverable 4: API client with apiFetch — paths from backend routes
[ ] Deliverable 4: TypeScript types reconciled with backend models
[ ] Deliverable 4: .env.development + Vite proxy configured
[ ] Deliverable 4: QueryClientProvider + BrowserRouter in main.tsx

[ ] Deliverable 5: Keyboard nav (Escape, arrows, Enter)
[ ] Deliverable 5: Page title updates dynamically
[ ] Deliverable 5: Responsive breakpoints verified (desktop/tablet/mobile)
[ ] Deliverable 5: .gitignore complete
[ ] Deliverable 5: README.md written
──────────────────────────────────────────────────────────────────
```
