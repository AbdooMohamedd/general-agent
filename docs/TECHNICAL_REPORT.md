# Technical Report — Free & Open-Source General AI Agent

## 1. Project Summary

We are building a **terminal-only, general-purpose AI agent** entirely from free and
open-source components. It can plan, search the web, read pages, do math, call APIs,
fetch weather, parse documents, and write & run code in an isolated sandbox — then
report a final answer. It is designed so anyone can run it with **one command**.

The agent is built on the LangChain **`deepagents`** harness (planning + virtual
filesystem + subagents), uses free model providers (**Groq** by default, plus
OpenRouter / OpenAI / DeepSeek / Ollama), and self-hosted tools (SearXNG for search,
Crawl4AI for headless scraping, a local Docker sandbox for code execution).

## 2. Goal

- **Free & open-source** end to end; default path needs only one free model key.
- **Terminal-only** — no UI. Stream the agent's work live, then print the final answer.
- **One command** to install deps, bring up services (Docker), and start using it.
- **Strict isolation / extensibility:** system prompt in its own file; every tool in
  its own file behind a registry; pluggable model & sandbox backends. Adding a tool or
  swapping a provider must not touch unrelated code.
- **Tested at every phase**, with a git commit per phase and this running report.

## 3. Build Plan (phases)

| Phase | Deliverable |
|---|---|
| 0 | Scaffold repo, tooling, skeletons |
| 1 | Config (`pydantic-settings`) + adaptive ports |
| 2 | Model provider factory (5 providers, default Groq) |
| 3 | Tool registry + offline tools (datetime, calculator, http, weather, doc parser) |
| 4 | Web search (SearXNG) |
| 5 | Web scrape (Crawl4AI, headless) |
| 6 | Code sandbox (local Docker default; Daytona / Beam optional) |
| 7 | System prompt + agent builder |
| 8 | Skills (`SKILL.md` pack) |
| 9 | CLI with live streaming |
| 10 | Docker Compose + one-command `run.sh` + port probing |
| 11 | Finalize: docs + full end-to-end validation |

### Environment notes
- Host has **no Python**; **Docker is available**. All tests therefore run inside
  containers (`make test`), consistent with the Docker-first design.
- Full LLM inference requires a model API key (e.g. `GROQ_API_KEY`), which is a manual
  user step; everything else is validated automatically.

---

# Build Log

> One entry is appended after each phase is implemented, tested, and committed.

## Phase 0 — Scaffold  (pending commit)
**Done:** Created `general-agent/` repo skeleton — `pyproject.toml` (deps + dev tools +
pytest/ruff config), `.gitignore`, `README.md`, this report, and the full package tree
(`src/agent/{tools,sandbox,prompts,skills}`, `tests/`, `docker/`).
**Tests:** `pytest` collects cleanly (no tests yet → exit 5 / 0 collected).
**Issues & fixes:** Host has no Python interpreter → decided to run the test suite inside
a Docker `python:3.12-slim` base image with the source mounted (matches Docker-first design).
**Updates to plan:** none.

## Phase 1 — Config & ports  (committed c08026b)
**Done:** `config.py` — a typed `pydantic-settings` `Settings` object (single source of truth
for model provider/keys, sandbox backend, services, ports) with helpers `api_key_for()` and
`allowlist_hosts()`. `ports.py` — `is_port_free()` / `find_free_port()` for adaptive port
selection (plus a tiny CLI entrypoint `run.sh` will call). Documented `.env.example`. Added
`.gitattributes` to keep `run.sh` LF-safe across Windows.
**Tests:** `tests/test_ports.py` (5) + `tests/test_config.py` (5) → **10 passed** in a
`python:3.12-slim` container with `pydantic-settings`+`pytest`.
**Issues & fixes:** `pytest-asyncio` not present in the minimal test env emits a harmless
"Unknown config option: asyncio_mode" warning; resolved later when the full image is built.
**Updates to plan:** none.

## Phase 2 — Model factory  (pending commit)
**Done:** `models.py` — `build_model(settings, provider?, model_name?)` returns a LangChain
chat model for the configured provider; provider SDKs imported lazily via `_load_chat_class`.
Providers: groq (default `openai/gpt-oss-120b`), openrouter (sets OpenAI-compatible
`base_url`), openai, deepseek, ollama (no key). Validates the key exists
(`MissingApiKeyError`) and supports a `build_fallback_model()` for the optional fallback
provider.
**Tests:** `tests/test_models.py` (8) — patches `_load_chat_class` with a fake to assert the
right class + kwargs per provider, missing-key error, and fallback wiring → **8 passed**.
**Issues & fixes:** none. (Lazy imports mean tests don't need the real provider SDKs.)
**Updates to plan:** none.

## Phase 3 — Tool registry + offline tools  (pending commit)
**Done:** `tools/registry.py` — `@register_tool` factory pattern + `build_tools()` /
`get_tools()` with graceful skip on `ToolUnavailable`; adding a tool is a one-file change.
Five offline tools, each isolated in its own module: `datetime_tool` (real clock, IANA tz),
`calculator` (numexpr fast path + sympy symbolic), `http_request` (generic REST with host
allowlist + SSRF guard blocking localhost/private/metadata IPs), `weather` (Open-Meteo, no
key), `document_parser` (MarkItDown → markdown; self-disables if dep missing). Heavy/optional
imports are inside factories so module import stays cheap.
**Tests:** 42 passed (registry, calculator, datetime, http allow/SSRF logic, doc parser on
real txt/csv).
**Issues & fixes:** Calculator returned wrong results for two inputs — (1) `solve(...)` yields
a Python `list` (no `free_symbols`) → handle list/tuple results; (2) garbage text like
"this is not math" was coerced to a boolean by **both** numexpr (`array(True)`) and sympy
(Python `bool`) → reject boolean dtype in the numeric path and `bool`/`BooleanAtom` in the
symbolic path, returning a clear error. All green after the fix.
**Updates to plan:** none.

## Phase 4 — Web search (SearXNG)  (pending commit)
**Done:** `tools/web_search.py` calling a self-hosted SearXNG JSON API (`/search?format=json`)
with a pure `_format_results()` helper (title/URL/snippet, truncation, top-N).
`docker/searxng/settings.yml` enables the JSON format (`use_default_settings: true`) so the
API is consumable. Registered `smoke` pytest marker.
**Tests:** `test_web_search.py` (3 unit) + `smoke/test_searxng_smoke.py` (1 live). Validated
**live**: started `searxng/searxng:latest` on a Docker network with our settings, waited for
readiness, and the tool returned real results → **4 passed**.
**Issues & fixes:** none. SearXNG needs a few seconds to become ready; the smoke test pings
first and skips cleanly if the service is unreachable.
**Updates to plan:** none.

## Phase 5 — Web scrape (Crawl4AI, headless)  (pending commit)
**Done:** `tools/web_scrape.py` — `read_url` drives a **headless** Chromium via Crawl4AI
(`BrowserConfig(headless=True)`) and returns clean markdown; `_run_async` safely runs the
async crawl whether or not an event loop is active (worker thread when one is), and
`_extract_markdown` normalizes the markdown field across Crawl4AI versions. Self-disables via
`ToolUnavailable` if crawl4ai is missing. Authored `docker/agent.Dockerfile`: python:3.12-slim
+ `pip install .` + `playwright install --with-deps chromium` + Docker CLI (copied from
`docker:cli`, for the local sandbox).
**Tests:** built `general-agent:latest` (validates the **entire** dependency set resolves:
deepagents, 5 providers, crawl4ai, daytona, markitdown, chromium). `test_web_scrape.py` (5
unit incl. async-loop offload) + `smoke/test_crawl4ai_smoke.py` (live) → scraped example.com
headlessly and got "Example Domain". Full suite in the image: **51 passed, 1 skipped**
(SearXNG smoke skipped — not running this pass).
**Issues & fixes:** Image build ~8.5 min (chromium + heavy deps) — acceptable, one-time. A
harmless `pydub`/ffmpeg warning comes from `markitdown[all]` audio support.
**Updates to plan:** none.

## Phase 6 — Code sandbox (local Docker default; Daytona/Beam optional)  (pending commit)
**Done:** `sandbox/base.py` (`SandboxBackend` ABC + `ExecResult` + `SandboxUnavailable`),
`sandbox/local_docker.py` (default; throwaway container per call with `--network none`,
`--read-only`, tmpfs, memory/cpu/pids caps, stdin-fed code so nothing touches the host, hard
timeout + force-kill), `sandbox/daytona_backend.py` and `sandbox/beam_backend.py` (optional,
key-gated). `sandbox/__init__.py: get_sandbox()` selects by `SANDBOX_BACKEND`.
`tools/code_sandbox.py` exposes `run_python` + `run_shell`, always registered, graceful error
if a backend can't init. `docker/sandbox.Dockerfile` — small non-root image with
numpy/pandas/matplotlib/sympy/requests.
**Tests:** unit (ExecResult formatting, selector error paths, key-gating) + **live** smoke from
the agent image with the docker socket mounted: computed `6*7=42`, captured a `ValueError`, and
confirmed **network isolation** (outbound socket → `NETWORK_BLOCKED`). Full suite: **60 passed,
1 skipped**.
**Issues & fixes:** Daytona/Beam can't be fully exercised without a key/account, so they are
validated at the import + key-gating level only (raise `SandboxUnavailable` cleanly); the
no-key local Docker path is fully validated and is the default. As decided in planning, this
is why local Docker (not Daytona/Beam) is the default backend.
**Updates to plan:** none.

## Phase 7 — System prompt + builder  (pending commit)
**Done:** `prompts/system_prompt.md` — a focused, general-purpose prompt covering understand →
plan → use-capabilities → verify → report, plus an explicit security/guardrails section. It
tells the agent to *discover and use whatever tools/skills it has* and hardcodes **no** tool
or skill names. `builder.py` — `build_agent()` wires model + tools + skills + workspace backend
+ prompt into `create_deep_agent` (deepagents resolved to 0.6.12; `model` accepts our
`BaseChatModel` object, `skills` takes folder paths). `load_system_prompt()` / `_skill_paths()`
are factored out for reuse/testing.
**Tests:** `test_builder.py` (4) — prompt loads & is focused, prompt contains **no** hardcoded
capability names (guards the "no hardcoded tools" requirement), agent compiles end-to-end with
a dummy key, empty-skills path → none. **4 passed**.
**Issues & fixes:** deepagents warned that `FilesystemBackend(virtual_mode=False)` lets the
agent escape `root_dir` via `..`/absolute paths → set `virtual_mode=True` to confine the
agent's file tools to the workspace (guardrail).
**Updates to plan:** none.

## Phase 8 — Skills  (pending commit)
**Done:** Authored four `SKILL.md` skill folders under `src/agent/skills/`:
`deep-research`, `data-analysis`, `web-summarize`, `fact-check`. Each has valid frontmatter
(`name` matching its folder + a trigger-rich `description`) and a step-by-step procedure with a
quality bar. Procedures reference capabilities *generically* (search, read pages, run code) so
they stay portable and don't hardcode tool function names.
**Tests:** `test_skills.py` (3) validates all four are present, discovered by `_skill_paths()`,
and well-formed (name==folder, description present, non-trivial body). `build_agent` now
constructs **with the 4 skills loaded** — deepagents parses each `SKILL.md` at build time, so a
malformed skill would fail construction. **7 passed** (skills + builder).
**Issues & fixes:** none.
**Updates to plan:** none.

## Phase 9 — CLI with live streaming  (pending commit)
**Done:** `main.py` — terminal entrypoint. Reads the task from argv or an interactive prompt,
builds the agent, and uses `agent.stream(..., stream_mode="updates")` to render work live with
`rich`: plan/tool calls (`🔧 name args`), tool results (`→ name result`), assistant narration
(`🤖 …`), then a panelled **Final Answer** (markdown). Handles missing key (exit 2), Ctrl-C
(130), and agent errors (1) gracefully.
**Tests:** `test_cli.py` (6) — `_truncate`, `_render_update` (final-answer capture, tool-call vs
final distinction, tool messages), and the full streaming loop driven by a **mock agent** (no
key needed) → returns 0 and prints the final answer; missing-key path → 2. Also ran the **real**
`python -m agent.main "…"` entrypoint with no key: it built the agent and exited 2 with a clear
config message (confirms end-to-end wiring; only live inference needs a key). **6 passed.**
**Issues & fixes:** none.
**Updates to plan:** none.

## Phase 10 — Docker Compose + one-command run.sh + port probing  (pending commit)
**Done:** `docker-compose.yml` (SearXNG service + interactive agent service; agent reaches
SearXNG over the internal network so the host port is purely cosmetic; mounts workspace +
docker socket). `run.sh` — the single command: checks Docker, seeds `.env`, warns on missing
key, finds a free host port via bash `/dev/tcp`, builds both images, starts SearXNG, and runs
the agent CLI. `Makefile` (`run`/`build`/`test`/`test-smoke`/`down`/`clean`).
**Tests/validation:** `bash -n run.sh` OK; port-finder picked 8082 when 8080/8081 busy;
`docker compose config` valid; **full one-command wiring executed end-to-end** — agent
container built, loaded `.env`, joined the SearXNG network, mounted the socket, and reached the
clean exit-2 config path. Unit suite **70 passed** (5 smoke deselected).
**Issues & fixes:** (1) **Docker layer caching** — a source edit was invalidating the
`pip install`/Chromium layers, forcing a ~8-min rebuild every time. Reordered `agent.Dockerfile`
to install deps + Chromium from project metadata + a stub package *before* copying app code;
code-change rebuild dropped from ~8 min to **1.5 s**. (2) **Empty `.env` values** — copying
`.env.example` verbatim left `FALLBACK_PROVIDER=` (empty string), which failed the optional
`Literal` field and crashed startup. Added a `field_validator(mode="before")` that maps blank
strings to `None`, with a regression test. After the fix the default `.env` runs cleanly.
**Updates to plan:** none.

## Phase 11 — Finalize  (pending commit)
**Done:** Comprehensive README (quick start, architecture, `.env` configuration, provider &
sandbox switching, tool table, skills, **extending**, dev/testing, troubleshooting). Improved
the tool registry to **auto-discover** every module in `agent/tools/` (removed the hardcoded
`_BUILTIN_MODULES` list) so adding a tool is genuinely drop-in — one new file, no other edits.
Rebuilt the packaged agent image so its baked code matches the source.
**Tests:** strengthened the registry integration test to assert **all nine** tools are
auto-discovered. Ran the **entire suite including every live smoke test together** (SearXNG +
Crawl4AI + local sandbox, on one Docker network with the socket): **75 passed**. Non-smoke
suite: **70 passed**.
**Issues & fixes:** Editing `README.md` busted the dependency/Chromium cache layer (README was
`COPY`'d there because `pyproject` references it), forcing a full rebuild. Fixed the Dockerfile
to install deps with a *placeholder* README and copy the real one in the late cheap layer — now
doc edits never trigger a heavy rebuild.
**Updates to plan:** none.

---

# Validation Summary

| Area | How it was validated | Result |
|---|---|---|
| Config & ports | unit tests | ✅ |
| Model factory (5 providers) | unit tests (patched loader) | ✅ |
| Offline tools (datetime/calc/http/weather/docs) | unit tests | ✅ |
| Web search | **live** SearXNG query | ✅ |
| Web scrape | **live** headless Crawl4AI of example.com | ✅ |
| Code sandbox | **live** exec + error capture + network-isolation proof | ✅ |
| Agent assembly | builds end-to-end; prompt has no hardcoded capability names | ✅ |
| Skills | 4 well-formed `SKILL.md`, discovered; agent builds with them | ✅ |
| CLI streaming | mock-agent stream loop + real entrypoint | ✅ |
| One-command Docker | full compose wiring run end-to-end | ✅ |
| Tool extensibility | auto-discovery test (drop-in) | ✅ |
| **Full suite incl. all smoke** | one combined run | **75 passed** |

**Not auto-validated (requires user-supplied credentials):**
- A **live LLM run** (needs a model API key, e.g. `GROQ_API_KEY`). All wiring up to the model
  call is validated; the agent reaches a clean config-error when no key is set.
- **Daytona/Beam** sandboxes (need an account/token) — validated at the import + key-gating
  level; the default local Docker sandbox is fully validated.

## Post-finalize enhancement — fallback model wiring
The `FALLBACK_PROVIDER` / `FALLBACK_MODEL` settings existed but were **not wired** into the
running agent (top-level `model.with_fallbacks(...)` breaks deepagents' tool-binding —
confirmed: `create_deep_agent` errors on a `RunnableWithFallbacks`). Implemented real failover
at the run level instead: `build_agent(..., use_fallback=True)` builds on the fallback
provider, and `main.run()` retries the task once on it if the primary model errors. Added two
CLI tests (failover succeeds; no-fallback returns error). Suite: **72 passed**. Note: the
fallback provider needs its own API key set (e.g. `OPENAI_API_KEY` for `FALLBACK_PROVIDER=openai`).

## Post-finalize enhancement — interactive chat session
Changed the CLI from one task per `run.sh` invocation to a **persistent interactive chat**:
you launch once and keep giving tasks in the same terminal session. Implementation:
`main.chat()` builds the agent **once** with an in-memory LangGraph checkpointer + a fixed
`thread_id`, then loops on `console.input` (exit on `exit`/`quit`/Ctrl-D); a CLI arg, if given,
is treated as the first task and the chat continues after. The streaming + fallback logic was
factored into a shared `_answer()` used by both the loop and the one-shot `run()`. Skills are
now provisioned correctly (see fix below).

**Validated live** (real Groq `openai/gpt-oss-120b`, SearXNG up): a two-turn session —
turn 1 *"find the official Python website"* → searched and answered `https://www.python.org`;
turn 2 *"what was that URL, from memory, no tools"* → answered correctly **without** a tool
call, proving cross-turn memory. Unit suite **77 passed** (+5: 3 chat-loop, 2 skill-provision).

**Issue & fix (skills not loading):** the live run surfaced that skills never actually loaded —
deepagents reads skills as **backend paths**, but we passed host-absolute paths, which the
`virtual_mode=True` workspace backend rejected (`path_not_found`). The construction test had
only checked the files existed, not that they loaded. Fixed by mirroring the bundled skills
into `<workspace>/skills` at build time and passing the backend path `/skills`; added tests
asserting provisioning. Skills now load with no errors.

## Post-finalize enhancement — Windows launcher + build-only-when-needed
A user on Windows PowerShell hit two pain points: `./run.sh` doesn't execute (it's a bash
script), and every launch rebuilt the image (~minutes), once even corrupting the BuildKit
cache (`parent snapshot … does not exist` on export).

Fixes:
- **`run.ps1`** — a native PowerShell launcher mirroring `run.sh` (Docker check, `.env` seed,
  free-port pick via `TcpListener`, start SearXNG, run the chat). Avoids the PowerShell 5.1
  pitfall where `$ErrorActionPreference='Stop'` turns a native command's stderr (Docker's
  `DOCKER_INSECURE_NO_IPTABLES_RAW` warning) into a fatal error — it checks `$LASTEXITCODE`
  instead. This had caused a false "Docker is not running".
- **Build only when needed** — both launchers now skip the build entirely if the
  `general-agent` / sandbox images already exist; first run builds once (~minutes), every later
  run starts immediately. `--build` / `-Build` forces a rebuild. This also sidesteps the cache
  corruption, since normal runs no longer rebuild.

**Validated:** `run.ps1` parses cleanly; live PowerShell run printed "Using existing images"
(build skipped) and launched the agent with no false Docker error.

## Post-finalize enhancement — persist generated files to the host
A user asked how to get files the agent creates onto their machine (a generated PDF was
written to `/tmp` inside the ephemeral sandbox and lost). Two surfaces clarified/fixed:
- The agent's **built-in file tools** already persisted to `./workspace` (bind-mounted) — just
  not obvious.
- The **code sandbox** had no host mount, so code-generated files (PDFs, charts) were
  discarded. Fixed by bind-mounting the host workspace into the sandbox at `/workspace`
  (its working directory), writable even with the read-only root, while keeping
  `--network none`. Wired a `HOST_WORKSPACE_DIR` (absolute host path) through
  `docker-compose.yml` + `run.sh`/`run.ps1`; `local_docker` adds `-v $HOST_WORKSPACE_DIR:/workspace`.
  The `run_python` tool description now tells the model that files saved to the working
  directory persist (appended at runtime, not hardcoded).

**Validated:** unit tests assert the mount/workdir are added only when configured and that
network isolation is preserved (**79 passed**). Live end-to-end: the real sandbox wrote
`report.txt` and it appeared on the host at `workspace/report.txt` with correct contents.
Also confirmed Docker Desktop accepts the Windows host path for the bind mount.

## Running it live (manual step)
1. `cp .env.example .env` and set `GROQ_API_KEY` (free, no card: https://console.groq.com/).
2. `./run.sh` (macOS/Linux/Git-Bash) or `./run.ps1` (Windows) — first run builds once, then the
   interactive chat starts; later runs skip the build. Type tasks; `exit` to leave.
