# general-agent

A **free & open-source, terminal-only general AI agent** built on the LangChain
[`deepagents`](https://github.com/langchain-ai/deepagents) harness.

- 🧠 **Harness:** `deepagents` (planning, virtual filesystem, subagents)
- ⚡ **Models:** Groq (default `openai/gpt-oss-120b`), OpenRouter, OpenAI, DeepSeek, Ollama — all via `.env`
- 🧰 **Tools:** web search (SearXNG), web scrape (Crawl4AI, headless), date/time, calculator, HTTP/REST, weather, document parser, code sandbox
- 📚 **Skills:** `SKILL.md` procedures the agent loads on demand
- 🐳 **One command:** `bash run.sh "your task"` brings the stack up in Docker and streams the agent's work in your terminal

> Status: under active construction — see `docs/TECHNICAL_REPORT.md` for the build log.

## Quick start

```bash
cp .env.example .env        # then add a GROQ_API_KEY (free, no card)
bash run.sh "Research the biggest AI releases this month and summarize with sources."
```

The default code sandbox is fully local (Docker, no API key). See `.env.example`
for all options (model providers, sandbox backends, ports).

## Project layout

```
src/agent/        # application code (config, models, tools, sandbox, builder, CLI)
src/agent/skills/ # SKILL.md skill folders
docker/           # Dockerfiles + SearXNG config
tests/            # unit + smoke tests
docs/             # technical report
```

## Development

All tests run inside Docker (no host Python needed):

```bash
make test     # run the test suite
make build    # build images
make run      # = bash run.sh
```
