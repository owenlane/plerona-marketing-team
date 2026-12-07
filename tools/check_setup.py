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


# key -> (Mac patterns under /Applications, Windows patterns under Program Files,
#         Windows patterns under LOCALAPPDATA, Linux patterns / commands)
APP_TABLE = {
    "premiere_pro": (["Adobe Premiere Pro 20*/Adobe Premiere Pro 20*.app", "Adobe Premiere Pro*.app"],
                     [r"Adobe\Adobe Premiere Pro*\Adobe Premiere Pro.exe"], [], []),
    "after_effects": (["Adobe After Effects 20*/Adobe After Effects 20*.app"],
                      [r"Adobe\Adobe After Effects*\Support Files\AfterFX.exe"], [], []),
    "photoshop": (["Adobe Photoshop 20*/Adobe Photoshop 20*.app"],
                  [r"Adobe\Adobe Photoshop*\Photoshop.exe"], [], []),
    "final_cut_pro": (["Final Cut Pro*.app"], [], [], []),
    "davinci_resolve": (["DaVinci Resolve/DaVinci Resolve*.app", "DaVinci Resolve*/DaVinci Resolve*.app",
                         "DaVinci Resolve*.app"],
                        [r"Blackmagic Design\DaVinci Resolve\Resolve.exe"], [],
                        ["/opt/resolve/bin/resolve", "/opt/resolve*/bin/resolve", "cmd:resolve"]),
    "capcut": (["CapCut*.app"], [r"CapCut\CapCut.exe", r"CapCut*\CapCut.exe"],
               [r"CapCut\Apps\CapCut.exe", r"CapCut\Apps\*\CapCut.exe", r"Programs\CapCut\CapCut.exe"], []),
    "imovie": (["iMovie*.app"], [], [], []),
    "shotcut": (["Shotcut*.app"], [r"Shotcut\shotcut.exe"], [r"Programs\Shotcut\shotcut.exe"],
                ["cmd:shotcut", "/usr/bin/shotcut", "/snap/bin/shotcut"]),
    "kdenlive": (["kdenlive*.app", "Kdenlive*.app"], [r"kdenlive\bin\kdenlive.exe"], [],
                 ["cmd:kdenlive", "/snap/bin/kdenlive"]),
    "avid_media_composer": (["Avid Media Composer*/AvidMediaComposer.app", "Avid Media Composer*.app"],
                            [r"Avid\Avid Media Composer\AvidMediaComposer.exe"], [], []),
}


def find_apps(system):
    """Return {key: display name or None}. Names only, never full paths."""
    home = os.path.expanduser("~")
    apps = {}
    for key, (mac_pats, win_pats, local_pats, linux_pats) in APP_TABLE.items():
        found = None
        if system == "mac":
            pats = [os.path.join(r, p) for r in ("/Applications", os.path.join(home, "Applications"))
                    for p in mac_pats]
            found = first_match(pats)
        elif system == "windows":
            pf = [os.environ.get("ProgramFiles", r"C:\Program Files"),
                  os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                  os.environ.get("ProgramW6432", "")]
            local = os.environ.get("LOCALAPPDATA", os.path.join(home, "AppData", "Local"))
            pats = [os.path.join(p, r) for p in pf if p for r in win_pats] + \
                   [os.path.join(local, r) for r in local_pats]
            hit = first_match(pats)
            if hit:
                found = {"premiere_pro": "Adobe Premiere Pro", "after_effects": "Adobe After Effects",
                         "photoshop": "Adobe Photoshop", "davinci_resolve": "DaVinci Resolve"}.get(key, hit)
        else:
            for p in linux_pats:
                if p.startswith("cmd:"):
                    if _safe(lambda: shutil.which(p[4:])):
                        found = p[4:]
                        break
                elif first_match([p]):
                    found = first_match([p])
                    break
        apps[key] = found
    # Resolve: Studio (paid) allows external scripting; the free version doesn't.
    r = apps.get("davinci_resolve")
    apps["davinci_resolve_studio"] = bool(r and "studio" in r.lower()) if r else None
    if system == "windows" and r:
        apps["davinci_resolve_studio"] = None  # can't tell from the install folder on Windows
    return apps


def best_path(apps, ffmpeg):
    for key in ("premiere_pro", "final_cut_pro", "davinci_resolve"):
        if apps.get(key):
            return key
    if ffmpeg:
        return "ffmpeg"
    for key in ("capcut", "imovie", "shotcut", "kdenlive", "avid_media_composer"):
        if apps.get(key):
            return key + "_import"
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
    for k in APP_TABLE:
        apps.setdefault(k, None)
    opentimeline = _safe(lambda: __import__("opentimelineio") and True, False)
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
        "opentimelineio": bool(opentimeline),
        "checked": _safe(lambda: datetime.datetime.now().astimezone().isoformat(timespec="seconds"), ""),
    }


LABELS = {"premiere_pro": "Premiere Pro", "after_effects": "After Effects", "photoshop": "Photoshop",
          "final_cut_pro": "Final Cut Pro", "davinci_resolve": "DaVinci Resolve", "capcut": "CapCut",
          "imovie": "iMovie", "shotcut": "Shotcut", "kdenlive": "Kdenlive",
          "avid_media_composer": "Avid Media Composer"}
OS_LABEL = {"mac": "Mac", "windows": "Windows", "linux": "Linux"}


def report(info):
    yes = lambda v: ("yes (%s)" % v) if v and v != "installed" else ("yes" if v else "not found")
    lines = ["Setup check",
             "  %-21s%s %s" % ("Computer:", OS_LABEL.get(info["os"], info["os"]), info["os_version"]),
             "  %-21s%s (UTC%s)" % ("Time zone:", info.get("timezone", "UNKNOWN"), info.get("utc_offset", "")),
             "  %-21s%s" % ("Python:", info["python"]),
             "  %-21s%s" % ("ffmpeg:", yes(info["ffmpeg"])),
             "  %-21s%s" % ("ffprobe:", yes(info["ffprobe"]))]
    for k, label in LABELS.items():
        v = info["apps"].get(k)
        lines.append("  %-21s%s" % (label + ":", ("yes (%s)" % v) if v else "not found"))
    best = info["best_edit_path"]
    msg = {
        "premiere_pro": "Editing: Premiere Pro (best). Your Editor will use it.",
        "davinci_resolve": "Editing: DaVinci Resolve. Your Editor will use it.",
        "final_cut_pro": "Editing: Final Cut Pro. Your Editor will use it.",
        "ffmpeg": "Editing: basic automatic cuts with ffmpeg. An editing app gives better results.",
        "capcut_import": "Editing: CapCut, with a ready-to-drag assets pack and steps from your Editor.",
        "imovie_import": "Editing: iMovie, with ready-cut clips and steps from your Editor.",
        "shotcut_import": "Editing: Shotcut, with an XML/EDL timeline to import from your Editor.",
        "kdenlive_import": "Editing: Kdenlive, with an XML/EDL timeline to import from your Editor.",
        "avid_media_composer_import": "Editing: Avid, with an EDL/XML timeline to import from your Editor.",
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
