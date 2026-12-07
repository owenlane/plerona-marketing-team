# Plerona Marketing Team setup (Windows).
# Creates your 4 team chats (Senior Manager, Daily Assistant, Scriptwriter,
# Editor) and opens them in the Claude desktop app.
#
#   powershell -ExecutionPolicy Bypass -File setup.ps1            set up (safe to run again)
#   powershell -ExecutionPolicy Bypass -File setup.ps1 -Reset     make 4 fresh chats
#   powershell -ExecutionPolicy Bypass -File setup.ps1 -DryRun    show what would happen, change nothing
param(
    [switch]$DryRun,
    [switch]$Reset
)
$ErrorActionPreference = "Continue"
foreach ($a in $args) {
    if ($a -eq "--dry-run") { $DryRun = $true }
    elseif ($a -eq "--reset") { $Reset = $true }
}

function Say([string]$m) { Write-Output $m }
function Dry([string]$m) { Write-Output "[dry-run] $m" }

# Work from this script's own folder (any path, spaces included).
try { Set-Location -LiteralPath $PSScriptRoot } catch {
    Say "Couldn't open the team folder. Open PowerShell in the folder and run setup.ps1 again."; exit 1
}

# A fresh install puts claude in %USERPROFILE%\.local\bin, which an open window may not know yet.
$localBin = Join-Path $HOME ".local\bin"
if (Test-Path $localBin) { $env:PATH = "$localBin;$env:PATH" }

# If this runs from inside a Claude chat (/setup), start real top-level chats, not nested ones.
foreach ($v in @("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION",
                 "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_PID",
                 "CLAUDE_CODE_SESSION_ATTENDED", "CLAUDE_CODE_CHILD_NOTES_DIR")) {
    Remove-Item "Env:$v" -ErrorAction SilentlyContinue
}

Say ""
Say "Setting up your Plerona Marketing Team..."
if ($DryRun) { Say "(dry run: nothing will be created, opened or saved)" }

$claudeCmd = Get-Command claude -ErrorAction SilentlyContinue
if (-not $claudeCmd) {
    Say ""
    Say "Claude Code isn't installed yet. Paste this line, press Enter, then run setup again:"
    Say "  irm https://claude.ai/install.ps1 | iex"
    exit 1
}

# Senior Manager last, so it's the chat in focus.
$Roles = @("daily-assistant", "scriptwriter", "editor", "senior-manager")
$Titles = @{ "senior-manager" = "Senior Manager"; "daily-assistant" = "Daily Assistant";
             "scriptwriter" = "Scriptwriter"; "editor" = "Editor" }

$sessionsFile = Join-Path "my-team" "sessions.json"
$cfg = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HOME ".claude" }
$enc = ((Get-Location).Path) -replace '[^A-Za-z0-9]', '-'

$saved = $null
if ((-not $Reset) -and (Test-Path $sessionsFile)) {
    try { $saved = Get-Content -Raw $sessionsFile | ConvertFrom-Json } catch { $saved = $null }
}

function Test-Session([string]$id) {
    if ([string]::IsNullOrWhiteSpace($id)) { return $false }
    if (Test-Path (Join-Path (Join-Path (Join-Path $cfg "projects") $enc) "$id.jsonl")) { return $true }
    $projects = Join-Path $cfg "projects"
    if (-not (Test-Path $projects)) { return $false }
    $hit = Get-ChildItem -Path $projects -Filter "$id.jsonl" -Recurse -Depth 1 -ErrorAction SilentlyContinue | Select-Object -First 1
    return [bool]$hit
}

# ---- 1. Create (or reuse) the 4 chats -------------------------------------
if (-not (Test-Path "my-team")) { New-Item -ItemType Directory -Path "my-team" -Force | Out-Null }
$ids = @{}
$failed = $false
foreach ($role in $Roles) {
    $name = $Titles[$role]
    $id = ""
    if ($saved) { $id = [string]$saved.$role }
    if ((-not $Reset) -and (Test-Session $id)) {
        Say "  $name chat: already set up (reusing it)"
        $ids[$role] = $id
        continue
    }
    $id = [guid]::NewGuid().ToString().ToLower()
    if ($DryRun) {
        Dry "would create the $name chat: claude -p `"/$role`" -n `"$name`" --session-id $id --allowedTools `"Read,Glob,Grep`""
        $ids[$role] = $id
        continue
    }
    Say "  Creating your $name chat..."
    $out = & claude -p "/$role" -n $name --session-id $id --allowedTools "Read,Glob,Grep" 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) {
        $ids[$role] = $id
    } else {
        $first = ($out -split "`n" | Select-Object -First 1)
        Say "  $name chat: Claude said: $first"
        $failed = $true
    }
}

if ($failed) {
    Say ""
    Say "Some chats weren't created. Usually this means Claude Code isn't logged in yet:"
    Say "  type 'claude', log in, type /exit, then run setup again."
}

# ---- 2. Save sessions.json -------------------------------------------------
$obj = [ordered]@{}
foreach ($r in @("senior-manager", "daily-assistant", "scriptwriter", "editor")) {
    $obj[$r] = if ($ids.ContainsKey($r)) { $ids[$r] } else { "" }
}
$json = $obj | ConvertTo-Json
if ($DryRun) {
    Dry "would save ${sessionsFile}:"
    Say $json
} else {
    try { [System.IO.File]::WriteAllText((Join-Path (Get-Location).Path $sessionsFile), $json) }
    catch { Say "  (Couldn't save $sessionsFile; your chats still work.)" }
}

# ---- 2b. Connect editing apps (never blocks the chats) ---------------------
if (Test-Path "tools\setup_editing.ps1") {
    try {
        if ($DryRun) { & powershell -ExecutionPolicy Bypass -File "tools\setup_editing.ps1" -DryRun }
        else { & powershell -ExecutionPolicy Bypass -File "tools\setup_editing.ps1" }
    } catch { Say "  (Skipped connecting editing apps; run tools\setup_editing.ps1 later.)" }
}

# ---- 3. Open them in the Claude desktop app --------------------------------
function Open-Desktop([string]$id) {
    try {
        $src = $claudeCmd.Source
        if ($src -match '\.(cmd|bat)$') {
            $exe = "cmd.exe"; $argList = "/c `"`"$src`" --desktop --resume $id`""
        } elseif ($src -match '\.ps1$') {
            $exe = "powershell.exe"; $argList = "-ExecutionPolicy Bypass -File `"$src`" --desktop --resume $id"
        } else {
            $exe = $src; $argList = "--desktop --resume $id"
        }
        $tmp = [System.IO.Path]::GetTempFileName()
        $p = Start-Process -FilePath $exe -ArgumentList $argList -NoNewWindow -PassThru -RedirectStandardOutput $tmp
        if (-not $p.WaitForExit(45000)) { try { $p.Kill() } catch {} }
        $text = Get-Content -Raw $tmp -ErrorAction SilentlyContinue
        Remove-Item $tmp -ErrorAction SilentlyContinue
        return ($text -match "(?i)opening session")
    } catch { return $false }
}

$opened = 0
$first = $true
foreach ($role in $Roles) {
    if (-not $ids.ContainsKey($role)) { continue }
    $id = $ids[$role]; $name = $Titles[$role]
    if ($DryRun) { Dry "would open the $name chat in the Claude app: claude --desktop --resume $id"; continue }
    if (-not $first) { Start-Sleep -Seconds 3 }
    $first = $false
    if (Open-Desktop $id) { Say "  Opened $name in the Claude app"; $opened++ }
    else { Say "  Couldn't open $name in the Claude app automatically" }
}

# ---- 4. Tell the user what to do next --------------------------------------
Say ""
if ($DryRun) { Say "Dry run finished. Nothing was changed."; exit 0 }
if (-not $ids.ContainsKey("senior-manager")) {
    Say "Setup isn't finished: the Senior Manager chat wasn't created. Log in to Claude Code (type 'claude'), then run setup again."
    exit 0
}
if ($opened -gt 0) {
    Say "Done! Your 4 team chats are in the Claude app's sidebar:"
    Say "  Senior Manager, Daily Assistant, Scriptwriter, Editor"
    Say "Click Senior Manager and say `"Let's go.`""
} else {
    Say "Your 4 team chats are ready, but the Claude app didn't open them."
    Say "Open the Claude desktop app (claude.ai/download), go to the Code tab and pick this folder, or open a chat right here:"
    Say "  claude --resume `"Senior Manager`""
    Say "  (also: `"Daily Assistant`", `"Scriptwriter`", `"Editor`")"
}
exit 0
