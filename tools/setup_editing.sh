#!/usr/bin/env bash
# Connect your editing apps to your Editor: records Final Cut Pro, DaVinci Resolve, CapCut,
# iMovie, Shotcut, Kdenlive and Avid, and connects Premiere Pro, After Effects, Photoshop (plugins).
# Mac. Called by setup.sh after your team chats exist; safe to run again anytime:
#
#   bash tools/setup_editing.sh            detect apps, offer to install the free plugins, write settings
#   bash tools/setup_editing.sh --yes      install missing plugins without asking
#   bash tools/setup_editing.sh --dry-run  show what would happen, change nothing
#
# Writes .mcp.json and .claude/settings.local.json for THIS computer (gitignored,
# never committed). Never opens an app. Never stops with a raw error.

DRY=0; YES=0
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --yes|-y) YES=1 ;;
    -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  esac
done
cd "$(dirname "$0")/.." || exit 0
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
say() { printf '%s\n' "$*"; }

say ""
say "Connecting your editing apps to your Editor..."
# Every editing app (Final Cut Pro, DaVinci Resolve, CapCut, iMovie, Shotcut, Kdenlive, Avid, Adobe):
# record what's installed and which ones the Editor should prepare work for. Nothing is installed here.
PYREC="$(command -v python3 2>/dev/null || command -v python 2>/dev/null)"
if [ -n "$PYREC" ]; then
  RECARGS=()
  [ "$DRY" = 1 ] && RECARGS+=(--dry-run)
  [ "$YES" = 1 ] && RECARGS+=(--yes)
  "$PYREC" tools/record_editing_apps.py ${RECARGS[@]+"${RECARGS[@]}"} || true
fi

if [ "$(uname -s 2>/dev/null)" != "Darwin" ]; then
  say "  Adobe plugin control is set up on Mac here (Windows: setup.ps1). Your Editor will use timelines,"
  say "  packs, ffmpeg or step-by-step instructions for your apps."
  exit 0
fi

newest_app() {  # newest_app "<folder pattern>" "<app pattern>" -> full path of the newest year's .app
  local best="" d p
  for d in /Applications/* "$HOME"/Applications/*; do
    [ -d "$d" ] || continue
    case "$(basename "$d")" in
      $1) for p in "$d"/*.app; do case "$(basename "$p")" in $2) best="$p" ;; esac; done ;;
    esac
  done
  printf '%s' "$best"
}
PR_APP="$(newest_app 'Adobe Premiere Pro 20*' 'Adobe Premiere Pro 20*.app')"
AE_APP="$(newest_app 'Adobe After Effects 20*' 'Adobe After Effects 20*.app')"
PS_APP="$(newest_app 'Adobe Photoshop 20*' 'Adobe Photoshop 20*.app')"
show() { if [ -n "$2" ]; then say "  $1 found ($(basename "$2" .app))"; else say "  $1 not found"; fi; }
show "Premiere Pro:  " "$PR_APP"
show "After Effects: " "$AE_APP"
show "Photoshop:     " "$PS_APP"
if [ -z "$PR_APP$AE_APP$PS_APP" ]; then
  say "  No Adobe apps found. Your Editor will use ffmpeg or step-by-step instructions."
  exit 0
fi

NODE="$(command -v node 2>/dev/null)"
NPM="$(command -v npm 2>/dev/null)"
if [ -z "$NODE" ] || [ -z "$NPM" ]; then
  say "  The plugins need Node.js (free). Install it from nodejs.org, then run: bash tools/setup_editing.sh"
  exit 0
fi
ROOT_G="$("$NPM" root -g 2>/dev/null)"
say "  Node.js:        found ($("$NODE" -v 2>/dev/null))"

PR_PKG="adobe-premiere-pro-mcp";            PR_JS="$ROOT_G/adobe-premiere-pro-mcp/dist/cli.js"
AE_PKG="@kumoproductions/mcp-aftereffects"; AE_JS="$ROOT_G/@kumoproductions/mcp-aftereffects/dist/index.js"
PS_PKG="photoshop-mcp";                     PS_JS="$ROOT_G/photoshop-mcp/index.mjs"

install_pkg() {  # install_pkg <label> <package> <entry file>
  local label="$1" pkg="$2" js="$3" ans=""
  [ -f "$js" ] && { say "  $label plugin: installed"; return 0; }
  if [ "$DRY" = 1 ]; then say "  [dry-run] would offer to install the $label plugin: npm install -g $pkg"; return 1; fi
  if [ "$YES" = 1 ]; then ans="y"
  elif [ -t 0 ]; then
    printf '  Connect %s to your Editor? (installs a free plugin) [y/N] ' "$label"
    read -r -t 60 ans || ans=""
  fi
  case "$ans" in
    y|Y|yes|YES|Yes)
      say "  Installing the $label plugin..."
      if "$NPM" install -g "$pkg" >/dev/null 2>&1 && [ -f "$js" ]; then
        say "  $label plugin: installed"; return 0
      fi
      say "  Couldn't install it automatically. Try: sudo npm install -g $pkg   then: bash tools/setup_editing.sh"
      return 1 ;;
    *)
      say "  Skipped $label. To connect it later: bash tools/setup_editing.sh"
      return 1 ;;
  esac
}

ARGS=(--node "$NODE")
if [ -n "$PR_APP" ] && install_pkg "Premiere Pro" "$PR_PKG" "$PR_JS"; then
  ARGS+=(--premiere "$PR_JS" --premiere-temp "/tmp/premiere-mcp-bridge")
  CEP="$HOME/Library/Application Support/Adobe/CEP/extensions/MCPBridgeCEP"
  if [ ! -d "$CEP" ]; then
    if [ "$DRY" = 1 ]; then say "  [dry-run] would install the Premiere MCP Bridge panel"
    elif [ -d "$ROOT_G/$PR_PKG/cep-plugin" ]; then
      mkdir -p "$CEP" && cp -R "$ROOT_G/$PR_PKG/cep-plugin/." "$CEP/" 2>/dev/null
      for v in 11 12 13; do defaults write "com.adobe.CSXS.$v" PlayerDebugMode 1 2>/dev/null; done
      say "  Installed the Premiere MCP Bridge panel (one-time steps in the README)"
    fi
  fi
fi
if [ -n "$AE_APP" ] && install_pkg "After Effects" "$AE_PKG" "$AE_JS"; then
  ARGS+=(--aftereffects "$AE_JS" --ae-exe "$AE_APP")
fi
if [ -n "$PS_APP" ] && install_pkg "Photoshop" "$PS_PKG" "$PS_JS"; then
  ARGS+=(--photoshop "$PS_JS")
fi
ARGS+=(--hooks)
[ "$DRY" = 1 ] && ARGS+=(--dry-run)

PY="$(command -v python3 2>/dev/null || command -v python 2>/dev/null)"
if [ -z "$PY" ]; then
  say "  Python is needed to save these settings. Your Editor will use step-by-step instructions."
  exit 0
fi
"$PY" tools/write_mcp_config.py "${ARGS[@]}" | sed 's/^/  /'
[ "$DRY" = 1 ] || say "  Done. Your Editor can now drive your Adobe apps (one at a time)."
exit 0
