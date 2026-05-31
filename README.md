# GARUDA

GARUDA is a graph-aware vendor cyber-risk simulation workspace with a FastAPI
backend and a Next.js visualization console.

## Run the Backend

```bash
uv sync
uv run python -m app.api.main
```

The API starts on `http://localhost:8000` and exposes:

- `GET /health`
- `GET /dashboard-data`
- `GET /latest-threats`
- `POST /simulate-attack`
- `POST /simulate-animated`
- `WS /live-alerts`

Kafka and Neo4j are optional at development time. If they are not available, the
backend falls back to the in-memory dependency graph so the dashboard and
simulation flows still run.

## Run the UI

```bash
cd app/web
pnpm install
pnpm run dev
```

The UI starts on `http://localhost:3000` and reads the backend from
`NEXT_PUBLIC_API_URL` or `http://localhost:8000` by default.

## Optional Infrastructure

```bash
docker compose up -d
```

This starts Postgres, Neo4j, Kafka, and Kafka UI for the fuller local stack.
