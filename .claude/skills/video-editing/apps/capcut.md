# CapCut (desktop and mobile)
**Honest status:** CapCut has no public API, and current desktop builds encrypt their project drafts (`draft_content.json` / `draft_info.json`); community draft generators only work on older builds or via third-party cloud decryption. So the Editor does NOT write CapCut project files. It hands over a pack that always works:
1. `python3 tools/make_capcut_pack.py "<plan>"` → `outputs/edits/<folder>/capcut_pack/`: `clips/01_…mp4` (already cut, ordered, sized 9:16/16:9, punch-ins applied), `captions.srt`, `music/`, `sfx/`, `CAPCUT_STEPS.md` (numbered steps), `pack.json`.
2. ffprobe every clip (duration > 0, right size). Give the user the folder path and the steps.
3. User follows `CAPCUT_STEPS.md`: new project, ratio, drag all clips in, import `captions.srt` (Text > Local captions) or Auto captions, titles at the listed times, music at about -18 dB, export.
4. Ask where the export landed; verify it with ffprobe.
Never use CapCut's face/body filters (reshape, smoothing, face swap).
