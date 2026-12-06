# --- dashboard build -------------------------------------------------------
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN corepack enable && pnpm install --frozen-lockfile
COPY frontend/ ./
RUN pnpm run build

# --- docker CLI ------------------------------------------------------------
# The factory runs repository code in sibling containers, so the app needs a Docker *client* that
# talks to the mounted host socket. Debian's docker.io package no longer ships the client
# (/usr/bin/docker is absent in trixie), so the static CLI from the official image is copied in.
FROM docker:cli AS dockercli

# --- application -----------------------------------------------------------
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    GATEKEEPER_HOME=/data \
    GATEKEEPER_WEB_DIST=/app/frontend/dist

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=dockercli /usr/local/bin/docker /usr/local/bin/docker

WORKDIR /app
COPY . /app
RUN pip install .

COPY --from=web /web/dist /app/frontend/dist

VOLUME ["/data"]
EXPOSE 8000

CMD ["gatekeeper", "dashboard", "--host", "0.0.0.0", "--port", "8000"]
