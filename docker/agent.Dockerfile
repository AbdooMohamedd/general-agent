# Agent application image: Python + deps + headless Chromium (Crawl4AI) + Docker CLI.
FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Docker CLI only (lets the local sandbox spawn sibling containers via the
# mounted docker socket — we do NOT run a daemon in here).
COPY --from=docker:cli /usr/local/bin/docker /usr/local/bin/docker

# Install Python dependencies first (better layer caching).
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install .

# Install the headless Chromium that Crawl4AI drives (+ its OS libraries).
RUN python -m playwright install --with-deps chromium

# Skill folder + workspace are mounted at runtime; create mount points.
RUN mkdir -p /app/workspace

ENTRYPOINT ["python", "-m", "agent.main"]
