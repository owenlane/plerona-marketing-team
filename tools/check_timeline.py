#!/usr/bin/env python3
"""Check an exported timeline before handing it to the user (headless, no app needed).

Usage:
    python3 tools/check_timeline.py <file.fcpxml | file.xml | file.edl | file.srt> [more files]

FCPXML: well-formed, version, required elements, every ref resolves, every time
is rational and on a frame boundary, media files exist. FCP7 XML: well-formed,
sequence/rate/tracks, clip in/out/start/end consistent, pathurls exist. EDL:
CMX3600 event lines and timecode math. SRT: numbering and times.
Prints OK or each problem; exit 0 = all OK.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from urllib.parse import unquote, urlparse

TIME_ATTRS = ("offset", "start", "duration", "tcStart", "frameDuration")


def parse_time(s):
    m = re.match(r"^(\d+)(?:/(\d+))?s$", s or "")
    if not m:
        return None
    return Fraction(int(m.group(1)), int(m.group(2) or 1))


def url_exists(u):
    p = unquote(urlparse(u).path)
    if re.match(r"^/[A-Za-z]:/", p):
        p = p[1:]
    return os.path.exists(p)


def check_fcpxml(path, errs):
    root = ET.parse(path).getroot()
    if root.tag != "fcpxml" or not re.match(r"^1\.\d+$", root.get("version", "")):
        errs.append("root must be <fcpxml version='1.x'>")
    res = root.find("resources")
    if res is None:
        errs.append("missing <resources>")
        return
    ids = {el.get("id"): el for el in res}
    seqs = root.findall(".//sequence")
    if not seqs or root.find(".//library/event/project/sequence/spine") is None:
        errs.append("missing library/event/project/sequence/spine")
        return
    for seq in seqs:
        fmt = ids.get(seq.get("format"))
        if fmt is None or fmt.tag != "format":
            errs.append("sequence format ref doesn't resolve")
            continue
        fd = parse_time(fmt.get("frameDuration"))
        if not fd:
            errs.append("format has no valid frameDuration")
            continue
        for el in seq.iter():
            for a in TIME_ATTRS:
                if el.get(a) is None:
                    continue
                t = parse_time(el.get(a))
                if t is None:
                    errs.append("<%s %s='%s'> is not a rational time" % (el.tag, a, el.get(a)))
                elif el.tag != "title" and (t / fd).denominator != 1:
                    errs.append("<%s %s='%s'> is not on a frame boundary" % (el.tag, a, el.get(a)))
            ref = el.get("ref")
            if el.tag in ("asset-clip", "title", "clip") and ref and ref not in ids:
                errs.append("<%s ref='%s'> doesn't resolve" % (el.tag, ref))
        spine = seq.find("spine")
        pos = Fraction(0)
        for clip in spine:
            off = parse_time(clip.get("offset"))
            if off != pos:
                errs.append("spine gap/overlap at %s" % clip.get("offset"))
            pos = (off or 0) + (parse_time(clip.get("duration")) or 0)
        if parse_time(seq.get("duration")) != pos:
            errs.append("sequence duration %s != spine length" % seq.get("duration"))
    for mr in root.iter("media-rep"):
        if not url_exists(mr.get("src", "")):
            errs.append("media file not found: %s" % mr.get("src"))


def check_xmeml(path, errs):
    root = ET.parse(path).getroot()
    if root.tag != "xmeml":
        errs.append("root must be <xmeml>")
        return
    seq = root.find("sequence")
    if seq is None or seq.find("rate/timebase") is None or seq.find("media/video/track") is None:
        errs.append("missing sequence/rate/media/video/track")
        return
    total = int(seq.findtext("duration", "0"))
    for track in seq.iter("track"):
        last = 0
        for ci in track.findall("clipitem"):
            v = {k: int(ci.findtext(k, "-1")) for k in ("start", "end", "in", "out")}
            if v["end"] - v["start"] != v["out"] - v["in"] or v["start"] != last:
                errs.append("clipitem %s timing is inconsistent" % ci.get("id"))
            last = v["end"]
        if track.findall("clipitem") and last != total:
            errs.append("a track ends at %d, sequence duration is %d" % (last, total))
    for pu in root.iter("pathurl"):
        if not url_exists(pu.text or ""):
            errs.append("media file not found: %s" % pu.text)


def tc_frames(tc, tb):
    h, m, s, f = [int(x) for x in re.split(r"[:;]", tc)]
    if f >= tb:
        raise ValueError("frame %d >= timebase %d" % (f, tb))
    return ((h * 60 + m) * 60 + s) * tb + f


def check_edl(path, errs, tb=None):
    text = open(path, encoding="ascii", errors="replace").read()
    if not text.startswith("TITLE:"):
        errs.append("EDL must start with TITLE:")
    if "FCM:" not in text:
        errs.append("EDL has no FCM: line")
    ev = re.compile(r"^(\d{3})  (\S{1,8})\s+(AA/V|V|AA|A|A2)\s+C\s+"
                    r"(\d\d:\d\d:\d\d[:;]\d\d) (\d\d:\d\d:\d\d[:;]\d\d) (\d\d:\d\d:\d\d[:;]\d\d) (\d\d:\d\d:\d\d[:;]\d\d)\s*$")
    tb = tb or 30
    n, last_rec = 0, None
    for line in text.splitlines():
        if re.match(r"^\d{3}\s", line):
            m = ev.match(line)
            if not m:
                errs.append("bad event line: %r" % line)
                continue
            n += 1
            try:
                si, so, ri, ro = [tc_frames(m.group(k), tb) for k in (4, 5, 6, 7)]
            except ValueError as e:
                errs.append("event %s: %s" % (m.group(1), e))
                continue
            if so - si != ro - ri or so <= si:
                errs.append("event %s: source and record lengths differ" % m.group(1))
            if last_rec is not None and ri != last_rec:
                errs.append("event %s: gap/overlap on the record side" % m.group(1))
            last_rec = ro
    if n == 0:
        errs.append("EDL has no events")


def check_srt(path, errs):
    blocks = [b for b in open(path, encoding="utf-8").read().strip().split("\n\n") if b.strip()]
    last = -1
    for i, b in enumerate(blocks, 1):
        lines = b.strip().split("\n")
        m = re.match(r"^(\d\d):(\d\d):(\d\d),(\d{3}) --> (\d\d):(\d\d):(\d\d),(\d{3})$", lines[1] if len(lines) > 1 else "")
        if lines[0].strip() != str(i) or not m or len(lines) < 3:
            errs.append("caption %d is malformed" % i)
            continue
        g = [int(x) for x in m.groups()]
        a = ((g[0] * 60 + g[1]) * 60 + g[2]) * 1000 + g[3]
        z = ((g[4] * 60 + g[5]) * 60 + g[6]) * 1000 + g[7]
        if z <= a or a < last:
            errs.append("caption %d times are out of order" % i)
        last = a


def main(argv):
    if not argv:
        print(__doc__.strip().splitlines()[2])
        return 1
    bad = 0
    for path in argv:
        errs = []
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext == ".fcpxml":
                check_fcpxml(path, errs)
            elif ext == ".xml":
                check_xmeml(path, errs)
            elif ext == ".edl":
                check_edl(path, errs)
            elif ext == ".srt":
                check_srt(path, errs)
            else:
                errs.append("unknown file type")
        except Exception as e:
            errs.append(str(e) or type(e).__name__)
        print("%s %s" % ("OK  " if not errs else "FAIL", path))
        for e in errs[:20]:
            print("     - " + e)
        bad += bool(errs)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
