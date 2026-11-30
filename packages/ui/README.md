# noka-ui

React chat UI for the Network Operations Knowledge Assistant.

- **React 19 + TypeScript + Vite**, TanStack Router (single `/` chat route)
- **TanStack Query** polls the BFF `/ready` endpoint and surfaces degradation
- Chat streams over **SSE** from the BFF `/api/chat` endpoint, with inline
  citations and a degraded-mode banner when the backend reports unavailable
  dependencies

## Development

From the repository root:

```bash
make setup    # or: pnpm install
make dev-ui   # vite dev server on http://localhost:5173
```

Set `VITE_API_BASE_URL` (see root `.env.example`) when the BFF is not
reachable at `http://localhost:8000`; unset it in containers, where nginx
proxies `/api`, `/ready`, and `/health` to the `bff` service.

## Quality gates

```bash
pnpm --filter noka-ui lint
pnpm --filter noka-ui typecheck
pnpm --filter noka-ui test
```

## Container

Built from the repository root (the pnpm workspace must be in the context):

```bash
make containers-build-ui
```
