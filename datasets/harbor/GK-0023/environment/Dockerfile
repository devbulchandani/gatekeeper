# Gatekeeper task environment: https://github.com/python-humanize/humanize @ 8faaddc54607624e0acf3bce59f85b400969db24
FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates less \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /testbed

# The task starts from the recorded commit; nothing from the solution is present here.
RUN git clone --quiet https://github.com/python-humanize/humanize.git /testbed \
    && git -C /testbed checkout --quiet 8faaddc54607624e0acf3bce59f85b400969db24

# Same dependency install the auditor used for this repository (test extras + editable install).
RUN pip install --no-cache-dir -r requirements-mypy.txt || true
RUN pip install --no-cache-dir freezegun 'pytest>=9' pytest-benchmark pytest-codspeed pytest-cov || true
RUN pip install --no-cache-dir -e . || true
RUN pip install --no-cache-dir pytest-json-report

RUN mkdir -p /logs/verifier
