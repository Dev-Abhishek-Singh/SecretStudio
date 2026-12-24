# Random Secret Generator (Secret Studio)

Full-stack, production-ready cryptographic secret generator split into separate `backend/` (FastAPI + Python 3.15 + `uv` + SlowAPI) and `frontend/` (Next.js 16 + React 19 + shadcn/ui + Tailwind v4 + Bun) folders.

## Architecture

```text
Client ──▶ Caddy (VPS) ──▶ frontend:3000 (Next.js BFF proxy) ──▶ backend:8000 (FastAPI, internal)
```

- The Next.js Route Handlers proxy `/api/*` requests to `BACKEND_URL` (`http://backend:8000` in Docker Compose), forwarding `X-Forwarded-For` and `X-Real-IP` so FastAPI's SlowAPI rate limiter and `app.access` logs always use the real client IP.
- Only `frontend` binds to `127.0.0.1:3000` on the VPS; `backend` stays strictly on the internal Docker network.

## Project Structure

```text
├── backend/       # FastAPI, Python 3.15 (lazy imports), uv, SlowAPI, pytest, Ruff, Dockerfile
├── frontend/      # Next.js 16, React 19, shadcn/ui, Tailwind v4, Bun, Dockerfile
└── compose.yaml   # Production Docker Compose stack
```

## Run with Docker Compose

```bash
docker compose up -d --build
```

In your `Caddyfile`:

```caddyfile
secrets.example.com {
    reverse_proxy 127.0.0.1:3000
}
```

## Local Development

```bash
# Backend
uv sync --directory backend --dev --python 3.15
uv run --directory backend uvicorn app.main:app --reload

# Frontend (in another terminal)
bun install --cwd frontend
bun run --cwd frontend dev
```

## Testing & Linting

```bash
uv run --directory backend ruff check .
uv run --directory backend pytest -v
bun run --cwd frontend build
```
