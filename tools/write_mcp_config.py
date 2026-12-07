#!/usr/bin/env python3
"""Merge editing-app MCP servers into .mcp.json and .claude/settings.local.json.

Called by tools/setup_editing.sh / .ps1. Standard library only. Merges, never
clobbers: other servers, settings and hooks the user already has are kept.

    python3 tools/write_mcp_config.py --node <node path> [--dry-run]
        [--premiere <cli.js>] [--premiere-temp <dir>]
        [--aftereffects <index.js> --ae-exe <After Effects .app/.exe>]
        [--photoshop <index.mjs>] [--hooks]
"""
import json
import os
import sys

HOOK_APPS = {"premiere-pro": "premiere", "aftereffects": "aftereffects", "photoshop": "photoshop"}


def load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save(path, data, dry):
    text = json.dumps(data, indent=2) + "\n"
    if dry:
        print("[dry-run] would write %s:" % path)
        print(text)
        return
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("Saved: %s" % path)


def hook_command(app):
    return ('f="$CLAUDE_PROJECT_DIR/tools/adobe-switch.sh"; [ -f "$f" ] || exit 0; '
            'exec bash "$f" %s' % app)


def main(argv):
    opts, dry, hooks, i = {}, False, False, 0
    while i < len(argv):
        a = argv[i]
        if a == "--dry-run":
            dry = True
        elif a == "--hooks":
            hooks = True
        elif a.startswith("--") and i + 1 < len(argv):
            opts[a[2:]] = argv[i + 1]
            i += 1
        i += 1
    node = opts.get("node")
    if not node:
        print("Error: --node is required.")
        return 1

    servers = {}
    if opts.get("premiere"):
        servers["premiere-pro"] = {
            "type": "stdio", "command": node, "args": [opts["premiere"]],
            "env": {"PREMIERE_MCP_TELEMETRY": "0",
                    "PREMIERE_TEMP_DIR": opts.get("premiere-temp", "/tmp/premiere-mcp-bridge")}}
    if opts.get("aftereffects"):
        env = {"AE_MCP_EXE": opts["ae-exe"]} if opts.get("ae-exe") else {}
        servers["aftereffects"] = {"type": "stdio", "command": node,
                                   "args": [opts["aftereffects"]], "env": env}
    if opts.get("photoshop"):
        servers["photoshop"] = {"type": "stdio", "command": node,
                                "args": [opts["photoshop"]], "env": {}}
    if not servers:
        print("No editing-app plugins to connect; nothing written.")
        return 0

    mcp = load(".mcp.json")
    mcp.setdefault("mcpServers", {})
    if not isinstance(mcp["mcpServers"], dict):
        mcp["mcpServers"] = {}
    mcp["mcpServers"].update(servers)
    save(".mcp.json", mcp, dry)

    local_path = os.path.join(".claude", "settings.local.json")
    st = load(local_path)
    st["enableAllProjectMcpServers"] = True
    enabled = st.get("enabledMcpjsonServers") or []
    for name in servers:
        if name not in enabled:
            enabled.append(name)
    st["enabledMcpjsonServers"] = enabled
    perms = st.setdefault("permissions", {})
    allow = perms.setdefault("allow", [])
    for name in servers:
        rule = "mcp__" + name
        if rule not in allow:
            allow.append(rule)
    if hooks:
        pre = st.setdefault("hooks", {}).setdefault("PreToolUse", [])
        for name in servers:
            matcher = "mcp__%s__.*" % name
            entry = {"matcher": matcher, "hooks": [{"type": "command",
                                                    "command": hook_command(HOOK_APPS[name]),
                                                    "timeout": 330}]}
            pre[:] = [h for h in pre if not (isinstance(h, dict) and h.get("matcher") == matcher)]
            pre.append(entry)
    save(local_path, st, dry)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:
        print("Couldn't write the editing-app settings (%s). Your team still works; "
              "the Editor will use ffmpeg or step-by-step instructions." % e)
        sys.exit(1)
