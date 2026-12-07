# Any other editor (iMovie, Shotcut, Kdenlive, Avid Media Composer, Vegas, Lightworks, Clipchamp…)
Pick the richest format the app imports, and always add captions + the pack:
| App | Import | How |
|---|---|---|
| Avid Media Composer | EDL (CMX3600), FCP7 XML via AMA/third-party | `make_edl.py`; File > Import the EDL in a bin, relink to the source; `make_srt.py` → SubCap |
| Shotcut | FCP7 XML / EDL (File > Open Other > Import…) or the pack | `make_xmeml.py` or `make_edl.py`; else `make_capcut_pack.py` clips in order |
| Kdenlive | FCP7 XML / EDL via its import (OTIO when available) | `make_xmeml.py`; captions: Project > Subtitles > Import `.srt` |
| Vegas Pro | EDL (File > Import > EDL text) | `make_edl.py` + `make_srt.py` |
| iMovie | none (no timeline import) | `make_capcut_pack.py`: drag the numbered clips in order; add text manually; captions burned with ffmpeg if needed |
| Anything else / no app | — | ffmpeg full render (section 6 of `../SKILL.md`) + `make_srt.py` |
Always run `tools/check_timeline.py` on what you export, and verify the user's final export with ffprobe.
