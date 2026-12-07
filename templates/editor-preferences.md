# Editor preferences — <name>

How your Editor cuts your videos. Change anything here and every future edit follows it.

## App
- Editing app: <Premiere Pro | After Effects (+ Premiere) | Final Cut Pro | DaVinci Resolve (free/Studio) | CapCut | iMovie | Shotcut | Kdenlive | Avid | none>
- How the Editor delivers: <plugin control | timeline file to import (FCPXML / FCP7 XML / EDL) | assets pack + steps | ffmpeg render> (runbook: `.claude/skills/video-editing/apps/`)
- Automatic path: <premiere_pro | davinci_resolve | final_cut_pro | ffmpeg | instructions only> (from `my-team/tools.json`)
- Connected apps (from `.mcp.json`): <premiere-pro, aftereffects, photoshop, or none>

## Style pack
- Path: <absolute path to the style pack folder, or none>
- From the pack: <LUT file, sound kit folder, fonts, reference videos, spec file>. The pack's specs win over everything below.

## Captions (on the video)
- On or off: <on | off>
- Style: <e.g. bold white, black outline, 2–4 words at a time, key word highlighted in yellow>
- Font: <e.g. bold sans-serif>; size about <e.g. 70–90 px> on a 1080x1920 frame
- Position: lower-middle, just above the bottom safe line (about y = 1350–1470)

## Safe area
- 1080x1920 (shorts): keep text and graphics out of the top ~220 px, bottom ~450 px and ~120 px on each side.
- 1920x1080 (long form): keep ~90 px from every edge.

## Pacing and motion
- Pacing: <fast: change every 1–2 s | medium: every 3–4 s | slow: topic changes only>
- Remove pauses longer than: <0.4 s | 0.8 s>
- Zooms: <none | light 105–110% | medium 115% | strong 125%>, on <punchlines / key points / every 4–6 s>

## Sound
- Music: <none | quiet background, about 12% volume | style>. Only music you have the rights to.
- Sound effects: <none | subtle whooshes on cuts | pops on text>

## Look
- Color: <natural | warm | bright and punchy | moody>. Color and lighting only.
- Graphics: <none | simple text callouts | lower thirds>
- Never alter faces or bodies (no reshaping, skin smoothing, face swaps or generative edits on people).

## Export
- Shorts: 1080x1920, H.264, 30 fps, AAC 192 kbps, about -14 LUFS
- Long form: 1920x1080, H.264, 30 fps, AAC 192 kbps, about -14 LUFS
- Thumbnails: 1280x720 JPG/PNG, under 2 MB
- Saved to: `outputs/edits/YYYY-MM-DD_<slug>/<slug>_final.mp4`

## Learned from your notes
- <YYYY-MM-DD: what you changed and why>
