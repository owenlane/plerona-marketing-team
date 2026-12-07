#!/usr/bin/env bash
# ONE ADOBE APP AT A TIME. Usage: adobe-switch.sh <premiere|aftereffects|photoshop|none|status> [--dry-run]
# - Quits the other Adobe apps gracefully (never force-kills) and waits until they're gone.
# - If an app has unsaved work or a dialog open, it stays running: we STOP and say so
#   (exit 2 = Claude Code blocks the tool call and shows the message).
# - Opens the needed app and waits until it is running and its plugin answers.
# - Used as a PreToolUse hook on mcp__premiere-pro__*, mcp__aftereffects__*, mcp__photoshop__*
#   (written to .claude/settings.local.json by tools/setup_editing.sh, Mac only).
# - Not a Mac, or unknown setup: does nothing (exit 0). `status` is read-only.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
target="${1:-status}"
DRY=0; [ "${2:-}" = "--dry-run" ] || [ "${1:-}" = "--dry-run" ] && DRY=1
[ "$target" = "--dry-run" ] && target="${2:-status}"
[ "$(uname -s 2>/dev/null)" = "Darwin" ] || exit 0
QUIT_WAIT=${QUIT_WAIT:-60}
READY_WAIT=${READY_WAIT:-150}
BRIDGE_DIR="${PREMIERE_TEMP_DIR:-/tmp/premiere-mcp-bridge}"

say() { echo "[adobe-switch] $*" >&2; }
fail() { say "$*"; exit 2; }

app_path() {  # newest installed year of each app
  local best="" p
  case "$1" in
    premiere)     for p in /Applications/Adobe\ Premiere\ Pro\ 20*/Adobe\ Premiere\ Pro\ 20*.app; do [ -d "$p" ] && best="$p"; done ;;
    aftereffects) for p in /Applications/Adobe\ After\ Effects\ 20*/Adobe\ After\ Effects\ 20*.app; do [ -d "$p" ] && best="$p"; done ;;
    photoshop)    for p in /Applications/Adobe\ Photoshop\ 20*/Adobe\ Photoshop\ 20*.app; do [ -d "$p" ] && best="$p"; done ;;
  esac
  printf '%s' "$best"
}
app_name() { local p; p="$(app_path "$1")"; [ -n "$p" ] && basename "$p" .app; }
running() { local n; n="$(app_name "$1")"; [ -n "$n" ] && pgrep -f "$n.app/Contents/MacOS/" >/dev/null 2>&1; }
APPS="premiere aftereffects photoshop"

if [ "$target" = "status" ]; then
  for a in $APPS; do
    n="$(app_name "$a")"
    if [ -z "$n" ]; then echo "$a: not installed"
    elif running "$a"; then echo "$a: running ($n)"
    else echo "$a: closed ($n)"; fi
  done
  exit 0
fi
case "$target" in premiere|aftereffects|photoshop|none) ;; *) fail "unknown app '$target' (use premiere|aftereffects|photoshop|none|status)";; esac
if [ "$target" != none ] && [ -z "$(app_name "$target")" ]; then
  say "$target isn't installed on this Mac; nothing to switch."; exit 0
fi

others=""
for a in $APPS; do [ "$a" != "$target" ] && running "$a" && others="$others $a"; done
if [ "$target" != none ] && running "$target" && [ -z "$others" ]; then exit 0; fi  # fast path

if [ "$DRY" = 1 ]; then
  for a in $others; do say "[dry-run] would ask $(app_name "$a") to quit (gracefully)"; done
  [ "$target" != none ] && ! running "$target" && say "[dry-run] would open $(app_name "$target") and wait for its plugin"
  exit 0
fi

LOCK="${TMPDIR:-/tmp}/plerona-adobe-switch.lock"; waited=0
while ! mkdir "$LOCK" 2>/dev/null; do
  [ -n "$(find "$LOCK" -maxdepth 0 -mmin +10 2>/dev/null)" ] && rmdir "$LOCK" 2>/dev/null
  sleep 1; waited=$((waited + 1)); [ $waited -gt 300 ] && fail "another app switch seems stuck (lock $LOCK)"
done
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

for a in $others; do
  say "quitting $(app_name "$a") (only one Adobe app runs at a time)"
  osascript -e 'with timeout of 15 seconds' -e "tell application \"$(app_name "$a")\" to quit" -e 'end timeout' >/dev/null 2>&1
done
for a in $others; do
  i=0; while [ $i -lt "$QUIT_WAIT" ] && running "$a"; do sleep 1; i=$((i + 1)); done
  running "$a" && fail "$(app_name "$a") did NOT quit: it has unsaved work or a dialog open. Save and close it yourself (Cmd+S, then Cmd+Q), then try again. I never force-quit apps."
  say "$(app_name "$a") is closed"
done
[ "$target" = none ] && exit 0

if ! running "$target"; then
  say "opening $(app_name "$target")"
  open -a "$(app_path "$target")" || fail "couldn't open $(app_name "$target")"
  i=0; while [ $i -lt 60 ] && ! running "$target"; do sleep 1; i=$((i + 1)); done
  running "$target" || fail "$(app_name "$target") didn't start"
fi

ready() {
  case "$1" in
    premiere) python3 - "$BRIDGE_DIR/bridge-heartbeat.json" <<'PY' 2>/dev/null
import json, sys, time
try:
    d = json.load(open(sys.argv[1]))
    sys.exit(0 if time.time() * 1000 - d["t"] < 8000 and d.get("started") else 1)
except Exception:
    sys.exit(1)
PY
    ;;
    aftereffects) if command -v mcp-aftereffects >/dev/null 2>&1; then mcp-aftereffects instances 2>/dev/null | grep -q '^live'; else running aftereffects; fi ;;
    photoshop) osascript -e 'with timeout of 8 seconds' -e "tell application \"$(app_name photoshop)\" to get version" -e 'end timeout' >/dev/null 2>&1 ;;
  esac
}
i=0
while [ $i -lt "$READY_WAIT" ]; do
  ready "$target" && { say "$(app_name "$target") is the only Adobe app open and ready"; exit 0; }
  sleep 2; i=$((i + 2))
done
case "$target" in
  premiere) fail "Premiere opened but its bridge isn't answering. In Premiere: Window > Extensions > MCP Bridge (CEP) > Start Bridge, then try again." ;;
  aftereffects) fail "After Effects opened but isn't answering. Close any pop-up in it, and check Preferences > Scripting & Expressions > 'Allow Scripts to Write Files and Access Network' is on." ;;
  *) fail "$(app_name "$target") opened but isn't answering. Close any pop-up in it, then try again." ;;
esac
