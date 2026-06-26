# general-agent

A **free & open-source, terminal-only general AI agent** built on the LangChain
[`deepagents`](https://github.com/langchain-ai/deepagents) harness. You give it a task in
your terminal, watch it plan and work live, and get a final answer. Everything runs in
Docker; the default path needs only **one free API key**.

- 🧠 **Harness:** `deepagents` — planning (`write_todos`), virtual filesystem, subagents
- ⚡ **Models:** Groq (default `openai/gpt-oss-120b`), OpenRouter, OpenAI, DeepSeek, Ollama — switch via `.env`
- 🧰 **Tools:** web search (SearXNG), page reader (Crawl4AI, headless), date/time, calculator, HTTP/REST, weather, document parser, code sandbox
- 📚 **Skills:** `SKILL.md` procedures the agent loads on demand
- 🐳 **One command:** `./run.sh "your task"` builds the stack and streams the work in your terminal

---

## Prerequisites

- **Docker** (Desktop or Engine) running. That's it — no host Python needed.
- A **free model API key** for live use. Get a Groq key (no credit card) at
  <https://console.groq.com/>. (Or use OpenRouter / OpenAI / DeepSeek / Ollama — see below.)

## Quick start

```bash
cp .env.example .env          # then put your key in, e.g. GROQ_API_KEY=gsk_...
./run.sh "Research the biggest open-source LLM releases this month and summarize with sources."
```

`run.sh` checks Docker, picks a free host port for SearXNG, builds the images, starts the
search service, and runs the agent attached to your terminal. Examples:

```bash
./run.sh "Compute the 20th Fibonacci number and plot the sequence."
./run.sh "What's the weather in Cairo and Tokyo right now?"
./run.sh                      # no argument → type the task at the prompt
```

> First run builds the agent image (downloads headless Chromium) — a few minutes, once.
> Later runs are instant.

## How it works

```
                ┌───────────────────────────┐
   your task →  │  deepagents (LangGraph)    │  → final answer
                │  plan · files · subagents  │
                └────────────┬──────────────┘
                             │ tools + skills
   ┌──────────┬──────────────┼───────────────┬──────────────┐
   ▼          ▼              ▼               ▼              ▼
 SearXNG   Crawl4AI      code sandbox     weather/http   datetime/
 (search)  (headless)    (local Docker)   /doc parser    calculator
                             │
                  model API (Groq / OpenRouter / OpenAI / DeepSeek / Ollama)
```

The agent talks to SearXNG over the internal Docker network; the local sandbox runs each
code snippet in a throwaway, network-isolated container. Only the model API call leaves
your machine.

## Configuration (`.env`)

All behavior is controlled by `.env` (see `.env.example` for the full, commented list).

### Switch model provider
```env
MODEL_PROVIDER=groq            # groq | openrouter | openai | deepseek | ollama
MODEL_NAME=openai/gpt-oss-120b
GROQ_API_KEY=...               # set the key matching your provider
```
- **OpenRouter:** `MODEL_PROVIDER=openrouter`, `MODEL_NAME=openai/gpt-oss-20b`, `OPENROUTER_API_KEY=...`
- **DeepSeek:** `MODEL_PROVIDER=deepseek`, `MODEL_NAME=deepseek-chat`, `DEEPSEEK_API_KEY=...`
- **Ollama (fully offline, no key):** `MODEL_PROVIDER=ollama`, `MODEL_NAME=llama3.2`, run Ollama on your host.

### Switch code sandbox
```env
SANDBOX_BACKEND=local_docker   # local_docker (default, no key) | daytona | beam
```
- **local_docker** (default): isolated throwaway container, no account, fully local.
- **daytona**: set `DAYTONA_API_KEY` (free tier, no card) — cloud sandboxes.
- **beam**: set `BEAM_TOKEN` — optional, best-effort.

## Tools

| Tool | Backed by | Needs a key? |
|---|---|---|
| Web search | SearXNG | No |
| Page reader (scrape) | Crawl4AI (headless Chromium) | No |
| Date / time | stdlib | No |
| Calculator | SymPy + numexpr | No |
| HTTP / REST | httpx (+ allowlist & SSRF guard) | No |
| Weather | Open-Meteo | No |
| Document parser | MarkItDown | No |
| Code sandbox | local Docker / Daytona / Beam | No (default) |

Plus deepagents built-ins: planning, virtual filesystem (long-term memory via `AGENTS.md`),
and subagents.

## Skills

Skills are `SKILL.md` procedures the agent discovers and loads only when relevant. Bundled:
`deep-research`, `data-analysis`, `web-summarize`, `fact-check` (in `src/agent/skills/`).

## Extending

The project is built so additions don't touch unrelated code:

- **Add a tool:** drop a module in `src/agent/tools/` that defines a factory decorated with
  `@register_tool` returning a LangChain tool. It is auto-discovered — nothing else changes.
- **Add a skill:** create `src/agent/skills/<name>/SKILL.md` with `name` + `description`
  frontmatter and a procedure. It's auto-discovered.
- **Add a model provider / sandbox backend:** extend `models.py` / add a `SandboxBackend` in
  `src/agent/sandbox/`. Selection stays env-driven.

## Development & testing

No host Python required — tests run in the agent image:

```bash
make build        # build agent + sandbox images
make test         # unit tests (skips live smoke)
make test-smoke   # includes live smoke tests (needs Docker socket / services)
make down         # stop background services
```

## Troubleshooting

- **"No API key configured"** — set the key for your `MODEL_PROVIDER` in `.env`.
- **Port already in use** — `run.sh` auto-selects the next free host port for SearXNG.
- **Sandbox errors** — ensure Docker is running; the agent needs the docker socket mounted
  (the compose file does this).
- **First build is slow** — it downloads headless Chromium once; subsequent builds are cached.

## License

MIT (this project). Note that some bundled services are AGPL (SearXNG) — you self-host them.
