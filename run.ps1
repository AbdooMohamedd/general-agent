# One command to run the agent on Windows / PowerShell.
#   ./run.ps1                 # start an interactive chat (builds only if needed)
#   ./run.ps1 "your task"     # run a first task, then keep chatting
#   ./run.ps1 -Build          # force an image rebuild
#
# (POSIX/macOS/Linux users: use ./run.sh instead.)
[CmdletBinding()]
param(
    [switch] $Build,
    [Parameter(ValueFromRemainingArguments = $true)] [string[]] $TaskArgs
)

# NOTE: we deliberately do NOT set $ErrorActionPreference='Stop' — native docker
# commands write progress/warnings to stderr, which under 'Stop' would be turned
# into terminating errors. We check $LASTEXITCODE explicitly instead.
Set-Location -Path $PSScriptRoot

function Info($m) { Write-Host $m -ForegroundColor Cyan }
function Warn($m) { Write-Host $m -ForegroundColor Yellow }
function Fail($m) { Write-Host $m -ForegroundColor Red; exit 1 }

function Image-Exists($name) {
    docker image inspect $name 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}

# --- 1. Docker present? ------------------------------------------------------
docker info 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { Fail "Docker is not running. Start Docker Desktop and try again." }

# --- 2. Ensure .env exists ---------------------------------------------------
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Warn "Created .env from .env.example - add a model API key (e.g. GROQ_API_KEY)."
}

# --- 3. Warn if no model key is configured -----------------------------------
$envText = Get-Content .env -Raw
$provider = ([regex]::Match($envText, '(?m)^MODEL_PROVIDER=(.*)$').Groups[1].Value).Trim()
if (-not $provider) { $provider = 'groq' }
if ($provider -ne 'ollama') {
    $hasKey = $false
    foreach ($k in 'GROQ_API_KEY', 'OPENROUTER_API_KEY', 'OPENAI_API_KEY', 'DEEPSEEK_API_KEY') {
        if (([regex]::Match($envText, "(?m)^$k=(.*)$").Groups[1].Value).Trim()) { $hasKey = $true }
    }
    if (-not $hasKey) {
        Warn "No model API key set in .env. The agent cannot run an LLM."
        Warn "Get a free Groq key at https://console.groq.com/ and set GROQ_API_KEY in .env."
    }
}

# --- 4. Pick a free host port for SearXNG ------------------------------------
function Test-PortFree([int]$p) {
    try {
        $l = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $p)
        $l.Start(); $l.Stop(); return $true
    } catch { return $false }
}
$start = [int](([regex]::Match($envText, '(?m)^SEARXNG_PORT=(.*)$').Groups[1].Value).Trim())
if (-not $start) { $start = 8080 }
$port = $start
while (-not (Test-PortFree $port)) { $port++ }
$env:SEARXNG_PORT = "$port"
if (-not $env:SANDBOX_IMAGE) { $env:SANDBOX_IMAGE = 'general-agent-sandbox:latest' }

# Host path of the workspace, so the sandbox can persist generated files to it.
$workspace = Join-Path $PSScriptRoot 'workspace'
New-Item -ItemType Directory -Force -Path $workspace | Out-Null
$env:HOST_WORKSPACE_DIR = $workspace
Info "SearXNG will be published on host port $port."
Info "Files the agent saves will appear in .\workspace"

# --- 5. Build images only when needed ----------------------------------------
$needBuild = $Build -or (-not (Image-Exists $env:SANDBOX_IMAGE)) -or (-not (Image-Exists 'general-agent:latest'))
if ($needBuild) {
    Info "Building images (first time or -Build) - this can take several minutes once..."
    docker build -q -f docker/sandbox.Dockerfile -t $env:SANDBOX_IMAGE . | Out-Null
    if ($LASTEXITCODE -ne 0) { Fail "Sandbox image build failed." }
    docker compose build agent
    if ($LASTEXITCODE -ne 0) { Fail "Agent image build failed." }
} else {
    Info "Using existing images (run './run.ps1 -Build' to rebuild)."
}

# --- 6. Start SearXNG (background) -------------------------------------------
Info "Starting SearXNG..."
docker compose up -d searxng | Out-Null

# --- 7. Run the agent CLI (foreground, interactive) --------------------------
Info "Launching the agent. (Type 'exit' to quit.)`n"
# --no-deps: SearXNG is already up (step 6); avoids docker printing container
# status to stderr (which PowerShell would surface as a red NativeCommandError).
if ($TaskArgs) { docker compose run --rm --no-deps agent @TaskArgs }
else { docker compose run --rm --no-deps agent }
