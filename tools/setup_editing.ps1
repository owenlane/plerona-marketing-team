# Connect your editing apps (Premiere Pro, After Effects, Photoshop) to your Editor (Windows).
# Called by setup.ps1 after your team chats exist; safe to run again anytime:
#   powershell -ExecutionPolicy Bypass -File tools/setup_editing.ps1 [-Yes] [-DryRun]
# Writes .mcp.json and .claude/settings.local.json for THIS computer (gitignored). Never opens an app.
param([switch]$DryRun, [switch]$Yes)
$ErrorActionPreference = "Continue"
foreach ($a in $args) { if ($a -eq "--dry-run") { $DryRun = $true } elseif ($a -eq "--yes") { $Yes = $true } }
try { Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot) } catch { exit 0 }
function Say([string]$m) { Write-Output $m }

Say ""
Say "Connecting your editing apps to your Editor..."
# Every editing app: record what's installed and which ones the Editor prepares work for (no installs).
$pyr = (Get-Command python3 -ErrorAction SilentlyContinue).Source
if (-not $pyr) { $pyr = (Get-Command python -ErrorAction SilentlyContinue).Source }
if ($pyr) {
    $recArgs = @("tools/record_editing_apps.py")
    if ($DryRun) { $recArgs += "--dry-run" }
    if ($Yes) { $recArgs += "--yes" }
    try { & $pyr @recArgs } catch {}
}
$pf = @($env:ProgramFiles, $env:ProgramW6432) | Where-Object { $_ } | Select-Object -Unique
function Newest([string]$folder, [string]$exe) {
    $hits = foreach ($p in $pf) { Get-ChildItem -Path (Join-Path $p "Adobe") -Directory -Filter $folder -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName $exe } | Where-Object { Test-Path $_ } }
    $hits | Sort-Object | Select-Object -Last 1
}
$pr = Newest "Adobe Premiere Pro 20*" "Adobe Premiere Pro.exe"
$ae = Newest "Adobe After Effects 20*" "Support Files\AfterFX.exe"
$ps = Newest "Adobe Photoshop 20*" "Photoshop.exe"
Say ("  Premiere Pro:   " + $(if ($pr) { "found" } else { "not found" }))
Say ("  After Effects:  " + $(if ($ae) { "found" } else { "not found" }))
Say ("  Photoshop:      " + $(if ($ps) { "found" } else { "not found" }))
if (-not ($pr -or $ae -or $ps)) { Say "  No Adobe apps found. Your Editor will use ffmpeg or step-by-step instructions."; exit 0 }

$node = (Get-Command node -ErrorAction SilentlyContinue).Source
$npm = (Get-Command npm -ErrorAction SilentlyContinue).Source
if (-not $node -or -not $npm) { Say "  The plugins need Node.js (free). Install it from nodejs.org, then run setup again."; exit 0 }
$root = (& npm root -g 2>$null | Out-String).Trim()

function Install-Pkg([string]$label, [string]$pkg, [string]$js) {
    if (Test-Path $js) { Say "  $label plugin: installed"; return $true }
    if ($DryRun) { Say "  [dry-run] would offer to install the $label plugin: npm install -g $pkg"; return $false }
    $ans = ""
    if ($Yes) { $ans = "y" } elseif ([Environment]::UserInteractive -and -not [Console]::IsInputRedirected) {
        $ans = Read-Host "  Connect $label to your Editor? (installs a free plugin) [y/N]" }
    if ($ans -match '^(y|yes)$') {
        & npm install -g $pkg *> $null
        if (Test-Path $js) { Say "  $label plugin: installed"; return $true }
        Say "  Couldn't install it automatically. Try: npm install -g $pkg  (in an elevated PowerShell window)"; return $false
    }
    Say "  Skipped $label. To connect it later: powershell -ExecutionPolicy Bypass -File tools/setup_editing.ps1"; return $false
}

$py = (Get-Command python3 -ErrorAction SilentlyContinue).Source
if (-not $py) { $py = (Get-Command python -ErrorAction SilentlyContinue).Source }
if (-not $py) { Say "  Python is needed to save these settings. Your Editor will use step-by-step instructions."; exit 0 }
$cfgArgs = @("tools/write_mcp_config.py", "--node", $node)
if ($pr -and (Install-Pkg "Premiere Pro" "adobe-premiere-pro-mcp" (Join-Path $root "adobe-premiere-pro-mcp\dist\cli.js"))) {
    $cfgArgs += @("--premiere", (Join-Path $root "adobe-premiere-pro-mcp\dist\cli.js"), "--premiere-temp", (Join-Path $env:TEMP "premiere-mcp-bridge")) }
if ($ae -and (Install-Pkg "After Effects" "@kumoproductions/mcp-aftereffects" (Join-Path $root "@kumoproductions\mcp-aftereffects\dist\index.js"))) {
    $cfgArgs += @("--aftereffects", (Join-Path $root "@kumoproductions\mcp-aftereffects\dist\index.js"), "--ae-exe", $ae) }
if ($ps -and (Install-Pkg "Photoshop" "photoshop-mcp" (Join-Path $root "photoshop-mcp\index.mjs"))) {
    $cfgArgs += @("--photoshop", (Join-Path $root "photoshop-mcp\index.mjs")) }
if ($DryRun) { $cfgArgs += "--dry-run" }
& $py @cfgArgs | ForEach-Object { "  $_" }
Say "  On Windows, keep only one Adobe app open at a time while your Editor works."
exit 0
