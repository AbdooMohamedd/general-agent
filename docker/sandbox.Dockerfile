# Sandbox image: the throwaway environment the local sandbox executes code in.
# Kept small but with the common data/science libs an agent typically needs.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

RUN pip install --no-cache-dir \
    numpy \
    pandas \
    matplotlib \
    sympy \
    requests

# Run as a non-root user; the container is started with --network none,
# --read-only and resource caps by the LocalDockerSandbox backend.
RUN useradd --create-home --uid 10001 sandboxer
USER sandboxer
WORKDIR /home/sandboxer
