# EDIT_PLAN.json: plan once, export to any app

The Editor writes one `EDIT_PLAN.json` per video in `outputs/edits/YYYY-MM-DD_<slug>/`, then exports it with the generators in `tools/`. Start one with:
`python3 tools/make_edit_plan.py "<video>" "outputs/edits/<folder>/EDIT_PLAN.json" --title "<title>" --keep 0-3.2,5-12.8`
Check it: `python3 tools/edit_plan.py "<plan>"`.

```json
{
  "plan_version": 1,
  "title": "The 3 Costs Nobody Tells You",
  "slug": "three-costs",
  "format": {"width": 1080, "height": 1920, "fps": 30},
  "sources": {"A": {"path": "footage/take1.mov", "duration": 62.4, "width": 1920, "height": 1080, "fps": 30,
                    "has_video": true, "has_audio": true}},
  "clips": [
    {"source": "A", "in": 0.0, "out": 3.2, "scale": 1.0, "name": "hook"},
    {"source": "A", "in": 5.0, "out": 12.8, "scale": 1.15, "name": "point-1"}
  ],
  "captions": [{"start": 0.0, "end": 1.6, "text": "You saved for the down payment."}],
  "titles":   [{"start": 3.2, "end": 4.4, "text": "1. CLOSING COSTS", "style": "takeover"}],
  "markers":  [{"time": 3.2, "name": "Point 1"}],
  "music":    [{"path": "my-style-pack/sound/music/calm.mp3", "start": 0, "gain_db": -18, "duration": 95}],
  "sfx":      [{"path": "my-style-pack/sound/sfx/whoosh.wav", "time": 3.2, "gain_db": -6, "duration": 0.5}],
  "style_pack": "my-style-pack",
  "lut": "my-style-pack/grade/look.cube",
  "output_dir": "outputs/edits/2027-01-12_three-costs"
}
```
Rules:
- Times are seconds. `clips[].in/out` are SOURCE times; clips play back-to-back in order. `captions`, `titles`, `markers`, `music.start`, `sfx.time` are TIMELINE times (after the cut).
- Every time is snapped to the frame grid of `format.fps` (23.976, 24, 25, 29.97, 30, 50, 59.94, 60).
- A punch-in = `"scale": 1.15` on a clip. To zoom mid-clip, split it into two clips.
- `titles[].style`: `takeover` (full-frame card) or `overlay` (text over the video).
- Paths are relative to the project folder (or absolute). Only music/SFX the user has the rights to.
- `lut` and `style_pack` are carried for the apps that use them (Premiere/Resolve/FCP runbooks); the generic formats don't carry grades.

| Export | Command | Carries |
|---|---|---|
| FCPXML (Final Cut Pro, Resolve) | `python3 tools/make_fcpxml.py <plan> [out.fcpxml] [--version 1.11]` | cuts, punch-ins, titles, captions, markers, music, SFX |
| FCP7 XML (Premiere, Resolve, Avid, Shotcut, Kdenlive…) | `python3 tools/make_xmeml.py <plan> [out.xml]` | cuts, punch-ins, markers, audio |
| EDL CMX3600 (almost everything) | `python3 tools/make_edl.py <plan> [out.edl]` | cuts only (+ marker/zoom comments) |
| SRT captions (every app and platform) | `python3 tools/make_srt.py <plan> [out.srt]` | captions |
| Assets pack (CapCut, iMovie, anything) | `python3 tools/make_capcut_pack.py <plan> [folder]` | cut clips with punch-ins, captions.srt, music/SFX, CAPCUT_STEPS.md |
| After Effects / Photoshop scripts | `python3 tools/make_adobe_jsx.py aftereffects|photoshop <plan> …` | title comps / a thumbnail |
| Check any of the above | `python3 tools/check_timeline.py <files…>` | structure, frame-boundary times, media paths |
