#!/usr/bin/env python3
"""EDIT_PLAN.json captions -> SRT captions file (timeline times). Every editor and
every platform (YouTube, TikTok, Instagram, CapCut, Premiere, Resolve, FCP) reads SRT.
Python standard library only.

Usage:
    python3 tools/make_srt.py <EDIT_PLAN.json> [output.srt]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit_plan as ep  # noqa: E402


def stamp(frames, fps):
    ms = int(round(float(frames * ep.frame_duration(fps)) * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, (ms // 60000) % 60, (ms // 1000) % 60, ms % 1000)


def build(plan):
    fps = plan["format"]["fps"]
    out = []
    for n, c in enumerate(sorted(plan["captions"], key=lambda x: x["_s"]), 1):
        out.append("%d\n%s --> %s\n%s\n" % (n, stamp(c["_s"], fps), stamp(c["_e"], fps), c["text"].strip()))
    return "\n".join(out)


def main(argv):
    if not argv:
        print("Usage: python3 tools/make_srt.py <EDIT_PLAN.json> [output.srt]")
        return 1
    plan = ep.load(argv[0])
    if not plan["captions"]:
        print("This plan has no captions; no SRT written.")
        return 0
    out = ep.out_path(plan, argv[1] if len(argv) > 1 else None, "srt")
    ep.ensure_dir(out)
    with open(out, "w", encoding="utf-8") as f:
        f.write(build(plan))
    print("Captions saved: %s" % out)
    return 0


if __name__ == "__main__":
    ep.run_cli(main)
