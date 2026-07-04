"""FastAPI application entrypoint.

Serves the JSON API under ``/api`` and the compiled React single-page
application (everything else). In production the client is built ahead of time
(``yarn build`` in ``./client``) and its output lives in ``client/dist``; this
server hands that ``index.html`` back for any unknown path so the client-side
router can take over.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.responses import FileResponse
from starlette.middleware.gzip import GZipMiddleware

# ``app/main.py`` -> repo root is two levels up.
BASE_DIR = Path(__file__).resolve().parent.parent

# Where the Vite build lands. Overridable so the layout can move without code
# changes (e.g. a different Docker copy target).
CLIENT_DIST = Path(os.environ.get("CLIENT_DIST_DIR", BASE_DIR / "client" / "dist")).resolve()
INDEX_FILE = CLIENT_DIST / "index.html"

# Vite fingerprints filenames under ``assets/`` (e.g. ``index-a1b2c3.js``) so the
# content is guaranteed to change whenever the file does — safe to cache forever.
IMMUTABLE_CACHE = "public, max-age=31536000, immutable"
# index.html is NOT fingerprinted; it must be revalidated so new deploys are
# picked up immediately instead of being served stale from a browser cache.
NO_CACHE = "no-cache"

app = FastAPI(title="fullstack-fastapi-starter")

# Transparently gzip larger responses (JS/CSS bundles, JSON payloads).
app.add_middleware(GZipMiddleware, minimum_size=1024)


# --------------------------------------------------------------------------- #
# API routes
# --------------------------------------------------------------------------- #
api = APIRouter(prefix="/api")


@api.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe used by Railway's healthcheck."""
    return {"status": "ok"}


app.include_router(api)


# --------------------------------------------------------------------------- #
# Static client / SPA fallback
# --------------------------------------------------------------------------- #
@app.get("/{full_path:path}", include_in_schema=False)
async def serve_spa(full_path: str) -> FileResponse:
    """Serve a build asset if it exists, otherwise fall back to ``index.html``.

    This single handler covers three cases:
      * a real file in the build (``/favicon.svg``, ``/assets/index-*.js``, ...)
      * any client-side route (``/cases/123``) -> the SPA shell (``index.html``)
      * unknown ``/api/*`` paths -> a JSON 404 (never the HTML shell)
    """
    # Unknown API paths must not be answered with the HTML shell; return a
    # proper 404 so API clients see JSON, not a 200 page.
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")

    # Serve a real file from the build when the request maps to one. ``resolve``
    # + ``is_relative_to`` blocks path-traversal (``../../etc/passwd``).
    if full_path:
        candidate = (CLIENT_DIST / full_path).resolve()
        if candidate.is_file() and candidate.is_relative_to(CLIENT_DIST):
            cache = IMMUTABLE_CACHE if full_path.startswith("assets/") else NO_CACHE
            return FileResponse(candidate, headers={"Cache-Control": cache})

    # SPA fallback: hand the client its entrypoint for every other path.
    if INDEX_FILE.is_file():
        return FileResponse(INDEX_FILE, headers={"Cache-Control": NO_CACHE})

    # The client hasn't been built. Common in a fresh backend-only dev loop.
    raise HTTPException(
        status_code=503,
        detail="Client build not found. Run `yarn build` in ./client (or `yarn dev` for HMR).",
    )
