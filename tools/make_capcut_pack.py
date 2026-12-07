#!/usr/bin/env python3
"""EDIT_PLAN.json -> a ready-to-drag assets pack for CapCut (and iMovie, or any editor
without a reliable import format). Needs ffmpeg for the clips; without ffmpeg it
still writes the captions and steps.

Usage:
    python3 tools/make_capcut_pack.py <EDIT_PLAN.json> [pack folder]

Writes <pack>/clips/01_<name>.mp4 ... (cut in order, already vertical/horizontal
at the plan's size, punch-ins applied), captions.srt, music/ and sfx/ copies,
CAPCUT_STEPS.md (numbered steps) and pack.json. Why not a CapCut project file?
CapCut has no public API and current desktop builds encrypt their project
drafts, so generated drafts aren't reliable. A pack plus steps always works.
"""
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit_plan as ep  # noqa: E402
import make_srt  # noqa: E402

EXPORT = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart"]


def cut_clip(ffmpeg, src, c, plan, dst):
    fmt = plan["format"]
    fps = fmt["fps"]
    w, h, s = fmt["width"], fmt["height"], float(c.get("scale", 1.0))
    sw, sh = int(round(w * s / 2)) * 2, int(round(h * s / 2)) * 2
    vf = ("scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,fps=%s"
          % (sw, sh, w, h, fps))
    start = float(c["_src_in"] * ep.frame_duration(fps))
    dur = float((c["_src_out"] - c["_src_in"]) * ep.frame_duration(fps))
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", "%.3f" % start, "-i", src,
           "-t", "%.3f" % dur]
    if plan["sources"][c["source"]]["has_video"]:
        cmd += ["-vf", vf]
    if not plan["sources"][c["source"]]["has_audio"]:
        cmd += ["-an"]
    cmd += EXPORT + [dst]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return r.returncode == 0 and os.path.isfile(dst)


def steps(plan, clips, has_srt, music, sfx):
    fps = plan["format"]["fps"]
    fd = ep.frame_duration(fps)
    vertical = plan["format"]["height"] > plan["format"]["width"]
    L = ["# CapCut steps: %s" % plan["title"], "",
         "Everything you need is in this folder. About 5 minutes.", "",
         "1. Open CapCut and click **New project**.",
         "2. Set the ratio: click **Ratio** (bottom of the preview) and choose **%s**." % ("9:16" if vertical else "16:9"),
         "3. Open the `clips` folder and drag ALL the clips into the timeline at once. They're numbered, so they land in the right order: "
         + ", ".join("`%s`" % os.path.basename(c) for c in clips) + "."]
    n = 4
    if has_srt:
        L.append("%d. Captions: **Text > Local captions > Import** and pick `captions.srt` (or use **Auto captions**). "
                 "Style them per your editor preferences and drag them just above the bottom third, clear of the app buttons." % n)
        n += 1
    for t in plan["titles"]:
        L.append("%d. Title at **%.1f s** for %.1f s: **Text > Add text**, type \"%s\"." % (
            n, float(t["_s"] * fd), float((t["_e"] - t["_s"]) * fd), t["text"]))
        n += 1
    if music:
        L.append("%d. Music: drag `music/%s` under the clips. Select it, set **Volume** to about -18 dB." % (
            n, os.path.basename(music[0])))
        n += 1
    for it in plan["sfx"]:
        L.append("%d. Sound effect: drag `sfx/%s` to **%.1f s**." % (n, os.path.basename(it["_abs"]), float(it["_t"] * fd)))
        n += 1
    L.append("%d. Click **Export**: resolution 1080p, frame rate %s, then save it and tell your Editor where it is "
             "(it'll check the file plays)." % (n, fps))
    L += ["", "Zooms are already applied to the clips. Never use face or body filters (reshape, smoothing, face swap)."]
    return "\n".join(L) + "\n"


def main(argv):
    if not argv:
        print("Usage: python3 tools/make_capcut_pack.py <EDIT_PLAN.json> [pack folder]")
        return 1
    plan = ep.load(argv[0])
    pack = argv[1] if len(argv) > 1 else os.path.join(plan["output_dir"], "capcut_pack")
    os.makedirs(os.path.join(pack, "clips"), exist_ok=True)
    ffmpeg = shutil.which("ffmpeg")
    clips, failed = [], []
    if ffmpeg:
        for n, c in enumerate(plan["clips"], 1):
            src = plan["sources"][c["source"]]["_abs"]
            name = "%02d_%s.mp4" % (n, "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in c["name"])[:30])
            dst = os.path.join(pack, "clips", name)
            (clips if cut_clip(ffmpeg, src, c, plan, dst) else failed).append(dst)
    else:
        print("Note: ffmpeg isn't installed, so the clips weren't cut. The steps list the timestamps instead.")
    has_srt = bool(plan["captions"])
    if has_srt:
        with open(os.path.join(pack, "captions.srt"), "w", encoding="utf-8") as f:
            f.write(make_srt.build(plan))
    music = []
    for key in ("music", "sfx"):
        for it in plan[key]:
            if os.path.isfile(it["_abs"]):
                os.makedirs(os.path.join(pack, key), exist_ok=True)
                shutil.copy2(it["_abs"], os.path.join(pack, key, os.path.basename(it["_abs"])))
                if key == "music":
                    music.append(it["_abs"])
    if not ffmpeg:
        fd = ep.frame_duration(plan["format"]["fps"])
        clips = ["(cut %s from %.2f s to %.2f s)" % (os.path.basename(plan["sources"][c["source"]]["_abs"]),
                                                    float(c["_src_in"] * fd), float(c["_src_out"] * fd))
                 for c in plan["clips"]]
    with open(os.path.join(pack, "CAPCUT_STEPS.md"), "w", encoding="utf-8") as f:
        f.write(steps(plan, clips, has_srt, music, plan["sfx"]))
    with open(os.path.join(pack, "pack.json"), "w", encoding="utf-8") as f:
        json.dump({"title": plan["title"], "clips": [os.path.basename(c) for c in clips],
                   "captions": "captions.srt" if has_srt else None, "failed": failed}, f, indent=2)
    if failed:
        print("Warning: %d clip(s) couldn't be cut: %s" % (len(failed), ", ".join(failed)))
    print("Pack saved: %s (%d clips + CAPCUT_STEPS.md)" % (pack, len(clips)))
    return 1 if failed else 0


if __name__ == "__main__":
    ep.run_cli(main)
