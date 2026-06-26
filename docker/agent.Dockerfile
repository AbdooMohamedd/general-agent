# Agent application image: Python + deps + headless Chromium (Crawl4AI) + Docker CLI.
#
# Layer order is deliberate: heavy dependency + Chromium layers are built BEFORE
# the application code is copied, so editing the source only rebuilds the last
# cheap layer (no multi-minute Chromium re-download on every code change).
FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src

WORKDIR /app

# Docker CLI only (lets the local sandbox spawn sibling containers via the
# mounted docker socket — we do NOT run a daemon in here).
COPY --from=docker:cli /usr/local/bin/docker /usr/local/bin/docker

# 1) Install dependencies using only pyproject + a stub package + a placeholder
#    README. Editing the real README must NOT bust this heavy layer, so we do
#    not copy it here. Cached until pyproject.toml changes.
COPY pyproject.toml ./
RUN echo "placeholder" > README.md
COPY src/agent/__init__.py ./src/agent/__init__.py
RUN pip install .

# 2) Install the headless Chromium that Crawl4AI drives (+ OS libraries).
#    Cached until the line above changes.
RUN python -m playwright install --with-deps chromium

# 3) Copy the real application code + README last (cheap, frequent-change layers).
#    PYTHONPATH=/app/src makes this source authoritative over the stub install.
COPY src ./src
COPY README.md ./README.md
RUN mkdir -p /app/workspace

ENTRYPOINT ["python", "-m", "agent.main"]
