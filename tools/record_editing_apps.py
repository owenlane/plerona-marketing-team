#!/usr/bin/env python3
"""Record which editing apps your Editor should prepare work for.

Called by tools/setup_editing.sh / .ps1 (part of setup). Detects every supported
app (tools/check_setup.py), asks a simple y/N per non-Adobe app when someone is
at the keyboard (default yes: nothing gets installed, it only records the choice),
and writes my-team/editing-apps.json plus my-team/tools.json. Never opens an app.

    python3 tools/record_editing_apps.py [--yes] [--dry-run]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_setup  # noqa: E402

HOW = {
    "premiere_pro": "Plugin (MCP) control when connected; otherwise an FCP7 XML timeline to import (File > Import).",
    "after_effects": "Plugin (MCP) control when connected; otherwise a .jsx script (File > Scripts > Run Script File).",
    "photoshop": "Plugin (MCP) control when connected; otherwise a .jsx thumbnail script (File > Scripts > Browse).",
    "final_cut_pro": "An FCPXML timeline you import (File > Import > XML).",
    "davinci_resolve": "Studio: scripting API. Free: an FCPXML/EDL timeline you import (File > Import > Timeline).",
    "capcut": "A ready-to-drag pack: cut clips, captions.srt, music, numbered steps.",
    "imovie": "A ready-to-drag pack of cut clips plus steps (iMovie has no timeline import).",
    "shotcut": "An FCP7 XML or EDL timeline to import, plus captions.srt.",
    "kdenlive": "An FCP7 XML or EDL timeline to import, plus captions.srt.",
    "avid_media_composer": "An EDL (and FCP7 XML) to import, plus captions.srt.",
}
ADOBE = ("premiere_pro", "after_effects", "photoshop")
PRIORITY = ("premiere_pro", "final_cut_pro", "davinci_resolve", "capcut", "imovie", "shotcut", "kdenlive",
            "avid_media_composer")


def main(argv):
    dry, yes = "--dry-run" in argv, "--yes" in argv
    info = check_setup.collect()
    apps = info.get("apps", {})
    ask = sys.stdin.isatty() and not dry and not yes
    out = {}
    for key, label in check_setup.LABELS.items():
        name = apps.get(key)
        if not name:
            continue
        enabled = True
        if key not in ADOBE and ask:
            try:
                ans = input("  Let your Editor prepare %s edits for you? (nothing to install) [Y/n] " % label)
            except EOFError:
                ans = ""
            enabled = ans.strip().lower() not in ("n", "no")
        out[key] = {"name": name, "enabled": enabled, "how": HOW.get(key, "")}
        if key == "davinci_resolve":
            out[key]["studio"] = apps.get("davinci_resolve_studio")
    preferred = next((k for k in PRIORITY if out.get(k, {}).get("enabled")), None)
    if not preferred:
        preferred = "ffmpeg" if info.get("ffmpeg") else "instructions_only"
    data = {"apps": out, "preferred": preferred, "ffmpeg": bool(info.get("ffmpeg")),
            "opentimelineio": info.get("opentimelineio", False), "checked": info.get("checked", "")}
    if out:
        print("  Editing apps your Editor will work with:")
    for key, v in out.items():
        print("    %-20s %s" % (check_setup.LABELS[key] + ":", "yes" if v["enabled"] else "skipped"))
    if not out:
        print("  No editing apps found. Your Editor will use %s." % (
            "ffmpeg for automatic cuts" if info.get("ffmpeg") else "step-by-step instructions"))
    if dry:
        print("  [dry-run] would write my-team/editing-apps.json (preferred: %s) and my-team/tools.json" % preferred)
        return 0
    os.makedirs("my-team", exist_ok=True)
    with open(os.path.join("my-team", "editing-apps.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join("my-team", "tools.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2)
    print("  Saved: my-team/editing-apps.json (your Editor will use %s first)" % preferred.replace("_", " "))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        print("\n  Skipped recording editing apps.")
        sys.exit(0)
    except Exception as e:
        print("  Couldn't record your editing apps (%s). Your Editor will check again later." % e)
        sys.exit(0)
