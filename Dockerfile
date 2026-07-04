# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------- #
# Stage 1 — build the React client with Node/Vite.
# ---------------------------------------------------------------------------- #
FROM node:22-slim AS client
WORKDIR /client

# Install deps first (cached until the lockfile changes).
COPY client/package.json client/yarn.lock ./
RUN yarn install --frozen-lockfile

# Build the static bundle -> /client/dist
COPY client/ ./
RUN yarn build

# ---------------------------------------------------------------------------- #
# Stage 2 — Python runtime that serves the API and the built client.
# ---------------------------------------------------------------------------- #
FROM python:3.11-slim AS runtime

# Bring in the uv binary (pinned for reproducible builds).
COPY --from=ghcr.io/astral-sh/uv:0.5.9 /uv /uvx /bin/

# Byte-compile installed packages for faster cold starts; copy (don't symlink)
# so the venv is self-contained inside the image layer. Put the venv on PATH so
# `uvicorn` runs directly (no `uv run` resolution at container start).
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Install Python deps first (cached until pyproject.toml / uv.lock change).
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Application code + the client build from stage 1.
COPY app ./app
COPY --from=client /client/dist ./client/dist

EXPOSE 8000

# Railway injects $PORT at runtime; `sh -c` guarantees it is expanded (an exec
# array would pass the literal string "$PORT" and crash uvicorn). Falls back to
# 8000 for local `docker run`.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
