#!/usr/bin/env python3
"""Check what's installed for your marketing team. Never errors.

Usage:
    python3 tools/check_setup.py                       # print a short report
    python3 tools/check_setup.py --json my-team/tools.json   # also save it

Reports: operating system, Python version, ffmpeg/ffprobe, and whether
Premiere Pro, DaVinci Resolve, Final Cut Pro or CapCut are installed.
Python standard library only. Saves app names only, never full paths.
"""
import datetime
import glob
import json
import os
import platform
import re
import shutil
import subprocess
import sys


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def os_name():
    s = platform.system()
    return {"Darwin": "mac", "Windows": "windows", "Linux": "linux"}.get(s, s.lower() or "unknown")


def tool_version(cmd):
    path = _safe(lambda: shutil.which(cmd))
    if not path:
        return None
    def run():
        r = subprocess.run([path, "-version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=10)
        first = r.stdout.decode("utf-8", "replace").splitlines()[0]
        parts = first.split()
        return parts[2] if len(parts) > 2 and parts[1] == "version" else "installed"
    return _safe(run, "installed")


def first_match(patterns):
    for pat in patterns:
        if not pat:
            continue
        hits = _safe(lambda: sorted(glob.glob(pat)), []) or []
        if hits:
            name = os.path.basename(hits[-1].rstrip("/\\"))
            return re.sub(r"\.(app|exe)$", "", name, flags=re.I)
    return None


def find_apps(system):
    home = os.path.expanduser("~")
    apps = {}
    if system == "mac":
        roots = ["/Applications", os.path.join(home, "Applications")]
        def mac(*names):
            pats = []
            for r in roots:
                for n in names:
                    pats.append(os.path.join(r, n))
            return first_match(pats)
        apps["premiere_pro"] = mac("Adobe Premiere Pro*/Adobe Premiere Pro*.app",
                                   "Adobe Premiere Pro*.app")
        apps["davinci_resolve"] = mac("DaVinci Resolve/DaVinci Resolve.app",
                                      "DaVinci Resolve*/DaVinci Resolve*.app", "DaVinci Resolve*.app")
        apps["final_cut_pro"] = mac("Final Cut Pro*.app")
        apps["capcut"] = mac("CapCut*.app")
    elif system == "windows":
        pf = [os.environ.get("ProgramFiles", r"C:\Program Files"),
              os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
              os.environ.get("ProgramW6432", "")]
        local = os.environ.get("LOCALAPPDATA", os.path.join(home, "AppData", "Local"))
        def win(rel_list, extra=()):
            pats = [os.path.join(p, r) for p in pf if p for r in rel_list] + list(extra)
            return first_match(pats)
        apps["premiere_pro"] = win([r"Adobe\Adobe Premiere Pro*\Adobe Premiere Pro.exe"])
        if apps["premiere_pro"]:
            apps["premiere_pro"] = first_match([os.path.join(p, r"Adobe\Adobe Premiere Pro*")
                                                for p in pf if p]) or "Adobe Premiere Pro"
        apps["davinci_resolve"] = win([r"Blackmagic Design\DaVinci Resolve\Resolve.exe"])
        if apps["davinci_resolve"]:
            apps["davinci_resolve"] = "DaVinci Resolve"
        apps["final_cut_pro"] = None  # Mac only
        apps["capcut"] = win([r"CapCut\CapCut.exe", r"CapCut*\CapCut.exe"],
                             [os.path.join(local, "CapCut", "Apps", "CapCut.exe"),
                              os.path.join(local, "CapCut", "Apps", "*", "CapCut.exe"),
                              os.path.join(local, "Programs", "CapCut", "CapCut.exe")])
        if apps["capcut"]:
            apps["capcut"] = "CapCut"
    else:
        apps["premiere_pro"] = None   # not available on Linux
        res = first_match(["/opt/resolve/bin/resolve", "/opt/resolve*/bin/resolve",
                           os.path.join(home, "resolve", "bin", "resolve")])
        if not res and _safe(lambda: shutil.which("resolve")):
            res = "resolve"
        apps["davinci_resolve"] = "DaVinci Resolve" if res else None
        apps["final_cut_pro"] = None
        apps["capcut"] = None
    return apps


def best_path(apps, ffmpeg):
    if apps.get("premiere_pro"):
        return "premiere_pro"
    if apps.get("davinci_resolve"):
        return "davinci_resolve"
    if apps.get("final_cut_pro"):
        return "final_cut_pro"
    if ffmpeg:
        return "ffmpeg"
    if apps.get("capcut"):
        return "capcut_instructions"
    return "instructions_only"


def time_zone():
    """IANA name (e.g. America/Chicago) when the system exposes it, else the local name."""
    tz = os.environ.get("TZ", "").lstrip(":")
    if "/" in tz and not tz.startswith("/"):
        return tz
    for path in ("/etc/localtime",):
        real = _safe(lambda: os.path.realpath(path), "") or ""
        if "zoneinfo/" in real:
            return real.split("zoneinfo/", 1)[1]
    name = _safe(lambda: open("/etc/timezone").read().strip(), "")
    if name:
        return name
    local = _safe(lambda: datetime.datetime.now().astimezone(), None)
    return (local.tzname() if local else None) or "UNKNOWN"


def utc_offset():
    local = _safe(lambda: datetime.datetime.now().astimezone(), None)
    return local.strftime("%z") if local else ""


def collect():
    system = _safe(os_name, "unknown")
    ffmpeg = tool_version("ffmpeg")
    ffprobe = tool_version("ffprobe")
    apps = _safe(lambda: find_apps(system), {}) or {}
    for k in ("premiere_pro", "davinci_resolve", "final_cut_pro", "capcut"):
        apps.setdefault(k, None)
    return {
        "os": system,
        "os_version": _safe(platform.release, "") or "",
        "timezone": _safe(time_zone, "UNKNOWN"),
        "utc_offset": _safe(utc_offset, ""),
        "python": _safe(lambda: platform.python_version(), "unknown"),
        "python_command": "python3" if _safe(lambda: shutil.which("python3")) else "python",
        "ffmpeg": ffmpeg,
        "ffprobe": ffprobe,
        "apps": apps,
        "best_edit_path": best_path(apps, ffmpeg),
        "checked": _safe(lambda: datetime.datetime.now().astimezone().isoformat(timespec="seconds"), ""),
    }


LABELS = {"premiere_pro": "Premiere Pro", "davinci_resolve": "DaVinci Resolve",
          "final_cut_pro": "Final Cut Pro", "capcut": "CapCut"}
OS_LABEL = {"mac": "Mac", "windows": "Windows", "linux": "Linux"}


def report(info):
    yes = lambda v: ("yes (%s)" % v) if v and v != "installed" else ("yes" if v else "not found")
    lines = ["Setup check",
             "  %-17s%s %s" % ("Computer:", OS_LABEL.get(info["os"], info["os"]), info["os_version"]),
             "  %-17s%s (UTC%s)" % ("Time zone:", info.get("timezone", "UNKNOWN"), info.get("utc_offset", "")),
             "  %-17s%s" % ("Python:", info["python"]),
             "  %-17s%s" % ("ffmpeg:", yes(info["ffmpeg"])),
             "  %-17s%s" % ("ffprobe:", yes(info["ffprobe"]))]
    for k, label in LABELS.items():
        v = info["apps"].get(k)
        lines.append("  %-17s%s" % (label + ":", ("yes (%s)" % v) if v else "not found"))
    best = info["best_edit_path"]
    msg = {
        "premiere_pro": "Editing: Premiere Pro (best). Your Editor will use it.",
        "davinci_resolve": "Editing: DaVinci Resolve. Your Editor will use it.",
        "final_cut_pro": "Editing: Final Cut Pro. Your Editor will use it.",
        "ffmpeg": "Editing: basic automatic cuts with ffmpeg. An editing app gives better results.",
        "capcut_instructions": "Editing: CapCut, with step-by-step instructions from your Editor.",
        "instructions_only": "Editing: no editor found. You still get plans, scripts, captions and "
                             "step-by-step edit instructions. For automatic edits, install ffmpeg "
                             "(free) or an editing app.",
    }.get(best, "")
    lines.append("  " + msg)
    return "\n".join(lines)


def main(argv):
    json_path = None
    if "--json" in argv:
        idx = argv.index("--json")
        json_path = argv[idx + 1] if idx + 1 < len(argv) else os.path.join("my-team", "tools.json")
    info = _safe(collect) or {"os": "unknown", "os_version": "", "python": sys.version.split()[0],
                              "python_command": "python3", "ffmpeg": None, "ffprobe": None,
                              "apps": {}, "best_edit_path": "instructions_only", "checked": ""}
    print(_safe(lambda: report(info), "Setup check: couldn't build the report, but nothing is broken."))
    if json_path:
        def save():
            d = os.path.dirname(json_path)
            if d and not os.path.isdir(d):
                os.makedirs(d)
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(info, f, indent=2)
            return True
        if _safe(save, False):
            print("Saved: %s" % json_path)
        else:
            print("Note: couldn't save %s (the report above is still correct)." % json_path)
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        try:  # never crash on a console that can't show a character (e.g. Windows)
            _stream.reconfigure(errors="replace")
        except Exception:
            pass
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except BaseException:
        print("Setup check finished with a small problem; nothing is broken.")
        sys.exit(0)
