#!/usr/bin/env python3
"""Start an EDIT_PLAN.json from a video file (probes it with ffprobe if available).

Usage:
    python3 tools/make_edit_plan.py <video> <EDIT_PLAN.json> [--title T]
        [--keep 0-3,5-9.5] [--format vertical|horizontal] [--fps 30]

--keep lists the source ranges (seconds) to keep, in order. Without it the whole
clip is kept. The Editor then adds zooms (clip "scale"), captions, titles,
markers, music and sfx by editing the JSON (format: video-editing/EDIT_PLAN.md).
"""
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit_plan as ep  # noqa: E402


def probe(path):
    info = {"duration": None, "width": None, "height": None, "fps": None, "has_video": True, "has_audio": True}
    exe = shutil.which("ffprobe")
    if not exe:
        return info
    try:
        r = subprocess.run([exe, "-v", "error", "-show_entries",
                            "format=duration:stream=codec_type,width,height,r_frame_rate", "-of", "json", path],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        d = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    except Exception:
        return info
    streams = d.get("streams", [])
    v = [s for s in streams if s.get("codec_type") == "video"]
    info["has_video"] = bool(v)
    info["has_audio"] = any(s.get("codec_type") == "audio" for s in streams)
    if v:
        info["width"], info["height"] = v[0].get("width"), v[0].get("height")
        num, _, den = (v[0].get("r_frame_rate") or "30/1").partition("/")
        try:
            f = float(num) / float(den or 1)
            info["fps"] = round(f, 3) if abs(f - round(f)) > 0.01 else int(round(f))
        except ValueError:
            pass
    try:
        info["duration"] = float(d.get("format", {}).get("duration"))
    except (TypeError, ValueError):
        pass
    return info


def main(argv):
    opts, args, i = {}, [], 0
    while i < len(argv):
        if argv[i].startswith("--") and i + 1 < len(argv):
            opts[argv[i][2:]] = argv[i + 1]
            i += 2
            continue
        args.append(argv[i])
        i += 1
    if len(args) != 2:
        print("Usage: python3 tools/make_edit_plan.py <video> <EDIT_PLAN.json> [--title T] [--keep 0-3,5-9] "
              "[--format vertical|horizontal] [--fps 30]")
        return 1
    video, out = args
    if not os.path.isfile(video):
        print("Error: can't find the video '%s'." % video)
        return 1
    info = probe(video)
    fps = float(opts["fps"]) if "fps" in opts else (info["fps"] or 30)
    vertical = opts.get("format", "vertical") != "horizontal"
    keep = []
    if opts.get("keep"):
        for part in opts["keep"].split(","):
            m = re.match(r"^\s*([\d.]+)\s*-\s*([\d.]+)\s*$", part)
            if not m:
                print("Error: --keep should look like 0-3,5-9.5")
                return 1
            keep.append((float(m.group(1)), float(m.group(2))))
    elif info["duration"]:
        keep = [(0.0, info["duration"])]
    else:
        print("Error: couldn't read the video's length (is ffprobe installed?). Pass --keep 0-<seconds>.")
        return 1
    title = opts.get("title", os.path.splitext(os.path.basename(video))[0])
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "edit"
    plan = {
        "plan_version": 1,
        "title": title,
        "slug": slug,
        "format": {"width": 1080 if vertical else 1920, "height": 1920 if vertical else 1080,
                   "fps": int(fps) if float(fps).is_integer() else fps},
        "sources": {"A": {"path": video, "duration": info["duration"], "width": info["width"],
                          "height": info["height"], "fps": info["fps"] or fps,
                          "has_video": info["has_video"], "has_audio": info["has_audio"]}},
        "clips": [{"source": "A", "in": a, "out": b, "scale": 1.0, "name": "%02d" % (n + 1)}
                  for n, (a, b) in enumerate(keep)],
        "captions": [], "titles": [], "markers": [], "music": [], "sfx": [],
        "style_pack": None, "lut": None,
        "output_dir": os.path.join("outputs", "edits", slug),
    }
    for k in ("width", "height"):
        if plan["sources"]["A"][k] is None:
            del plan["sources"]["A"][k]
    ep.ensure_dir(out)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2)
    ep.load(out)  # validate
    print("Edit plan saved: %s (%d clip(s))" % (out, len(keep)))
    return 0


if __name__ == "__main__":
    ep.run_cli(main)
