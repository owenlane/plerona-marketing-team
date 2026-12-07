# Premiere Pro
**Automatic (plugin connected):** `mcp__premiere-pro__*` tools from `adobe-premiere-pro-mcp` (set up by `tools/setup_editing.sh`). Follow section 2b of `../SKILL.md`: new project, duplicate the sequence, transcript cut, LUT/grade, captions, audio mix, export, QA. One Adobe app at a time (adobe-switch hook on Mac).
**Fallback (no plugin):** export the plan as FCP7 XML and have the user import it.
1. `python3 tools/make_xmeml.py "<plan>"` and `python3 tools/make_srt.py "<plan>"`; check with `tools/check_timeline.py`.
2. User: Premiere > **File > Import** > pick the `.xml` → a sequence with every cut and punch-in appears in the Project panel. Double-click it.
3. Captions: **File > Import** the `.srt`, drag it onto the timeline (or Window > Text > Captions > Import).
4. Titles/overlays: run the After Effects script (`apps/after-effects.md`) or Essential Graphics text.
5. Grade: Lumetri Color > Creative > Look > Browse → the style pack's `.cube`. Audio: Essential Sound > Dialogue > Loudness Auto-Match.
6. File > Export > Media: H.264 per the export spec, into the work folder. Then the Editor verifies it with ffprobe.
**Limits:** Premiere has no "run script" menu, so no .jsx fallback; media must stay where the XML points (relink if moved).
