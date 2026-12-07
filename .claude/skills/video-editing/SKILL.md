---
name: video-editing
description: Runbooks for the Editor - how to edit the user's footage with Premiere Pro, DaVinci Resolve, Final Cut Pro, CapCut or ffmpeg, plus tested ffmpeg recipes, safe-area numbers, export specs and how to verify an export. Use for any video, photo or thumbnail edit.
---
# Video editing runbooks

Read `my-team/editor-preferences.md` and `my-team/style-bible.md` first; they decide captions, pacing, zoom strength, music and grade. A user's order for this job beats the preferences.

## Works with every editor
| App | How the Editor works with it | Automatic | You do | Needs / limits |
|---|---|---|---|---|
| **Premiere Pro** | Drives Premiere through a free plugin (MCP): cut, color/LUT, captions, sound, export | Whole edit | One-time: start the MCP Bridge panel | Node.js; Mac + Windows. Without the plugin: a timeline file (FCP7 XML) you import |
| **After Effects** | Plugin (MCP) builds animated titles/overlays and renders them | Titles + overlays | One-time: allow scripts in Preferences | Node.js. Without the plugin: a script you run (File > Scripts) |
| **Photoshop** | Plugin (community MCP) for thumbnails | Thumbnail | Nothing | Newer plugin. Without it: a script you run (File > Scripts) |
| **Final Cut Pro** | Builds the whole timeline as an FCPXML: cuts, zooms, titles, captions, markers, music | Timeline | File > Import > XML, then export | Mac only; no automation API exists |
| **DaVinci Resolve** | Studio: scripting API imports and renders. Free: FCPXML/EDL timeline | Studio: all. Free: timeline | Free: File > Import > Timeline, then render | External scripting is Studio-only |
| **CapCut** | A ready-to-drag pack: cut clips (zooms done), captions file, music, numbered steps | Cuts, zooms, captions file | Drag in, follow ~8 steps, export | No API, project files are encrypted |
| **iMovie, Shotcut, Kdenlive, Avid, Vegas…** | Timeline files (FCP7 XML, EDL), captions (SRT), or the clips pack | Cuts (+ zooms in XML) | Import, export | Titles/captions styling done in the app |
| **No editing app** | ffmpeg renders the finished video | Whole edit (basic) | Nothing | ffmpeg (free) |

Plan once in `EDIT_PLAN.json` (format + exporters: `EDIT_PLAN.md` in this folder), then follow the runbook for the user's app: `apps/premiere-pro.md`, `apps/after-effects.md`, `apps/photoshop.md`, `apps/final-cut-pro.md`, `apps/davinci-resolve.md`, `apps/capcut.md`, `apps/other-editors.md`. The app comes from `my-team/editor-preferences.md`, then `my-team/editing-apps.json` (`preferred`), then `my-team/tools.json`. One Adobe app at a time, always.

## 0. Before any edit
1. Check tools: `my-team/tools.json` (`best_edit_path`). Refresh: `python3 tools/check_setup.py --json my-team/tools.json` (or `python`).
2. Work folder: `outputs/edits/YYYY-MM-DD_<slug>/` (create with `mkdir -p` on Mac/Linux, `mkdir` on Windows). Never write into the user's original footage folder; never overwrite originals.
3. Downloads from Drive go to `footage/` via `tools/fetch_drive.py`.
4. Write `EDIT_PLAN.md` (human notes, layout below) AND `EDIT_PLAN.json` (machine plan, see `EDIT_PLAN.md` in this folder) in the work folder, then execute with the user's app runbook.

### EDIT_PLAN.md layout
```
# Edit plan — <title>
Goal: <user's goal>          Format: 9:16 short | 16:9 long      Target length: <s>
Source: <file(s)>, <duration>, <WxH>, <fps>
Keep list (source timestamps):
1. 00:00.0–00:03.2  hook ("<first words>")
2. 00:05.0–00:12.8  point 1
Cut: dead air, repeats, false starts (list any notable ones)
Zooms: <times + strength>      Captions: <on/off, style>      Music/SFX: <choice>
On-screen text: <time — text>
Export: <spec>  →  outputs/edits/<folder>/<slug>_final.mp4
```

## 1. Specs
| | Short form | Long form | Thumbnail |
|---|---|---|---|
| Frame | 1080x1920 (9:16) | 1920x1080 (16:9) | 1280x720 JPG/PNG, under 2 MB |
| Video | H.264, 30 fps, yuv420p, CRF 18 | same | — |
| Audio | AAC 192 kbps, 48 kHz, about -14 LUFS, peaks under -1.5 dB | same | — |

**Safe area (1080x1920):** keep text, captions and graphics out of the top ~220 px, the bottom ~450 px and ~120 px on each side (platform buttons and captions cover those). Captions sit just above the bottom safe line (about y = 1350–1470). For 1920x1080, keep ~90 px from every edge.

**Pacing defaults** (if preferences say nothing): fast = a cut or visual change every 1–2 s; medium = every 3–4 s; slow = only on topic changes. Hook lands in the first 1–3 s. Remove pauses over ~0.4 s for fast, ~0.8 s for medium.

**Zoom strength:** light 105–110%, medium 115%, strong 125%. A punch-in is fine; never call it a second camera angle.

## 2. Premiere Pro (preferred)
**With the Premiere plugin connected** use section 2b. Otherwise (or for reference) the same steps: create a project in the work folder → import footage → new sequence matching the export spec (1080x1920 for shorts) → **duplicate the sequence before cutting** → Speech to Text transcript → cut by transcript (keep list) → zooms (Scale keyframes on the clip) → captions (Captions track from the transcript, styled per preferences, inside the safe area) → audio: Essential Sound > Dialogue, Loudness auto-match → export H.264 per spec → verify with ffprobe. Call tools one at a time and read back the timeline after each group of steps. If any call fails, say which and fall back to the steps below.

**Without MCP — give the user these steps** (adapted to the plan):
1. File > New > Project, save it in the work folder. Import the footage (drag it into the Project panel).
2. Right-click the clip > New Sequence From Clip. Then Sequence > Sequence Settings: frame size 1080x1920 for shorts. Right-click the clip > Set to Frame Size, adjust Scale/Position so the face is centered.
3. Window > Text > Transcript > Transcribe. In the transcript, highlight the parts from the cut list and press Delete (or use Edit > Remove Silences / "pauses" if offered).
4. Zooms: at each zoom time, add Scale keyframes (100 → <strength>%) in Effect Controls.
5. Captions: Transcript panel > Create Captions. Style in Essential Graphics: <font, size, color>, position inside the safe area.
6. Audio: select the clips > Essential Sound > Dialogue > Loudness: Auto-Match.
7. File > Export > Media: Format H.264, Match Source - High Bitrate, frame 1080x1920, 30 fps. Save into the work folder.
Then ask the user for the exported file path and verify it with ffprobe.

## 2b. Premiere + After Effects (connected) — the full automatic path
Set up by `tools/setup_editing.sh` (Mac) / `tools/setup_editing.ps1` (Windows): it installs the free public plugins `adobe-premiere-pro-mcp` (Premiere), `@kumoproductions/mcp-aftereffects` (After Effects) and the community `photoshop-mcp` (Photoshop), then writes `.mcp.json` + `.claude/settings.local.json` for that computer. Tools appear as `mcp__premiere-pro__*`, `mcp__aftereffects__*`, `mcp__photoshop__*`.

**One-time steps the user does (tell them if a check fails):**
- Premiere: Preferences > Plugins > enable UXP developer mode (restart Premiere), then Window > Extensions > **MCP Bridge (CEP)** → Temp Directory `/tmp/premiere-mcp-bridge` (Windows: `%TEMP%\premiere-mcp-bridge`) → Save Configuration → **Start Bridge**.
- After Effects: Preferences > Scripting & Expressions > **Allow Scripts to Write Files and Access Network** ON. Any pop-up in AE (missing files, compatibility report, Safe Mode) blocks scripting until it's clicked.
- Photoshop (community plugin, newer and less proven): follow its README; if it fails, do thumbnails with ffmpeg or give Photoshop steps.

**ONE ADOBE APP AT A TIME.** On Mac a PreToolUse hook runs `tools/adobe-switch.sh <app>` before every Adobe tool call: it quits the other Adobe apps gracefully (never force-quits), refuses if one has unsaved work, opens the needed app and waits until its plugin answers. Call one app's tools at a time, never in parallel; save before switching; hand work between apps through files on disk (rendered .mov with alpha, PNG), never live links. Check state with `bash tools/adobe-switch.sh status`.

**Workflow** (each step: one tool call batch, then read back the result):
1. Premiere first call: its connection/project-info tool. Report what's open. Failure → say exactly which check failed and use the fallback (section 2 steps).
2. New project in the work folder (never touch the user's existing projects), import footage, sequence matching the export spec, **duplicate the sequence before cutting**.
3. Transcript (Premiere Speech to Text) → cut by transcript per EDIT_PLAN (hook first, dead air, repeats, false starts).
4. Style: apply the style pack / preferences: LUT + grade (Lumetri, LUT at the pack's strength), punch-in zooms, captions (Captions track from the transcript, pack's font/size/color, inside the safe area), audio mix (voice ~-14 LUFS, music from the pack's sound kit under the voice, SFX on cuts/takeovers).
5. After Effects (switch apps): build animated overlays and full-frame takeovers the pack asks for as separate comps → render each to `outputs/edits/<folder>/ae/` (ProRes 4444 with alpha for overlays) → switch back to Premiere → place them on upper tracks.
6. Export H.264 per spec to the work folder.
7. **QA (ffmpeg)**: cut audit (watch-list of every cut timestamp; no clipped words or leftover pauses), safe-zone check (a frame with captions/overlays against the safe-area numbers), contact sheet (`ffmpeg -y -i "final.mp4" -vf "fps=1/2,scale=270:-2,tile=5x4" -frames:v 1 "contact.jpg"`), loudness (`ffmpeg -i "final.mp4" -af loudnorm=print_format=summary -f null -` → about -14 LUFS, peak under -1 dB), then the ffprobe verify in section 7. Fix and re-export anything that fails.
8. Deliver the path; one round of notes; apply notes on the duplicated sequence.

## 3. DaVinci Resolve (free version works)
- Scripting API (Studio, or free with scripting enabled in Preferences > System > General > External scripting using: Local): only if `DaVinciResolveScript` imports and `scriptapp("Resolve")` returns an object. Then: create project → import media → create timeline → append keep segments by frame range → set the render settings per spec → render to the work folder → verify.
- Otherwise: write an **EDL** (`edit.edl`, CMX3600, one event per keep segment, 30 fps timecode) in the work folder and these steps: new project, Project Settings > timeline resolution 1080x1920 (vertical) at 30 fps; import footage; File > Import > Timeline > select `edit.edl`, relink to the footage; Edit page: zooms via Inspector > Zoom keyframes; captions: Timeline > Create Subtitles from Audio (Studio) or import the SRT; Fairlight > normalize to -14 LUFS; Deliver page: MP4, H.264, 1080x1920, 30 fps, render to the work folder.

EDL event template (record times run continuously from 01:00:00:00):
```
TITLE: <slug>
FCM: NON-DROP FRAME

001  AX       AA/V  C        00:00:00:00 00:00:03:06 01:00:00:00 01:00:03:06
* FROM CLIP NAME: <file name>
```

## 4. Final Cut Pro (Mac)
Write an **FCPXML** (version 1.9) with one asset for the source and one `asset-clip` per keep segment in a spine, format 1080x1920 30p (`frameDuration="1/30s"`), offsets/durations in `n/30s`. Steps for the user: File > Import > XML > choose the file; relink media if asked; Titles > Captions: Edit > Captions > Transcribe to Captions (newer versions) or import the SRT; Modify > Audio > Loudness; File > Share > Export File (H.264, 1080x1920) into the work folder. If the FCPXML import errors, fall back to manual steps using the keep list.

## 5. CapCut (no automation)
CapCut has no API. Give numbered steps: New project → import → Ratio 9:16 → split and delete at each cut timestamp (list them) → Text > Auto captions, style per preferences, move them above the bottom safe line → zoom: select clip > Animation or Keyframe scale at each zoom time → Audio > Normalize loudness → Export 1080p, 30 fps. Ask them to export into the work folder or tell you where the file landed, then verify it.

## 6. ffmpeg fallback (tested recipes)
Works the same in Terminal, PowerShell and Command Prompt. Always quote file names. Run in this order on copies; each step outputs a new file in the work folder. `<EXPORT>` means:
`-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ar 48000 -movflags +faststart`

| Task | Command |
|---|---|
| Trim one range | `ffmpeg -y -ss 2 -to 8 -i "in.mp4" <EXPORT> "01_trim.mp4"` |
| Keep several ranges (cut list) | `ffmpeg -y -i "in.mp4" -vf "select='between(t,0,3)+between(t,5,9)',setpts=N/FRAME_RATE/TB" -af "aselect='between(t,0,3)+between(t,5,9)',asetpts=N/SR/TB" <EXPORT> "02_cut.mp4"` |
| Horizontal → 9:16, center crop | `ffmpeg -y -i "02_cut.mp4" -vf "crop=ih*9/16:ih,scale=1080:1920,setsar=1" <EXPORT> "03_vertical.mp4"` |
| Horizontal → 9:16, keep whole frame (bars) | `ffmpeg -y -i "02_cut.mp4" -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1" <EXPORT> "03_vertical.mp4"` |
| Vertical source → exact 1080x1920 | `ffmpeg -y -i "in.mov" -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1" <EXPORT> "03_vertical.mp4"` |
| Punch-in zoom 115% from 2 s to 4 s | `ffmpeg -y -i "03_vertical.mp4" -filter_complex "[0:v]split[base][zoom];[zoom]scale=trunc(iw*1.15/2)*2:trunc(ih*1.15/2)*2[z];[base][z]overlay=x=(W-w)/2:y=(H-h)/2:enable='between(t,2,4)'[v]" -map "[v]" -map 0:a <EXPORT> "04_zoom.mp4"` (more zooms: add `+between(t,7,8)` inside `enable`) |
| Loudness to -14 LUFS | `ffmpeg -y -i "04_zoom.mp4" -c:v copy -af "loudnorm=I=-14:TP=-1.5:LRA=11" -c:a aac -b:a 192k -ar 48000 "05_loud.mp4"` |
| Join clips | write `list.txt` with lines `file 'clip1.mp4'` (one per clip, same folder), then `ffmpeg -y -f concat -safe 0 -i "list.txt" <EXPORT> "joined.mp4"` |
| Thumbnail frame 1280x720 | `ffmpeg -y -ss 3 -i "final.mp4" -frames:v 1 -vf "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720" -q:v 2 "thumb.jpg"` |

**Captions with ffmpeg** (only if an `.srt` exists; ffmpeg can't transcribe):
- First check burn-in support: `ffmpeg -hide_banner -filters` and look for a line containing ` subtitles `.
- If present, burn them in (inside the safe area): `ffmpeg -y -i "05_loud.mp4" -vf "subtitles=captions.srt:force_style='FontName=Arial,FontSize=12,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Alignment=2,MarginV=70,MarginL=45,MarginR=45'" -c:a copy -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart "06_captions.mp4"` (run it from the work folder with the SRT beside the video so the path has no drive letter or spaces). Sizes and margins are in subtitle units where the frame is 288 tall, so MarginV=70 keeps captions above the bottom ~450 px of a 1920 frame. Check one frame (`-ss 2 -frames:v 1 check.jpg`) before the final export.
- If not present: add them as a captions track the viewer can turn on: `ffmpeg -y -i "05_loud.mp4" -i "captions.srt" -map 0 -map 1 -c:v copy -c:a copy -c:s mov_text -metadata:s:s:0 language=eng "06_captions.mp4"`, and tell the user: "Burned-in captions need an editing app; CapCut's Auto captions does it in one tap."
- Writing an SRT from a script: only if the user read the script word-for-word AND you have timings from an app. Never guess timings.

Rename the last step to `<slug>_final.mp4`. No music is added by ffmpeg unless the user gives you a music file they have the rights to (`-i "music.mp3" -filter_complex "[1:a]volume=0.12[m];[0:a][m]amix=inputs=2:duration=first[a]" -map 0:v -map "[a]"`).

## 7. Verify (always, before saying done)
`ffprobe -v error -show_entries format=duration:stream=codec_type,width,height,r_frame_rate -of json "<final file>"`
Pass = duration > 0 and close to the plan, a video stream at the expected width x height, an audio stream (unless intentionally silent). If it fails, fix and re-export; a failed render doesn't use the user's notes round. No ffprobe → ask the app to play it or have the user open it, and say it wasn't machine-checked.

## 8. Nothing installed
Deliver `EDIT_PLAN.md` + the CapCut or app steps above, and say once: "For automatic edits, install ffmpeg (free) or an editing app like Premiere Pro or DaVinci Resolve." Never install anything without asking.

## 9. Photos and thumbnails
Allowed: crop, resize, color/exposure, background swap behind a clean cutout, text, shapes, logos. Not allowed: any change to a face or body (no reshaping, slimming, smoothing, face swaps, generative fill on people). Thumbnail: the user's real face or product, max 3–4 words, high contrast, text away from the bottom-right corner (the duration badge).

## Hard rules
Never alter faces or bodies. No fake B-roll, stock passed off as theirs, or fake camera angles. Text and graphics inside the safe area. Never overwrite originals. One included round of notes. Never claim done without a verified, playable file and its exact path.
