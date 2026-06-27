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
./run.sh                      # macOS/Linux/Git-Bash: starts an interactive chat
```

**On Windows PowerShell**, use the PowerShell launcher instead:
```powershell
Copy-Item .env.example .env   # then add your key
./run.ps1                     # starts an interactive chat
```

> The image is built **only the first time** (a few minutes, once). Every later run
> detects the existing image and starts immediately — no rebuild. Force a rebuild with
> `./run.sh --build` (or `./run.ps1 -Build`) after changing dependencies.

`run.sh` checks Docker, picks a free host port for SearXNG, builds the images, starts the
search service, and drops you into an **interactive chat**. You start the system once and
keep giving it tasks — it remembers the conversation:

```text
You › Find the official Python website and give me the URL.
…agent searches and answers…
You › Now summarize what that site is for.
…agent answers, remembering the previous turn…
You › exit
```

You can also pass a first task on the command line (it runs, then the chat continues):

```bash
./run.sh "Compute the 20th Fibonacci number and plot the sequence."
```

Type `exit` / `quit` (or press Ctrl-D) to leave.

> First run builds the agent image (downloads headless Chromium) — a few minutes, once.
> Later runs start instantly (the build is skipped). **You don't re-run the launcher per
> task** — keep chatting in the same session.

## Where the agent's files go

Anything the agent saves lands in **`general-agent/workspace/`** on your machine:

- Files it writes with its built-in file tools (notes, markdown, data) persist there.
- Files its **code** generates (PDFs, charts, CSVs) also persist there — the launcher
  bind-mounts `./workspace` into the sandbox as its working directory. Tell the agent to
  "save the file" and look in `./workspace/`.

The sandbox still has **no network access**; only this one folder is shared, so generated
files come out while the rest stays isolated.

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
- **First build is slow** — it downloads headless Chromium once. Subsequent runs **skip the
  build** and start immediately; use `--build` / `-Build` only to force a rebuild.
- **Build fails with `parent snapshot … does not exist`** — Docker's build cache got into a
  bad state. Run `docker builder prune -af` and (if it persists) restart Docker Desktop, then
  `./run.sh --build`. Normal runs are unaffected since they reuse the existing image.
- **PowerShell: `./run.sh` does nothing** — that's a bash script; on Windows use `./run.ps1`.

## License

MIT (this project). Note that some bundled services are AGPL (SearXNG) — you self-host them.
