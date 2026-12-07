#!/usr/bin/env python3
"""Shared EDIT_PLAN.json helpers for every export tool. Python standard library only.

The Editor plans an edit once in EDIT_PLAN.json, then exports it to any app:
make_fcpxml.py (Final Cut Pro, DaVinci Resolve), make_xmeml.py (Premiere Pro,
Resolve, Avid, Shotcut, Kdenlive...), make_edl.py (CMX3600 EDL), make_srt.py
(captions), make_capcut_pack.py (CapCut / iMovie / anything), make_adobe_jsx.py
(After Effects / Photoshop scripts). Format: .claude/skills/video-editing/EDIT_PLAN.md

Run directly to check a plan:  python3 tools/edit_plan.py <EDIT_PLAN.json>
"""
import json
import os
import re
import sys
from fractions import Fraction

NTSC = {23.976: Fraction(1001, 24000), 29.97: Fraction(1001, 30000), 59.94: Fraction(1001, 60000)}


class PlanError(Exception):
    pass


def frame_duration(fps):
    fps = float(fps)
    for k, v in NTSC.items():
        if abs(fps - k) < 0.01:
            return v
    if fps <= 0:
        raise PlanError("fps must be positive")
    return Fraction(1, int(round(fps)))


def timebase(fps):
    """Integer timebase + ntsc flag (for EDL / FCP7 XML)."""
    fd = frame_duration(fps)
    ntsc = fd.numerator == 1001
    return int(round(1 / (fd * (Fraction(1000, 1001) if ntsc else 1)))), ntsc


def to_frames(seconds, fps):
    return int(round(Fraction(str(seconds)) / frame_duration(fps)))


def rational(frames, fps):
    """FCPXML rational time string on a frame boundary, e.g. '1001/30000s' or '3s'."""
    t = frames * frame_duration(fps)
    if t == 0:
        return "0s"
    if t.denominator == 1:
        return "%ds" % t.numerator
    return "%d/%ds" % (t.numerator, t.denominator)


def timecode(frames, fps, start_hour=0):
    tb, _ = timebase(fps)
    frames += start_hour * 3600 * tb
    f = frames % tb
    s = frames // tb
    return "%02d:%02d:%02d:%02d" % (s // 3600, (s // 60) % 60, s % 60, f)


def abspath(path, base):
    p = os.path.expanduser(path)
    if not os.path.isabs(p):
        p = os.path.join(base, p)
    return os.path.normpath(os.path.abspath(p))


def file_url(path):
    p = path.replace("\\", "/")
    if re.match(r"^[A-Za-z]:/", p):
        p = "/" + p
    from urllib.parse import quote
    return "file://" + quote(p, safe="/:")


def load(path):
    """Load and validate a plan. Returns the plan with derived fields:
    plan['_base'] (folder paths are relative to), each source gets '_abs',
    each clip gets '_rec_in'/'_rec_out'/'_src_in'/'_src_out' in frames."""
    if not os.path.isfile(path):
        raise PlanError("can't find the edit plan '%s'" % path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            plan = json.load(f)
    except ValueError as e:
        raise PlanError("the edit plan isn't valid JSON (%s)" % e)
    base = plan.get("base_dir") or os.getcwd()
    plan["_base"] = base
    fmt = plan.setdefault("format", {})
    fmt.setdefault("width", 1080)
    fmt.setdefault("height", 1920)
    fmt.setdefault("fps", 30)
    fps = fmt["fps"]
    frame_duration(fps)
    plan.setdefault("title", "Edit")
    plan.setdefault("slug", re.sub(r"[^a-z0-9]+", "-", plan["title"].lower()).strip("-") or "edit")
    sources = plan.get("sources") or {}
    if not sources:
        raise PlanError("the plan has no sources")
    for sid, src in sources.items():
        if "path" not in src:
            raise PlanError("source %s has no path" % sid)
        src["_abs"] = abspath(src["path"], base)
        src.setdefault("has_video", True)
        src.setdefault("has_audio", True)
        src.setdefault("fps", fps)
    clips = plan.get("clips") or []
    if not clips:
        raise PlanError("the plan has no clips")
    rec = 0
    for i, c in enumerate(clips):
        if c.get("source") not in sources:
            raise PlanError("clip %d uses unknown source '%s'" % (i + 1, c.get("source")))
        a, b = to_frames(c["in"], fps), to_frames(c["out"], fps)
        if b <= a:
            raise PlanError("clip %d ends before it starts" % (i + 1))
        dur_src = sources[c["source"]].get("duration")
        if dur_src is not None and b > to_frames(dur_src, fps) + 1:
            raise PlanError("clip %d goes past the end of its source" % (i + 1))
        c.setdefault("name", "%02d" % (i + 1))
        c.setdefault("scale", 1.0)
        c["_src_in"], c["_src_out"] = a, b
        c["_rec_in"], c["_rec_out"] = rec, rec + (b - a)
        rec += b - a
    plan["_total"] = rec
    for key in ("captions", "titles"):
        items = plan.setdefault(key, [])
        for i, it in enumerate(items):
            s, e = to_frames(it["start"], fps), to_frames(it["end"], fps)
            if e <= s:
                raise PlanError("%s %d ends before it starts" % (key[:-1], i + 1))
            it["_s"], it["_e"] = s, min(e, rec)
            it.setdefault("text", "")
    for m in plan.setdefault("markers", []):
        m["_t"] = to_frames(m["time"], fps)
        m.setdefault("name", "Marker")
    for key in ("music", "sfx"):
        for it in plan.setdefault(key, []):
            it["_abs"] = abspath(it["path"], base)
            it["_t"] = to_frames(it.get("time", it.get("start", 0)), fps)
    plan.setdefault("output_dir", os.path.join("outputs", "edits", plan["slug"]))
    return plan


def clip_at(plan, frame):
    """Index of the clip playing at timeline frame (last clip if past the end)."""
    for i, c in enumerate(plan["clips"]):
        if c["_rec_in"] <= frame < c["_rec_out"]:
            return i
    return len(plan["clips"]) - 1


def out_path(plan, arg, ext):
    if arg:
        return arg
    return os.path.join(plan["output_dir"], "%s.%s" % (plan["slug"], ext))


def ensure_dir(path):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)


def run_cli(main):
    """Run a tool's main(argv) with friendly errors and no tracebacks."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass
    try:
        code = main(sys.argv[1:])
    except PlanError as e:
        print("Error: %s." % e)
        code = 1
    except Exception as e:
        print("Error: %s. The Editor can still give you step-by-step instructions." % (str(e) or type(e).__name__))
        code = 1
    sys.exit(code)


def _main(argv):
    if not argv:
        print("Usage: python3 tools/edit_plan.py <EDIT_PLAN.json>")
        return 1
    p = load(argv[0])
    fps = p["format"]["fps"]
    print("Plan OK: %s, %d clips, %.2f s at %s fps, %d captions, %d titles, %d markers" % (
        p["title"], len(p["clips"]), float(p["_total"] * frame_duration(fps)), fps,
        len(p["captions"]), len(p["titles"]), len(p["markers"])))
    missing = [s["_abs"] for s in p["sources"].values() if not os.path.exists(s["_abs"])]
    for m in missing:
        print("Warning: source file not found: %s" % m)
    return 0


if __name__ == "__main__":
    run_cli(_main)
