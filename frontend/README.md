# StaffMatcher Frontend

Modern, glass-morphism UI for the AI-powered consultant-to-opportunity matching system.

## Tech Stack

- **React 18** + **TypeScript**
- **Vite** - Build tool
- **Mantine v7** - Component library
- **Tabler Icons** - Icon set
- **TanStack Query v5** - Data fetching
- **React Router v6** - Routing

## Prerequisites

- Node.js 18+ and npm
- Backend server running on port 8000

## Getting Started

### Installation

```bash
npm install
```

### Development

**Important:** Start the backend server first on port 8000.

```bash
npm run dev
```

The frontend will be available at http://localhost:5173

### Build

```bash
npm run build
```

The production build will be in the `dist/` directory.

### Preview Production Build

```bash
npm run preview
```

## Features

- **Dark/Light Theme** - Toggle with sun/moon icon, persisted to localStorage
- **Opportunity Table** - Sortable columns with 3-click cycle (asc → desc → reset)
- **Candidate Panel** - Slides in from right with match results and scores
- **Keyboard Navigation**:
  - `↑` / `↓` - Navigate table rows
  - `Enter` - Open candidate panel for focused row
  - `Escape` - Close candidate panel
- **URL-based State** - Direct links to opportunities (`/opportunities/:id`)
- **Responsive** - Mobile-friendly with hamburger menu

## Environment Variables

Create `.env.development.local` to override defaults:

```env
VITE_API_BASE_URL=http://localhost:8000
```

## Project Structure

```
src/
├── api/              # API client
├── components/       # React components
│   ├── candidates/   # Candidate panel & cards
│   ├── layout/       # AppShell, navigation
│   └── opportunities/# Opportunity table & badges
├── hooks/            # React Query hooks
├── pages/            # Route pages
├── theme/            # Mantine theme config
├── types/            # TypeScript types
└── utils/            # Sorting & helpers
```

## Notes

- Backend must be running on port 8000 before starting the frontend
- API requests are proxied through Vite dev server (`/api` → `http://localhost:8000`)
- Types are synchronized with backend Pydantic models
