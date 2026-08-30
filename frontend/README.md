# SmartSchool Frontend

React + TypeScript web portal for SmartSchool SMS (Rushd Educational Institute) —
the admin/secretary/teacher-facing counterpart to the `SMARTSCHOOL-backend` API.
Bilingual Arabic (RTL) and English (LTR), and built to run fully offline on the school's local network
(self-hosted fonts, no external CDN dependency at runtime).

## Stack

- Vite + React 19 + TypeScript
- React Router for routing, TanStack Query for data fetching/caching
- Axios client with automatic refresh-token rotation
- Hand-written CSS (design tokens in `src/styles/tokens.css`) — no UI kit
- `@fontsource/cairo` self-hosted (no Google Fonts / external CDN)

## Local development

Requires the backend running (see `../SMARTSCHOOL-backend/README.md`, or
`docker compose up -d backend` from the repo root).

```bash
npm install
npm run dev
```

The dev server proxies `/api` to `http://localhost:8090` by default (see
`vite.config.ts`); override with `VITE_PROXY_TARGET` in `.env.local` if your
backend runs elsewhere.

## Docker

Not run standalone — it's one service in the root `docker-compose.yml`:

```bash
cd ..
cp .env.example .env   # first time only
docker compose up -d
```

The frontend is served by nginx (`Dockerfile`, `nginx.conf`), which also
reverse-proxies `/api/` to the `backend` container internally — the browser
only ever talks to the frontend's own origin, so there's no CORS
configuration to manage in either service.

## Structure

```
src/
  api/          Axios client + typed endpoint functions mirroring openapi.yaml
  auth/         AuthContext, route guards (RequireAuth, RequirePermission)
  components/   layout/ (sidebar, topbar) and ui/ (shared building blocks)
  pages/        one folder per domain module (students, attendance, grading, ...)
  icons/        small hand-drawn inline SVG icon set
  lib/          formatting, entity-picker loaders, pagination helpers
  styles/       tokens.css (design tokens) + global.css
```

Navigation and page access are driven by the backend's real permission
strings (`students.read`, `attendance.mark`, ...) — see
`src/components/layout/nav.ts` and `src/auth/RequireAuth.tsx`.

The language switch in the sign-in screen and top bar remembers the user’s
choice in the browser. It updates the document language and text direction,
so navigation is on the right for Arabic and on the left for English.
