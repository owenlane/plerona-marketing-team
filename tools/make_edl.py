#!/usr/bin/env python3
"""EDIT_PLAN.json -> CMX3600 EDL (the oldest, most universal cut list): DaVinci Resolve,
Premiere Pro, Avid, Vegas, Shotcut and most other editors import it.
Python standard library only.

Usage:
    python3 tools/make_edl.py <EDIT_PLAN.json> [output.edl]

One event per clip (video + audio), record timecode starting at 01:00:00:00,
'* FROM CLIP NAME:' comments so the app can relink the media, markers as
'* LOC:' comments. EDLs carry cuts only: no zooms, titles or captions (use
make_srt.py for captions). 29.97/59.94 fps are written as non-drop-frame.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit_plan as ep  # noqa: E402


def build(plan):
    fps = plan["format"]["fps"]
    lines = ["TITLE: %s" % plan["title"][:60].upper(), "FCM: NON-DROP FRAME", ""]
    for n, c in enumerate(plan["clips"], 1):
        src = plan["sources"][c["source"]]
        track = "AA/V" if (src["has_audio"] and src["has_video"]) else ("V" if src["has_video"] else "AA")
        lines.append("%03d  AX       %-4s  C        %s %s %s %s" % (
            n, track, ep.timecode(c["_src_in"], fps), ep.timecode(c["_src_out"], fps),
            ep.timecode(c["_rec_in"], fps, 1), ep.timecode(c["_rec_out"], fps, 1)))
        lines.append("* FROM CLIP NAME: %s" % os.path.basename(src["_abs"]))
        if float(c.get("scale", 1.0)) != 1.0:
            lines.append("* COMMENT: PUNCH-IN %g%%" % (float(c["scale"]) * 100))
        for m in plan["markers"]:
            if c["_rec_in"] <= m["_t"] < c["_rec_out"]:
                lines.append("* LOC: %s YELLOW  %s" % (ep.timecode(m["_t"], fps, 1), m["name"].replace(" ", "_")[:40]))
        lines.append("")
    return "\r\n".join(lines) + "\r\n"


def main(argv):
    if not argv:
        print("Usage: python3 tools/make_edl.py <EDIT_PLAN.json> [output.edl]")
        return 1
    plan = ep.load(argv[0])
    out = ep.out_path(plan, argv[1] if len(argv) > 1 else None, "edl")
    ep.ensure_dir(out)
    with open(out, "w", encoding="ascii", errors="replace", newline="") as f:
        f.write(build(plan))
    print("EDL saved: %s (Resolve: File > Import > Timeline. Premiere: File > Import)" % out)
    return 0


if __name__ == "__main__":
    ep.run_cli(main)
