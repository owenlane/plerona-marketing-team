# Final Cut Pro (Mac)
**How:** FCPXML import. Final Cut Pro has no public automation API, so the Editor builds the whole timeline as a file.
1. `python3 tools/make_fcpxml.py "<plan>"` (default FCPXML 1.11: imports into FCP 10.6 and later; FCP 11 writes 1.13 and FCP 12 writes 1.14, both read older versions. Use `--version 1.13` only if asked).
2. `python3 tools/check_timeline.py "<file>.fcpxml"` must say OK (frame-boundary times, refs, media paths).
3. User: Final Cut Pro > **File > Import > XML…** > pick the `.fcpxml`. A project named after the video appears in a "Plerona Marketing Team" event with: the cuts on the primary storyline, punch-ins (Transform scale), Basic Title cards on lane 1, captions (SRT role; turn on View > Show Captions), markers, music and SFX connected below.
4. Grade: Effects > Color > Custom LUT > the style pack's `.cube`. Captions styling: Inspector > Captions.
5. **File > Share > Export File** (H.264, 1080x1920 or 1920x1080) into the work folder; the Editor verifies it.
**Limits:** media must stay where the FCPXML points (absolute paths written on this computer); titles use the built-in Basic Title (restyle in the Inspector). Apple only ships the current DTD inside the app, so validation here is structural.
