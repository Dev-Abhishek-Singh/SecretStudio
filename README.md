# Random Secret Generator (Secret Studio)

Full-stack, production-ready cryptographic secret generator powered by Python's `secrets` module (OS CSPRNG), split into separate `backend/` (FastAPI + Python 3.15 + `uv` + SlowAPI) and `frontend/` (Next.js 16 + React 19 + shadcn/ui + Tailwind v4 + Bun/Node 22) services.

## Features

- **Formats**: `password`, `alphanumeric`, `hex`, `urlsafe`, `base64`, `api_key`, and `uuid4`
- **Built-in presets**: `jwt`, `session`, `api_key`, `database_password`, `webhook_signing`, and `encryption_key`
- **Controls**: configurable length (12–512, ignored for `uuid4`), batch count (1–25), character class toggles, ambiguous/custom character exclusions, and optional prefixes (up to 32 chars matching `^[a-zA-Z0-9_-]*$`)
- **Metadata**: estimated entropy in bits and strength rating (`weak`, `moderate`, `strong`, `very_strong`)
- **Security**: `no-store` / `no-cache` response headers, SlowAPI rate limiting (in-memory or Redis), security headers (`X-Request-ID`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), and hardened non-root containers (`cap_drop: ALL`, `no-new-privileges`, read-only backend filesystem)

## Architecture

```text
Client ──▶ Caddy (VPS) ──▶ 127.0.0.1:3005 → frontend:3000 (Next.js BFF proxy) ──▶ backend:8000 (FastAPI, internal)
```

- Next.js Route Handlers proxy `/api/*` requests to `BACKEND_URL` (`http://backend:8000` in Docker Compose, defaulting to `http://127.0.0.1:8000` locally), forwarding `X-Forwarded-For`, `X-Real-IP`, and `X-Request-ID` so FastAPI's SlowAPI rate limiter and `app.access` logs always use the real client IP.
- Only `frontend` binds to the host (`127.0.0.1:3005:3000`); `backend` stays strictly on the internal Docker bridge network.
- In production (`ENVIRONMENT=production`), FastAPI disables interactive OpenAPI docs (`/docs` and `/redoc`).
- The frontend Docker image installs dependencies with Bun (`oven/bun:alpine`) and builds/runs the standalone Next.js bundle with Node.js 22 (`node:22-alpine`).

## Project Structure

```text
├── backend/       # FastAPI, Python 3.15 (lazy imports), uv, SlowAPI, pytest, Ruff, Dockerfile
│   ├── app/
│   │   ├── routes/    # /health, /ready, /api/v1/secrets/*
│   │   └── services/  # CSPRNG secret generator & presets
│   └── tests/         # Unit, API, health, and client IP tests
├── frontend/      # Next.js 16 (standalone), React 19, shadcn/ui, Tailwind v4, Bun, oxlint, Dockerfile
│   └── src/
│       ├── app/api/   # BFF proxy route handlers
│       ├── components/
│       └── lib/
└── compose.yaml   # Production Docker Compose stack (with optional Redis service for scaling)
```

## API Endpoints

| Frontend BFF Route | FastAPI Route | Method | Description |
| --- | --- | --- | --- |
| `/api/health` | `/health` | `GET` | Liveness probe |
| — | `/ready` | `GET` | Readiness probe |
| `/api/secrets/generate` | `/api/v1/secrets/generate` | `POST` | Generate secrets from JSON payload |
| `/api/secrets/generate` | `/api/v1/secrets/generate` | `GET` | Generate secrets via query parameters |
| `/api/secrets/presets` | `/api/v1/secrets/presets` | `GET` | List built-in secret presets |
| `/api/secrets/presets/:name` | `/api/v1/secrets/presets/{preset_name}` | `POST` | Generate secret(s) from a named preset |

## Run with Docker Compose

```bash
docker compose up -d --build
```

In your `Caddyfile`:

```caddyfile
secrets.example.com {
    reverse_proxy 127.0.0.1:3005
}
```

### Environment Variables

`compose.yaml` loads optional overrides from `./backend/.env` and sets the following defaults:

| Variable | Default | Description |
| --- | --- | --- |
| `ENVIRONMENT` | `production` | `development`, `staging`, `production`, or `test` |
| `LOG_LEVEL` | `INFO` | Backend logging level |
| `WEB_CONCURRENCY` | `2` | Uvicorn worker count |
| `TRUST_PROXY_HEADERS` | `true` | Trust forwarded IP headers (`false` in standalone backend defaults) |
| `TRUSTED_PROXY_HOPS` | `1` | Number of trusted proxy hops in `X-Forwarded-For` |
| `FORWARDED_ALLOW_IPS` | `172.16.0.0/12,127.0.0.1` | IPs allowed to supply proxy headers |
| `RATE_LIMIT_ENABLED` | `true` | Enable SlowAPI rate limiting |
| `RATE_LIMIT_DEFAULT` | `60/minute` | Default per-IP rate limit |
| `RATE_LIMIT_GENERATE` | `30/minute` | Per-IP rate limit for generation endpoints |
| `RATE_LIMIT_STORAGE_URI` | `memory://` | Limiter backend (uncomment `redis` in `compose.yaml` and set `redis://redis:6379/0` for multiple replicas) |
| `BACKEND_URL` | `http://backend:8000` | Frontend server-side URL for the FastAPI backend |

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
bunx --cwd frontend oxlint
bun run --cwd frontend build
```
