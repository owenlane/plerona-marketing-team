#!/usr/bin/env bash
# Hand a job to one of your team chats so the work shows up in that chat.
#
#   bash tools/ask-agent.sh <role> "<task>" [--dry-run]
#   roles: senior-manager | daily-assistant | scriptwriter | editor
#
# Exit codes: 0 = the chat did the job, 2 = use the fallback (do the job with
# the matching subagent instead), 1 = wrong usage. Never prints a raw error.

DRY=0
ARGS=()
for arg in "$@"; do
  if [ "$arg" = "--dry-run" ]; then DRY=1; else ARGS+=("$arg"); fi
done
ROLE="${ARGS[0]:-}"
TASK="${ARGS[1]:-}"

cd "$(dirname "$0")/.." || { echo "FALLBACK: couldn't open the team folder. Use the $ROLE subagent instead."; exit 2; }

case "$ROLE" in
  senior-manager|daily-assistant|scriptwriter|editor) ;;
  *) echo "Usage: bash tools/ask-agent.sh <senior-manager|daily-assistant|scriptwriter|editor> \"<task>\" [--dry-run]"; exit 1 ;;
esac
if [ -z "$TASK" ]; then
  echo "Usage: bash tools/ask-agent.sh $ROLE \"<task>\" [--dry-run]"; exit 1
fi
case "$TASK" in
  "Message from your Senior Manager:"*|"Message from your"*) ;;
  *) TASK="Message from your Senior Manager: $TASK" ;;
esac

export PATH="$HOME/.local/bin:$HOME/.claude/local:/opt/homebrew/bin:/usr/local/bin:$PATH"
unset CLAUDECODE CLAUDE_CODE_ENTRYPOINT CLAUDE_CODE_SESSION_ID CLAUDE_CODE_CHILD_SESSION \
      CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_PID \
      CLAUDE_CODE_SESSION_ATTENDED CLAUDE_CODE_CHILD_NOTES_DIR 2>/dev/null

SESSIONS="my-team/sessions.json"
if [ ! -f "$SESSIONS" ]; then
  echo "FALLBACK: $SESSIONS not found (setup.sh hasn't run). Use the $ROLE subagent instead."
  exit 2
fi
ID="$(tr -d '\n\r' < "$SESSIONS" | grep -o "\"$ROLE\"[[:space:]]*:[[:space:]]*\"[0-9A-Fa-f-]*\"" \
      | sed 's/.*:[[:space:]]*"\([0-9A-Fa-f-]*\)"/\1/' | head -n 1)"
if [ -z "$ID" ]; then
  echo "FALLBACK: no $ROLE chat saved in $SESSIONS. Use the $ROLE subagent instead."
  exit 2
fi
if ! command -v claude >/dev/null 2>&1; then
  echo "FALLBACK: the claude command isn't available here. Use the $ROLE subagent instead."
  exit 2
fi

TOOLS="Read,Write,Edit,Glob,Grep,Bash(python3 tools/*),Bash(python tools/*),Bash(mkdir:*),Bash(ls:*),Bash(ffmpeg:*),Bash(ffprobe:*)"
if [ "$DRY" = 1 ]; then
  echo "[dry-run] would send this to the $ROLE chat (session $ID):"
  echo "  claude -p \"$TASK\" --resume $ID --permission-mode acceptEdits --allowedTools \"$TOOLS\""
  exit 0
fi

echo "Sending the job to your $ROLE chat (this can take a few minutes)..."
claude -p "$TASK" --resume "$ID" --permission-mode acceptEdits --allowedTools "$TOOLS" </dev/null 2>&1
RC=$?
if [ $RC -ne 0 ]; then
  echo "FALLBACK: the $ROLE chat didn't finish (code $RC). Use the $ROLE subagent instead, and check which files already exist first."
  exit 2
fi
exit 0
