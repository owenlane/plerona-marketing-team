#!/usr/bin/env python3
"""EDIT_PLAN.json -> Final Cut Pro 7 XML (xmeml v4), the most widely imported timeline
format: Premiere Pro (File > Import), DaVinci Resolve (File > Import > Timeline),
Avid (via its XML/AAF tools), Shotcut, Kdenlive, Vegas (with XML import) and more.
Python standard library only.

Usage:
    python3 tools/make_xmeml.py <EDIT_PLAN.json> [output.xml]

Writes video + stereo audio tracks with the cut clips, punch-in scale (Basic
Motion), and sequence markers. Titles and captions are NOT carried in xmeml:
use make_srt.py for captions and the app's title tool (or After Effects).
"""
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit_plan as ep  # noqa: E402


def sub(parent, tag, text=None, **attrs):
    el = ET.SubElement(parent, tag, **attrs)
    if text is not None:
        el.text = str(text)
    return el


def rate(parent, fps):
    tb, ntsc = ep.timebase(fps)
    r = sub(parent, "rate")
    sub(r, "timebase", tb)
    sub(r, "ntsc", "TRUE" if ntsc else "FALSE")
    return r


def build(plan):
    fmt = plan["format"]
    fps = fmt["fps"]
    root = ET.Element("xmeml", version="4")
    seq = sub(root, "sequence", id="sequence-1")
    sub(seq, "name", plan["title"])
    sub(seq, "duration", plan["_total"])
    rate(seq, fps)
    tc = sub(seq, "timecode")
    rate(tc, fps)
    sub(tc, "string", "00:00:00:00")
    sub(tc, "frame", 0)
    sub(tc, "displayformat", "NDF")
    media = sub(seq, "media")
    video = sub(media, "video")
    vf = sub(video, "format")
    sc = sub(vf, "samplecharacteristics")
    rate(sc, fps)
    sub(sc, "width", fmt["width"])
    sub(sc, "height", fmt["height"])
    sub(sc, "pixelaspectratio", "square")
    sub(sc, "anamorphic", "FALSE")
    vtrack = sub(video, "track")
    audio = sub(media, "audio")
    atracks = [sub(audio, "track"), sub(audio, "track")]

    files_done = set()

    def file_el(parent, sid):
        src = plan["sources"][sid]
        fid = "file-%s" % sid
        if fid in files_done:
            sub(parent, "file", id=fid)
            return
        files_done.add(fid)
        f = sub(parent, "file", id=fid)
        sub(f, "name", os.path.basename(src["_abs"]))
        sub(f, "pathurl", ep.file_url(src["_abs"]))
        rate(f, src.get("fps", fps))
        if src.get("duration") is not None:
            sub(f, "duration", ep.to_frames(src["duration"], fps))
        m = sub(f, "media")
        if src["has_video"]:
            v = sub(m, "video")
            s = sub(v, "samplecharacteristics")
            sub(s, "width", src.get("width", fmt["width"]))
            sub(s, "height", src.get("height", fmt["height"]))
        if src["has_audio"]:
            a = sub(m, "audio")
            sub(a, "channelcount", 2)

    for n, c in enumerate(plan["clips"], 1):
        src = plan["sources"][c["source"]]
        common = dict(name=c["name"], duration=c["_src_out"] - c["_src_in"], start=c["_rec_in"],
                      end=c["_rec_out"], **{"in": c["_src_in"], "out": c["_src_out"]})
        if src["has_video"]:
            ci = sub(vtrack, "clipitem", id="clipitem-v%d" % n)
            for k in ("name", "duration"):
                sub(ci, k, common[k])
            rate(ci, fps)
            for k in ("start", "end", "in", "out"):
                sub(ci, k, common[k])
            file_el(ci, c["source"])
            if float(c.get("scale", 1.0)) != 1.0:
                flt = sub(ci, "filter")
                eff = sub(flt, "effect")
                sub(eff, "name", "Basic Motion")
                sub(eff, "effectid", "basic")
                sub(eff, "effectcategory", "motion")
                sub(eff, "effecttype", "motion")
                sub(eff, "mediatype", "video")
                p = sub(eff, "parameter", authoringApp="PremierePro")
                sub(p, "parameterid", "scale")
                sub(p, "name", "Scale")
                sub(p, "valuemin", 0)
                sub(p, "valuemax", 1000)
                sub(p, "value", "%g" % (float(c["scale"]) * 100))
        if src["has_audio"]:
            for ch, tr in enumerate(atracks, 1):
                ai = sub(tr, "clipitem", id="clipitem-a%d-%d" % (n, ch))
                for k in ("name", "duration"):
                    sub(ai, k, common[k])
                rate(ai, fps)
                for k in ("start", "end", "in", "out"):
                    sub(ai, k, common[k])
                file_el(ai, c["source"])
                st = sub(ai, "sourcetrack")
                sub(st, "mediatype", "audio")
                sub(st, "trackindex", ch)

    for m in plan["markers"]:
        mk = sub(seq, "marker")
        sub(mk, "name", m["name"])
        sub(mk, "comment", "")
        sub(mk, "in", m["_t"])
        sub(mk, "out", -1)

    if hasattr(ET, "indent"):
        ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n' + \
        ET.tostring(root, encoding="unicode") + "\n"


def main(argv):
    if not argv:
        print("Usage: python3 tools/make_xmeml.py <EDIT_PLAN.json> [output.xml]")
        return 1
    plan = ep.load(argv[0])
    out = ep.out_path(plan, argv[1] if len(argv) > 1 else None, "xml")
    ep.ensure_dir(out)
    with open(out, "w", encoding="utf-8") as f:
        f.write(build(plan))
    print("FCP7 XML saved: %s (Premiere: File > Import. Resolve: File > Import > Timeline)" % out)
    return 0


if __name__ == "__main__":
    ep.run_cli(main)
