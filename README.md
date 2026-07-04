# fullstack-fastapi-starter

Full-stack app: a **FastAPI** backend (Python, managed with [uv](https://docs.astral.sh/uv/))
that serves a **React 19 + Vite** single-page application from `./client`.

In production a single process serves everything: the SPA at `/` and the JSON
API under `/api`. Unknown paths fall back to `index.html` so client-side routing
works on refresh and deep links.

## Layout

```
app/            FastAPI backend (app.main:app)
client/         React + Vite SPA (built to client/dist)
Dockerfile      Multi-stage build: Vite bundle -> Python runtime
railway.toml    Railway deployment config
```

## Local development

Run the backend and the Vite dev server side by side (Vite proxies `/api` to the
backend, so the browser sees a single origin — no CORS):

```bash
# Terminal 1 — API with auto-reload
uv sync
uv run uvicorn app.main:app --reload --port 8000

# Terminal 2 — client with hot-module reload
cd client && yarn install && yarn dev   # http://localhost:5173
```

### Run the production build locally

Serve the real bundle through FastAPI exactly as in production:

```bash
cd client && yarn build && cd ..
uv run uvicorn app.main:app --port 8000   # http://localhost:8000
```

## Deploying to Railway

Railway detects the `Dockerfile` and builds it — no extra setup needed.

1. Push this repo to a Railway service (or `railway up`).
2. Railway builds the image (client bundle → Python runtime) and starts it with
   the command in `railway.toml`, injecting `$PORT` automatically.
3. Healthcheck: `GET /api/health`.

The client is built inside the image, so `client/dist` is **not** committed.

## Notes

- `/api/*` paths that don't match a route return JSON `404` (never the HTML shell).
- Fingerprinted assets under `/assets/*` are served `immutable`; `index.html` is
  `no-cache` so new deploys are picked up immediately.
- Responses are gzip-compressed above 1 KB.
