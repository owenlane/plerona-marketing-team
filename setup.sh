#!/usr/bin/env bash
# Plerona Marketing Team setup (Mac / Linux).
# Creates your 4 team chats (Senior Manager, Daily Assistant, Scriptwriter,
# Editor) and opens them in the Claude desktop app.
#
#   bash setup.sh            set up (safe to run again; reuses your chats)
#   bash setup.sh --reset    make 4 fresh chats
#   bash setup.sh --dry-run  show what would happen, change nothing
#
# Needs only Claude Code. Never stops with a raw error.

DRY=0
RESET=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY=1 ;;
    --reset) RESET=1 ;;
    -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Ignoring unknown option: $arg" ;;
  esac
done

# Work from this script's own folder (any path, spaces included).
cd "$(dirname "$0")" || { echo "Couldn't open the team folder. Run: cd <the folder>, then bash setup.sh"; exit 1; }
ROOT="$(pwd)"

# A fresh install puts claude in ~/.local/bin, which an open terminal may not know yet.
export PATH="$HOME/.local/bin:$HOME/.claude/local:/opt/homebrew/bin:/usr/local/bin:$PATH"

# If this runs from inside a Claude chat (/setup), start real top-level chats, not nested ones.
unset CLAUDECODE CLAUDE_CODE_ENTRYPOINT CLAUDE_CODE_SESSION_ID CLAUDE_CODE_CHILD_SESSION \
      CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_PID \
      CLAUDE_CODE_SESSION_ATTENDED CLAUDE_CODE_CHILD_NOTES_DIR 2>/dev/null

say() { printf '%s\n' "$*"; }
dry() { say "[dry-run] $*"; }

say ""
say "Setting up your Plerona Marketing Team..."
if [ "$DRY" = 1 ]; then say "(dry run: nothing will be created, opened or saved)"; fi

if ! command -v claude >/dev/null 2>&1; then
  say ""
  say "Claude Code isn't installed yet. Paste this line, press Enter, then run 'bash setup.sh' again:"
  say "  curl -fsSL https://claude.ai/install.sh | bash"
  exit 1
fi

ROLES="daily-assistant scriptwriter editor senior-manager"   # Senior Manager last = in focus
title() {
  case "$1" in
    senior-manager) echo "Senior Manager" ;;
    daily-assistant) echo "Daily Assistant" ;;
    scriptwriter) echo "Scriptwriter" ;;
    editor) echo "Editor" ;;
  esac
}

SESSIONS="my-team/sessions.json"
CFG="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
ENC="$(printf '%s' "$ROOT" | sed 's/[^A-Za-z0-9]/-/g')"

saved_id() {  # saved_id <role> -> uuid from sessions.json, or empty
  [ -f "$SESSIONS" ] || return 0
  tr -d '\n\r' < "$SESSIONS" | grep -o "\"$1\"[[:space:]]*:[[:space:]]*\"[0-9A-Fa-f-]*\"" \
    | sed 's/.*:[[:space:]]*"\([0-9A-Fa-f-]*\)"/\1/' | head -n 1
}

session_exists() {  # the chat's history file is still on disk
  [ -n "$1" ] || return 1
  [ -f "$CFG/projects/$ENC/$1.jsonl" ] && return 0
  find "$CFG/projects" -maxdepth 2 -name "$1.jsonl" 2>/dev/null | grep -q .
}

new_uuid() {
  local u=""
  if command -v uuidgen >/dev/null 2>&1; then u="$(uuidgen 2>/dev/null)"; fi
  if [ -z "$u" ] && command -v python3 >/dev/null 2>&1; then u="$(python3 -c 'import uuid; print(uuid.uuid4())' 2>/dev/null)"; fi
  if [ -z "$u" ] && command -v python >/dev/null 2>&1; then u="$(python -c 'import uuid; print(uuid.uuid4())' 2>/dev/null)"; fi
  if [ -z "$u" ] && [ -r /proc/sys/kernel/random/uuid ]; then u="$(cat /proc/sys/kernel/random/uuid)"; fi
  printf '%s' "$u" | tr 'A-Z' 'a-z'
}

run_with_timeout() {  # run_with_timeout <seconds> <command...>
  local secs="$1"; shift
  if command -v timeout >/dev/null 2>&1; then timeout "$secs" "$@"; return $?; fi
  "$@" &
  local pid=$!
  ( sleep "$secs"; kill "$pid" 2>/dev/null ) >/dev/null 2>&1 &
  local watcher=$!
  wait "$pid"; local rc=$?
  kill "$watcher" 2>/dev/null
  return $rc
}

# ---- 1. Create (or reuse) the 4 chats -------------------------------------
[ "$DRY" = 1 ] || mkdir -p my-team 2>/dev/null
ID_daily_assistant=""; ID_scriptwriter=""; ID_editor=""; ID_senior_manager=""
FAILED=0
for role in $ROLES; do
  name="$(title "$role")"
  var="ID_$(printf '%s' "$role" | tr '-' '_')"
  id=""
  if [ "$RESET" = 0 ]; then id="$(saved_id "$role")"; fi
  if [ -n "$id" ] && session_exists "$id"; then
    say "  $name chat: already set up (reusing it)"
    eval "$var=\"$id\""
    continue
  fi
  id="$(new_uuid)"
  if [ -z "$id" ]; then
    say "  $name chat: couldn't make an ID on this computer. Skipping."
    FAILED=1; continue
  fi
  if [ "$DRY" = 1 ]; then
    dry "would create the $name chat: claude -p \"/$role\" -n \"$name\" --session-id $id --allowedTools \"Read,Glob,Grep\""
    eval "$var=\"$id\""
    continue
  fi
  say "  Creating your $name chat..."
  out="$(claude -p "/$role" -n "$name" --session-id "$id" --allowedTools "Read,Glob,Grep" </dev/null 2>&1)"
  if [ $? -eq 0 ]; then
    eval "$var=\"$id\""
  else
    say "  $name chat: Claude said: $(printf '%s' "$out" | head -n 1)"
    FAILED=1
  fi
done

if [ "$FAILED" = 1 ]; then
  say ""
  say "Some chats weren't created. Usually this means Claude Code isn't logged in yet:"
  say "  type 'claude', log in, type /exit, then run 'bash setup.sh' again."
fi

# ---- 2. Save sessions.json -------------------------------------------------
JSON="{
  \"senior-manager\": \"$ID_senior_manager\",
  \"daily-assistant\": \"$ID_daily_assistant\",
  \"scriptwriter\": \"$ID_scriptwriter\",
  \"editor\": \"$ID_editor\"
}"
if [ "$DRY" = 1 ]; then
  dry "would save $SESSIONS:"
  say "$JSON"
else
  printf '%s\n' "$JSON" > "$SESSIONS" 2>/dev/null || say "  (Couldn't save $SESSIONS; your chats still work.)"
fi

# ---- 2b. Connect editing apps (never blocks the chats) ---------------------
if [ -f tools/setup_editing.sh ]; then
  if [ "$DRY" = 1 ]; then bash tools/setup_editing.sh --dry-run || true
  else bash tools/setup_editing.sh || true; fi
fi

# ---- 3. Open them in the Claude desktop app --------------------------------
open_desktop() {  # open_desktop <id>; needs a terminal (TTY), so wrap it with `script`
  local id="$1" out
  if [ "$(uname -s 2>/dev/null)" = "Darwin" ]; then
    out="$(run_with_timeout 45 script -q /dev/null claude --desktop --resume "$id" </dev/null 2>&1)"
  elif command -v script >/dev/null 2>&1; then
    out="$(run_with_timeout 45 script -qc "claude --desktop --resume $id" /dev/null </dev/null 2>&1)"
  else
    out="$(run_with_timeout 45 claude --desktop --resume "$id" </dev/null 2>&1)"
  fi
  printf '%s' "$out" | tr -d '\r\004\010' | grep -qi "opening session"
}

OPENED=0
FIRST=1
for role in $ROLES; do
  var="ID_$(printf '%s' "$role" | tr '-' '_')"
  id="$(eval "printf '%s' \"\$$var\"")"
  [ -n "$id" ] || continue
  name="$(title "$role")"
  if [ "$DRY" = 1 ]; then
    dry "would open the $name chat in the Claude app: claude --desktop --resume $id"
    continue
  fi
  if [ "$FIRST" = 0 ]; then sleep 3; fi
  FIRST=0
  if open_desktop "$id"; then
    say "  Opened $name in the Claude app"
    OPENED=$((OPENED + 1))
  else
    say "  Couldn't open $name in the Claude app automatically"
  fi
done

# ---- 4. Tell the user what to do next --------------------------------------
say ""
if [ "$DRY" = 1 ]; then
  say "Dry run finished. Nothing was changed."
  exit 0
fi
if [ -z "$ID_senior_manager" ]; then
  say "Setup isn't finished: the Senior Manager chat wasn't created. Log in to Claude Code (type 'claude'), then run 'bash setup.sh' again."
  exit 0
fi
if [ "$OPENED" -gt 0 ]; then
  say "Done! Your 4 team chats are in the Claude app's sidebar:"
  say "  Senior Manager, Daily Assistant, Scriptwriter, Editor"
  say "Click Senior Manager and say \"Let's go.\""
else
  say "Your 4 team chats are ready, but the Claude app didn't open them."
  say "Open the Claude desktop app (claude.ai/download), go to the Code tab and pick this folder, or open a chat right here:"
  say "  claude --resume \"Senior Manager\""
  say "  (also: \"Daily Assistant\", \"Scriptwriter\", \"Editor\")"
fi
exit 0
