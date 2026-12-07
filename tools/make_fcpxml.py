#!/usr/bin/env python3
"""EDIT_PLAN.json -> FCPXML for Final Cut Pro (File > Import > XML) and DaVinci Resolve
(File > Import > Timeline). Python standard library only.

Usage:
    python3 tools/make_fcpxml.py <EDIT_PLAN.json> [output.fcpxml] [--version 1.11]

Writes: clips in order on the primary storyline (with punch-in scale), titles
(Basic Title, lane 1), captions (SRT captions role), markers, music and sound
effects (connected audio). All times are rational and on frame boundaries.
Default version 1.11 imports into Final Cut Pro 10.6 and later (FCP 11 writes
1.13, FCP 12 writes 1.14; newer apps read older versions). Resolve reads 1.11.
"""
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit_plan as ep  # noqa: E402

BASIC_TITLE_UID = (".../Titles.localized/Bumper:Opener.localized/Basic Title.localized/"
                   "Basic Title.moti")
VERSIONS = ("1.9", "1.10", "1.11", "1.12", "1.13", "1.14")


def build(plan, version="1.11"):
    fmt = plan["format"]
    fps = fmt["fps"]
    R = lambda frames: ep.rational(frames, fps)  # noqa: E731
    root = ET.Element("fcpxml", version=version)
    res = ET.SubElement(root, "resources")
    ids = iter("r%d" % n for n in range(1, 10000))

    seq_fmt = next(ids)
    ET.SubElement(res, "format", id=seq_fmt, frameDuration=R(1), width=str(fmt["width"]), height=str(fmt["height"]),
                  colorSpace="1-1-1 (Rec. 709)")
    formats = {}

    def format_for(w, h, f):
        key = (w, h, float(f))
        if key not in formats:
            fid = next(ids)
            ET.SubElement(res, "format", id=fid, frameDuration=ep.rational(1, f),
                          width=str(w), height=str(h), colorSpace="1-1-1 (Rec. 709)")
            formats[key] = fid
        return formats[key]

    asset_ids = {}
    for sid, src in plan["sources"].items():
        aid = next(ids)
        attrs = {"id": aid, "name": os.path.splitext(os.path.basename(src["_abs"]))[0], "start": "0s"}
        if src.get("duration") is not None:
            attrs["duration"] = R(ep.to_frames(src["duration"], fps))
        attrs["hasVideo"] = "1" if src["has_video"] else "0"
        attrs["hasAudio"] = "1" if src["has_audio"] else "0"
        if src["has_video"]:
            attrs["format"] = format_for(src.get("width", fmt["width"]), src.get("height", fmt["height"]),
                                         src.get("fps", fps))
        if src["has_audio"]:
            attrs.update(audioSources="1", audioChannels="2", audioRate="48000")
        a = ET.SubElement(res, "asset", **attrs)
        ET.SubElement(a, "media-rep", kind="original-media", src=ep.file_url(src["_abs"]))
        asset_ids[sid] = aid

    audio_assets = {}
    for it in plan["music"] + plan["sfx"]:
        if it["_abs"] not in audio_assets:
            aid = next(ids)
            attrs = {"id": aid, "name": os.path.splitext(os.path.basename(it["_abs"]))[0], "start": "0s",
                     "hasVideo": "0", "hasAudio": "1", "audioSources": "1", "audioChannels": "2",
                     "audioRate": "48000"}
            if it.get("duration") is not None:
                attrs["duration"] = R(ep.to_frames(it["duration"], fps))
            a = ET.SubElement(res, "asset", **attrs)
            ET.SubElement(a, "media-rep", kind="original-media", src=ep.file_url(it["_abs"]))
            audio_assets[it["_abs"]] = aid

    title_effect = None
    if plan["titles"]:
        title_effect = next(ids)
        ET.SubElement(res, "effect", id=title_effect, name="Basic Title", uid=BASIC_TITLE_UID)

    lib = ET.SubElement(root, "library")
    event = ET.SubElement(lib, "event", name="Plerona Marketing Team")
    project = ET.SubElement(event, "project", name=plan["title"])
    seq = ET.SubElement(project, "sequence", format=seq_fmt, duration=R(plan["_total"]), tcStart="0s",
                        tcFormat="NDF", audioLayout="stereo", audioRate="48k")
    spine = ET.SubElement(seq, "spine")

    clip_els, anchors = [], [[] for _ in plan["clips"]]
    for c in plan["clips"]:
        el = ET.Element("asset-clip", ref=asset_ids[c["source"]], offset=R(c["_rec_in"]), name=c["name"],
                        start=R(c["_src_in"]), duration=R(c["_src_out"] - c["_src_in"]), tcFormat="NDF")
        if plan["sources"][c["source"]]["has_video"]:
            el.set("format", format_for(plan["sources"][c["source"]].get("width", fmt["width"]),
                                        plan["sources"][c["source"]].get("height", fmt["height"]),
                                        plan["sources"][c["source"]].get("fps", fps)))
        if float(c.get("scale", 1.0)) != 1.0:
            s = "%g" % float(c["scale"])
            ET.SubElement(el, "adjust-transform", scale="%s %s" % (s, s))
        spine.append(el)
        clip_els.append(el)

    def local(i, frame):
        """Timeline frame -> parent clip i's local (source) time."""
        c = plan["clips"][i]
        return c["_src_in"] + (frame - c["_rec_in"])

    style_n = [0]

    def text_block(parent, text, font, size, face, color, extra=None, placement=None):
        style_n[0] += 1
        tsid = "ts%d" % style_n[0]
        t = ET.SubElement(parent, "text", **({"placement": placement} if placement else {}))
        ts = ET.SubElement(t, "text-style", ref=tsid)
        ts.text = text
        d = ET.SubElement(parent, "text-style-def", id=tsid)
        attrs = {"font": font, "fontSize": str(size), "fontFace": face, "fontColor": color}
        attrs.update(extra or {})
        ET.SubElement(d, "text-style", **attrs)

    for t in plan["titles"]:
        i = ep.clip_at(plan, t["_s"])
        el = ET.Element("title", ref=title_effect, lane="1", offset=R(local(i, t["_s"])),
                        name=t["text"][:40] or "Title", start="3600s", duration=R(t["_e"] - t["_s"]))
        size = 120 if t.get("style") == "takeover" else 80
        text_block(el, t["text"], "Helvetica Neue", size, "Bold", "1 1 1 1", {"alignment": "center"})
        anchors[i].append(el)
    for cap in plan["captions"]:
        i = ep.clip_at(plan, cap["_s"])
        el = ET.Element("caption", lane="2", offset=R(local(i, cap["_s"])), name=cap["text"][:40],
                        duration=R(cap["_e"] - cap["_s"]), role="SRT?captionFormat=SRT.en")
        text_block(el, cap["text"], ".AppleSystemUIFont", 13, "Regular", "1 1 1 1",
                   {"backgroundColor": "0 0 0 1"}, placement="bottom")
        anchors[i].append(el)
    for it in plan["music"]:
        i = ep.clip_at(plan, it["_t"])
        dur = plan["_total"] - it["_t"]
        if it.get("duration") is not None:
            dur = min(dur, ep.to_frames(it["duration"], plan["format"]["fps"]))
        el = ET.Element("asset-clip", ref=audio_assets[it["_abs"]], lane="-1", offset=R(local(i, it["_t"])),
                        name=os.path.basename(it["_abs"]), start="0s", duration=R(max(dur, 1)))
        ET.SubElement(el, "adjust-volume", amount="%gdB" % float(it.get("gain_db", -18)))
        anchors[i].append(el)
    for it in plan["sfx"]:
        i = ep.clip_at(plan, it["_t"])
        dur = ep.to_frames(it.get("duration", 1.0), plan["format"]["fps"])
        el = ET.Element("asset-clip", ref=audio_assets[it["_abs"]], lane="-2", offset=R(local(i, it["_t"])),
                        name=os.path.basename(it["_abs"]), start="0s", duration=R(max(dur, 1)))
        ET.SubElement(el, "adjust-volume", amount="%gdB" % float(it.get("gain_db", -6)))
        anchors[i].append(el)
    for m in plan["markers"]:
        i = ep.clip_at(plan, m["_t"])
        anchors[i].append(ET.Element("marker", start=R(local(i, m["_t"])), duration=R(1), value=m["name"]))

    for el, items in zip(clip_els, anchors):
        # DTD order: adjust-* first, then anchored items (title/caption/clips), then markers
        for it in [x for x in items if x.tag != "marker"] + [x for x in items if x.tag == "marker"]:
            el.append(it)

    if hasattr(ET, "indent"):
        ET.indent(root, space="  ")
    body = ET.tostring(root, encoding="unicode")
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n' + body + "\n"


def main(argv):
    version = "1.11"
    args = []
    i = 0
    while i < len(argv):
        if argv[i] == "--version" and i + 1 < len(argv):
            version = argv[i + 1]
            i += 2
            continue
        args.append(argv[i])
        i += 1
    if not args:
        print("Usage: python3 tools/make_fcpxml.py <EDIT_PLAN.json> [output.fcpxml] [--version 1.11]")
        return 1
    if version not in VERSIONS:
        print("Error: FCPXML version must be one of %s." % ", ".join(VERSIONS))
        return 1
    plan = ep.load(args[0])
    out = ep.out_path(plan, args[1] if len(args) > 1 else None, "fcpxml")
    ep.ensure_dir(out)
    with open(out, "w", encoding="utf-8") as f:
        f.write(build(plan, version))
    print("FCPXML saved: %s (Final Cut Pro: File > Import > XML. Resolve: File > Import > Timeline)" % out)
    return 0


if __name__ == "__main__":
    ep.run_cli(main)
