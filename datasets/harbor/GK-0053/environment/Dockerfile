# Gatekeeper task environment: https://github.com/pallets/click @ b2e30a175449cfda909ee4fbf4a29a6a071cad53
FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates less \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /testbed

# The task starts from the recorded commit; nothing from the solution is present here.
RUN git clone --quiet https://github.com/pallets/click.git /testbed \
    && git -C /testbed checkout --quiet b2e30a175449cfda909ee4fbf4a29a6a071cad53

# Same dependency install the auditor used for this repository (test extras + editable install).
RUN pip install --no-cache-dir pytest ruff tox tox-uv || true
RUN pip install --no-cache-dir -e . || true
# Pin the exact test toolchain the task was certified with (pytest 8.x, as in the auditor image):
# click's own extras pull pytest 9, whose new deprecation warnings are errors under its config.
RUN pip install --no-cache-dir "pytest>=8,<9" "pytest-json-report>=1.5,<2" "pytest-timeout>=2.3,<3"

RUN mkdir -p /logs/verifier
