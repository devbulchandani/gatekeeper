# --- dashboard build -------------------------------------------------------
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN corepack enable && pnpm install --frozen-lockfile
COPY frontend/ ./
RUN pnpm run build

# --- application -----------------------------------------------------------
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    GATEKEEPER_HOME=/data \
    GATEKEEPER_WEB_DIST=/app/frontend/dist

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates docker.io \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . /app
RUN pip install .

COPY --from=web /web/dist /app/frontend/dist

VOLUME ["/data"]
EXPOSE 8000

CMD ["gatekeeper", "dashboard", "--host", "0.0.0.0", "--port", "8000"]
