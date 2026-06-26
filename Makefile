# Convenience wrappers. All real work happens in Docker (no host Python needed).
.PHONY: run build test test-smoke down clean

# Run the agent: `make run TASK="your task"` or just `make run` (interactive).
run:
	bash run.sh "$(TASK)"

# Build both images.
build:
	docker build -f docker/sandbox.Dockerfile -t general-agent-sandbox:latest .
	docker compose build agent

# Run the unit test suite inside the agent image.
test:
	docker run --rm --entrypoint sh \
	  -v "$(CURDIR)":/app -w /app -e PYTHONPATH=/app/src \
	  general-agent:latest \
	  -c "pip install -q pytest pytest-asyncio && pytest tests/ -m 'not smoke'"

# Run tests including live smoke tests (needs services/socket).
test-smoke:
	docker run --rm --entrypoint sh \
	  -v "$(CURDIR)":/app -w /app -e PYTHONPATH=/app/src \
	  -v /var/run/docker.sock:/var/run/docker.sock \
	  general-agent:latest \
	  -c "pip install -q pytest pytest-asyncio && pytest tests/"

# Stop background services.
down:
	docker compose down

clean: down
	-docker rmi general-agent:latest general-agent-sandbox:latest
