# Staffing Matcher — Frontend

## Prerequisites
- Node 20+, npm 10+
- Backend running at http://localhost:8000 — see ../backend/README.md or ../DEPLOYMENT.md

## Setup
```bash
npm install
```

## Environment
Default config in `.env.development` points to http://localhost:8000.
For local overrides create `.env.development.local` (gitignored).

## Development
```bash
npm run dev      # http://localhost:5173
```

## Production
```bash
npm run build    # output in dist/
npm run preview  # preview the production build locally
```
