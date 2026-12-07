# Hand a job to one of your team chats so the work shows up in that chat (Windows).
#
#   powershell -ExecutionPolicy Bypass -File tools/ask-agent.ps1 <role> "<task>" [-DryRun]
#   roles: senior-manager | daily-assistant | scriptwriter | editor
#
# Exit codes: 0 = the chat did the job, 2 = use the fallback (do the job with
# the matching subagent instead), 1 = wrong usage.
param(
    [string]$Role = "",
    [string]$Task = "",
    [switch]$DryRun
)
$ErrorActionPreference = "Continue"
# Also accept --dry-run anywhere
foreach ($a in $args) { if ($a -eq "--dry-run") { $DryRun = $true } }
if ($Task -eq "--dry-run") { $Task = ""; $DryRun = $true }

$Roles = @("senior-manager", "daily-assistant", "scriptwriter", "editor")
if ($Roles -notcontains $Role) {
    Write-Output 'Usage: powershell -ExecutionPolicy Bypass -File tools/ask-agent.ps1 <senior-manager|daily-assistant|scriptwriter|editor> "<task>" [-DryRun]'
    exit 1
}
if ([string]::IsNullOrWhiteSpace($Task)) {
    Write-Output "Usage: powershell -ExecutionPolicy Bypass -File tools/ask-agent.ps1 $Role `"<task>`" [-DryRun]"
    exit 1
}
if (-not $Task.StartsWith("Message from your")) { $Task = "Message from your Senior Manager: $Task" }

try { Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot) } catch {
    Write-Output "FALLBACK: couldn't open the team folder. Use the $Role subagent instead."; exit 2
}
foreach ($v in @("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION",
                 "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_PID",
                 "CLAUDE_CODE_SESSION_ATTENDED", "CLAUDE_CODE_CHILD_NOTES_DIR")) {
    Remove-Item "Env:$v" -ErrorAction SilentlyContinue
}
$localBin = Join-Path $HOME ".local\bin"
if (Test-Path $localBin) { $env:PATH = "$localBin;$env:PATH" }

$sessions = "my-team\sessions.json"
if (-not (Test-Path $sessions)) {
    Write-Output "FALLBACK: $sessions not found (setup hasn't run). Use the $Role subagent instead."; exit 2
}
$id = ""
try { $id = [string]((Get-Content -Raw $sessions | ConvertFrom-Json).$Role) } catch { $id = "" }
if ([string]::IsNullOrWhiteSpace($id)) {
    Write-Output "FALLBACK: no $Role chat saved in $sessions. Use the $Role subagent instead."; exit 2
}
if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
    Write-Output "FALLBACK: the claude command isn't available here. Use the $Role subagent instead."; exit 2
}

$tools = "Read,Write,Edit,Glob,Grep,Bash(python3 tools/*),Bash(python tools/*),Bash(mkdir:*),Bash(ls:*),Bash(ffmpeg:*),Bash(ffprobe:*)"
if ($DryRun) {
    Write-Output "[dry-run] would send this to the $Role chat (session $id):"
    Write-Output "  claude -p `"$Task`" --resume $id --permission-mode acceptEdits --allowedTools `"$tools`""
    exit 0
}

Write-Output "Sending the job to your $Role chat (this can take a few minutes)..."
& claude -p $Task --resume $id --permission-mode acceptEdits --allowedTools $tools 2>&1 | ForEach-Object { "$_" }
$rc = $LASTEXITCODE
if ($rc -ne 0) {
    Write-Output "FALLBACK: the $Role chat didn't finish (code $rc). Use the $Role subagent instead, and check which files already exist first."
    exit 2
}
exit 0
